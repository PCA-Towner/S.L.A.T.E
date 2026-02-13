#!/bin/bash
# SLATE vLLM Verify + Launch
# Modified: 2026-02-12T20:54:00-05:00 | Author: Gemini (Antigravity)

echo "=== WSL2 Environment Check ==="
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader 2>/dev/null || echo "WARN: nvidia-smi not available"
echo ""

source ~/.venv/vllm/bin/activate
python -c "
import vllm
import torch
print(f'vLLM version: {vllm.__version__}')
print(f'PyTorch: {torch.__version__}')
print(f'CUDA available: {torch.cuda.is_available()}')
print(f'GPU count: {torch.cuda.device_count()}')
for i in range(torch.cuda.device_count()):
    print(f'  GPU {i}: {torch.cuda.get_device_name(i)} ({torch.cuda.get_device_properties(i).total_mem // 1024**2} MB)')
"

echo ""
echo "=== Starting vLLM Server ==="
echo "Model: mistralai/Mistral-Nemo-Instruct-2407"
echo "Tensor Parallel: 2 (dual GPU)"
echo "Port: 8100"
echo ""

exec python -m vllm.entrypoints.openai.api_server \
  --model mistralai/Mistral-Nemo-Instruct-2407 \
  --tensor-parallel-size 2 \
  --gpu-memory-utilization 0.90 \
  --max-model-len 32768 \
  --host 0.0.0.0 \
  --port 8100
