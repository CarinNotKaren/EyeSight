# Model experiment configuration

- Provider: `gemini`
- Model ID: `gemini-2.5-flash-lite`
- Harness: `backend/benchmarks/vlm/run_benchmark.py`

Run from repository root:

```powershell
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider gemini --model gemini-2.5-flash-lite --output backend/benchmarks/vlm/results/vlm-gemini-flash-lite.csv
```

Use the same reviewed dataset on every model branch. Confirm model availability and account access with the provider before interpreting an API error as a model-quality result.
