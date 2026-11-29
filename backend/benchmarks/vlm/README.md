# EyeSight cloud VLM benchmark (Member 3)

This is an isolated research harness. It does not change the production question-answering path.

## Providers and candidate models

The harness uses OpenAI-compatible chat-completions APIs:
- Gemini: `gemini-2.5-flash`, `gemini-2.5-flash-lite`
- OpenRouter: `qwen/qwen2.5-vl-7b-instruct`, `qwen/qwen2.5-vl-72b-instruct`, `allenai/molmo-7b-d-0924`

Availability and exact model IDs depend on provider account access. Check the provider catalog before running. No API keys are stored in this repository.

## Setup (PowerShell)

From the repository root:

```powershell
python -m pip install -r backend/benchmarks/vlm/requirements.txt
$env:GOOGLE_API_KEY = "your-gemini-api-key"
$env:OPENROUTER_API_KEY = "your-openrouter-api-key"
```

Set only the provider key(s) for the models you intend to test.

## Dataset

Create a JSONL file with one object per line:

```json
{"id":"door-001","image":"C:/datasets/eyesight/door.jpg","question":"Is the door open or closed?","language":"English","expected_keywords":["open"],"expected_objects":["door"],"reference_answer":"The door is open.","notes":"Door panel visibly ajar."}
```

Use the same images/questions for every model. Include diverse, manually verified examples: foreground objects, left/right positioning, obstacles, stairs, doors, signs with legible text, low light, blur, and uncertain scenes. Keep user-identifiable images out of the benchmark unless you have permission.

## Run

```powershell
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider gemini --model gemini-2.5-flash --output backend/benchmarks/vlm/results/gemini-flash.csv
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider gemini --model gemini-2.5-flash-lite --output backend/benchmarks/vlm/results/gemini-flash-lite.csv
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider openrouter --model qwen/qwen2.5-vl-7b-instruct --output backend/benchmarks/vlm/results/qwen-7b.csv
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider openrouter --model qwen/qwen2.5-vl-72b-instruct --output backend/benchmarks/vlm/results/qwen-72b.csv
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider openrouter --model allenai/molmo-7b-d-0924 --output backend/benchmarks/vlm/results/molmo.csv
```

The script records per-example latency, response text, JSON validity, model-reported grounded/uncertain classification, keyword/object hit rates, and blank human-review columns. It writes a CSV and prints aggregate mean/median/p95 latency and measurable proxy scores.

## Accuracy and quality interpretation

Keyword/object hit rates are **automated proxies**, not authoritative accuracy. Review every answer against the image and fill `human_correct` (1/0), `human_quality_1_to_5`, and `hallucination` (1/0) in the CSV. Report human accuracy and quality separately. Never compare models using different prompts, images, or question sets. Run each case at least three times for latency stability. The production safety rule remains: never claim a scene or route is safe.
