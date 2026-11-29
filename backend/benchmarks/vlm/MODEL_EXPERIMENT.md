# Hugging Face experiment: GLM-4.5V

Provider: Hugging Face Inference Providers  
Model ID: `zai-org/GLM-4.5V`  
Environment variable: `HF_TOKEN`

Run from the repository root after creating `backend/benchmarks/vlm/dataset.jsonl`:

```powershell
python backend/benchmarks/vlm/run_benchmark.py --dataset backend/benchmarks/vlm/dataset.jsonl --provider huggingface --model zai-org/GLM-4.5V --output backend/benchmarks/vlm/results/hf-glm-4.5v.csv
```

This is the higher-capability reasoning candidate in the Hugging Face test set. Confirm that an Inference Provider is currently available for this model before interpreting an API error as a model failure. Use the same dataset and prompt as all other candidates.
