# Hugging Face experiment: Qwen2.5-VL-3B-Instruct

Provider: Hugging Face Inference Providers  
Model ID: `Qwen/Qwen2.5-VL-3B-Instruct`  
Environment variable: `HF_TOKEN`

Run from the repository root after creating `backend/benchmarks/vlm/dataset.jsonl`:

```powershell
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.jsonl --provider huggingface --model Qwen/Qwen2.5-VL-3B-Instruct --output backend/benchmarks/vlm/results/hf-qwen2.5-vl-3b.csv
```

This is the smaller candidate in the Hugging Face test set. Confirm that an Inference Provider is currently available for this model before interpreting an API error as a model failure. Use the same dataset and prompt as all other candidates.
