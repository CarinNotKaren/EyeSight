"""Cloud VLM benchmark runner for EyeSight; does not alter production inference."""
import argparse
import base64
import csv
import json
import os
import statistics
import time
from pathlib import Path

from openai import OpenAI

SYSTEM_PROMPT = """You are an accessibility vision assistant for blind and visually impaired users.
Answer only from the supplied image and question. Prioritize the immediate foreground.
Use precise spatial language only when supported by the image. Read only legible text.
Mention relevant visible potential hazards, but never claim a route or situation is safe.
Never identify people. Never invent objects, text, distances, directions, or events.
If evidence is unclear, state uncertainty.
Return only JSON: {"answer":"one or two concise sentences","answer_type":"grounded or uncertain","uncertainty_reason":null}"""

ENDPOINTS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "openrouter": "https://openrouter.ai/api/v1",
    "huggingface": "https://router.huggingface.co/v1",
}


def load_dataset(path):
    rows = []
    for line_number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        image = Path(item["image"])
        if not image.is_file():
            raise FileNotFoundError(f"Dataset line {line_number}: image not found: {image}")
        rows.append(item)
    if not rows:
        raise ValueError("Dataset contains no test cases.")
    return rows


def image_data_url(path):
    suffix = Path(path).suffix.lower()
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(suffix)
    if not mime:
        raise ValueError(f"Unsupported image extension: {suffix}")
    encoded = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def parse_answer(content):
    text = (content or "").strip()
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        answer = str(data.get("answer", "")).strip()
        kind = data.get("answer_type", "uncertain")
        if not answer:
            raise ValueError("empty answer")
        if kind not in ("grounded", "uncertain"):
            kind = "uncertain"
        return answer, kind, True
    except (ValueError, json.JSONDecodeError):
        return text, "uncertain", False


def run_case(client, model, item, max_tokens):
    question = item["question"]
    language = item.get("language", "English")
    prompt = f"Question: {question}\nAnswer language: {language}."
    started = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_data_url(item["image"])}},
            ]},
        ],
        temperature=0.2,
        max_tokens=max_tokens,
    )
    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    content = response.choices[0].message.content or ""
    answer, answer_type, valid_json = parse_answer(content)
    normalized = answer.casefold()
    keywords = [str(x).casefold() for x in item.get("expected_keywords", [])]
    objects = [str(x).casefold() for x in item.get("expected_objects", [])]
    keyword_hit = (sum(x in normalized for x in keywords) / len(keywords)) if keywords else ""
    object_hit = (sum(x in normalized for x in objects) / len(objects)) if objects else ""
    return {
        "case_id": item.get("id", ""),
        "model": model,
        "latency_ms": latency_ms,
        "answer": answer,
        "answer_type": answer_type,
        "valid_json": int(valid_json),
        "keyword_hit_rate": keyword_hit,
        "object_hit_rate": object_hit,
        "reference_answer": item.get("reference_answer", ""),
        "notes": item.get("notes", ""),
        "human_correct": "",
        "human_quality_1_to_5": "",
        "hallucination": "",
        "error": "",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--provider", choices=ENDPOINTS, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-tokens", type=int, default=220)
    args = parser.parse_args()

    key_names = {
        "gemini": "GOOGLE_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
        "huggingface": "HF_TOKEN",
    }
    key_name = key_names[args.provider]
    api_key = os.getenv(key_name)
    if not api_key:
        raise SystemExit(f"Missing {key_name} environment variable.")
    client = OpenAI(api_key=api_key, base_url=ENDPOINTS[args.provider])

    results = []
    for item in load_dataset(args.dataset):
        try:
            row = run_case(client, args.model, item, args.max_tokens)
        except Exception as exc:
            row = {
                "case_id": item.get("id", ""), "model": args.model,
                "latency_ms": "", "answer": "", "answer_type": "error",
                "valid_json": 0, "keyword_hit_rate": "", "object_hit_rate": "",
                "reference_answer": item.get("reference_answer", ""),
                "notes": item.get("notes", ""), "human_correct": "",
                "human_quality_1_to_5": "", "hallucination": "",
                "error": type(exc).__name__,
            }
        results.append(row)
        print(f'{row["case_id"]}: {row["latency_ms"]} ms | {row["answer_type"]} | {row["answer"][:160]}')

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = list(results[0])
    with output.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    latencies = [float(r["latency_ms"]) for r in results if r["latency_ms"] != ""]
    keyword_scores = [float(r["keyword_hit_rate"]) for r in results if r["keyword_hit_rate"] != ""]
    object_scores = [float(r["object_hit_rate"]) for r in results if r["object_hit_rate"] != ""]
    print("\n=== BENCHMARK SUMMARY ===")
    print(f"Provider/model: {args.provider}/{args.model}")
    print(f"Cases: {len(results)} | Successful calls: {len(latencies)} | Errors: {len(results)-len(latencies)}")
    if latencies:
        ordered = sorted(latencies)
        p95_index = max(0, min(len(ordered)-1, int(0.95 * len(ordered) + 0.999) - 1))
        print(f"Latency ms: mean={statistics.mean(latencies):.2f}, median={statistics.median(latencies):.2f}, p95={ordered[p95_index]:.2f}")
    if keyword_scores:
        print(f"Expected-keyword hit rate: {statistics.mean(keyword_scores):.3f}")
    if object_scores:
        print(f"Expected-object hit rate: {statistics.mean(object_scores):.3f}")
    print(f"Valid JSON rate: {sum(r['valid_json'] for r in results)/len(results):.3f}")
    print(f"CSV: {output.resolve()}")
    print("Human review columns are intentionally blank; fill them after checking each answer against its image.")


if __name__ == "__main__":
    main()
