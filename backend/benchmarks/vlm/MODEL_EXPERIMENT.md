# Model experiment configuration

- Provider: `openrouter`
- Model ID: `allenai/molmo-7b-d-0924`
- Harness: `backend/benchmarks/vlm/run_benchmark.py`

Run from repository root:

```powershell
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.example.jsonl --provider openrouter --model allenai/molmo-7b-d-0924 --output backend/benchmarks/vlm/results/vlm-molmo2.csv
```

Use the same reviewed dataset on every model branch. Confirm model availability and account access with the provider before interpreting an API error as a model-quality result.
