# Spec 040: Implementation Plan
<!-- Modified: 2026-02-11T00:00:00Z | Author: Claude Opus 4.6 | Change: Plan complete -->

**Status**: complete

## Architecture

Single-file benchmark (`slate/slate_oneshot_benchmark.py`) with 6 phases:

```
detect_hardware() -> HardwareSnapshot
    |
    v
phase1_ollama_health()     -> validates unified OllamaClient
phase2_single_gpu_inference() -> measures tok/s per model
phase3_dual_gpu_spread()   -> parallel inference on both GPUs
phase4_embedding_chromadb() -> embeds 10 files via nomic-embed-text
phase5_prompt_compression() -> compresses CLAUDE.md
phase6_deep_magic()        -> classifies 5 SLATE modules
    |
    v
BenchmarkReport (JSON + human-readable)
```

## Dependencies Used

| Module | Purpose |
|--------|---------|
| `slate_core.ollama_client.OllamaClient` | Unified client (phases 1-4) |
| `slate.slate_prompt_compress.PromptCompressor` | Phase 5 |
| `slate.deep_magic_integrator.DeepMagicIntegrator` | Phase 6 |
| `nvidia-smi` | GPU detection, VRAM tracking |
| `torch.cuda` | Compute capability detection |

## Design Decisions

1. **No external deps** — Uses stdlib + already-installed packages
2. **Graceful degradation** — Each phase catches its own exceptions
3. **Real work** — Every phase produces useful output, not synthetic load
4. **JSON archival** — Results saved to `.slate_benchmark/` for tracking over time
