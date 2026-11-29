"""Aggregate per-model benchmark CSV files into a comparable summary."""
import argparse
import csv
import glob
import statistics
from pathlib import Path


def numbers(rows, field):
    values = []
    for row in rows:
        try:
            values.append(float(row[field]))
        except (KeyError, TypeError, ValueError):
            pass
    return values


def mean_or_blank(values):
    return round(statistics.mean(values), 4) if values else ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pattern", default="backend/benchmarks/vlm/results/*.csv")
    parser.add_argument("--output", default="backend/benchmarks/vlm/results/comparison.csv")
    args = parser.parse_args()
    summaries = []
    for filename in sorted(glob.glob(args.pattern)):
        if Path(filename).name == Path(args.output).name:
            continue
        with open(filename, newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        if not rows:
            continue
        latency = numbers(rows, "latency_ms")
        human_correct = numbers(rows, "human_correct")
        quality = numbers(rows, "human_quality_1_to_5")
        hallucinations = numbers(rows, "hallucination")
        summaries.append({
            "results_file": filename,
            "model": rows[0].get("model", ""),
            "cases": len(rows),
            "successful_calls": len(latency),
            "mean_latency_ms": mean_or_blank(latency),
            "median_latency_ms": round(statistics.median(latency), 2) if latency else "",
            "human_accuracy": mean_or_blank(human_correct),
            "mean_human_quality_1_to_5": mean_or_blank(quality),
            "hallucination_rate": mean_or_blank(hallucinations),
            "keyword_hit_rate": mean_or_blank(numbers(rows, "keyword_hit_rate")),
            "object_hit_rate": mean_or_blank(numbers(rows, "object_hit_rate")),
            "valid_json_rate": mean_or_blank(numbers(rows, "valid_json")),
        })
    if not summaries:
        raise SystemExit("No result CSV files found. Run one or more model benchmarks first.")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    print(f"Wrote {len(summaries)} model summaries to {output.resolve()}")
    for item in summaries:
        print(
            f'{item["model"]}: mean latency={item["mean_latency_ms"]} ms, '
            f'human accuracy={item["human_accuracy"]}, '
            f'quality={item["mean_human_quality_1_to_5"]}, '
            f'hallucination rate={item["hallucination_rate"]}'
        )


if __name__ == "__main__":
    main()
