# Model experiment configuration

- Provider: `openrouter`
- Model ID: `qwen/qwen2.5-vl-72b-instruct`
- Harness: `backend/benchmarks/vlm/run_benchmark.py`

Run from repository root:

```powershell
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider openrouter --model qwen/qwen2.5-vl-72b-instruct --output backend/benchmarks/vlm/results/vlm-qwen2.5-vl-72b.csv
```

Use the same reviewed dataset on every model branch. Confirm model availability and account access with the provider before interpreting an API error as a model-quality result.
