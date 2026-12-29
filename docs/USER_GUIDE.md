# EmeraldStrata — User Guide

## What EmeraldStrata is

EmeraldStrata is THOX.ai's Emerald-language rewrite of RustingStrata (by Vasyl Trefilov), a pure GGUF LLM inference engine built for Mixture-of-Experts models that do not fit in VRAM: experts that miss VRAM run on the CPU alongside GPU work. Backends: CUDA, Vulkan, and HIP (experimental upstream). It provides an interactive chat, one-shot generation, benchmarking, calibration, and an OpenAI/Anthropic-compatible HTTP server with a built-in chat page.

## Who it is for

- Developers and researchers running large GGUF MoE models on a single workstation GPU (the upstream headline case is a 12 GB RTX 3060 running a 25 GiB model file).
- THOX engineers working on the Emerald language: EmeraldStrata is the flagship real-world port used to drive Emerald/Blood toolchain requirements.

## Honest status

The **Emerald** engine does not exist yet. What runs today is the **Rust oracle** in this same repository (upstream v1.9.1, unmodified). The Emerald sources in `emerald/` are Phase 1 ports: readable, spec-checked by hand against the Rust originals, not compiled and not runnable. Anyone evaluating EmeraldStrata for inference today should use the Rust oracle and upstream's own documentation.

## Workflows (Rust oracle, today)

All commands below are the upstream Rust binary `rustingstrata`, built from this repository (see QUICKSTART). Full flag reference: `docs/USAGE.md` (upstream oracle reference).

### Chat

```bash
rustingstrata --model model.gguf chat            # CPU reference path
rustingstrata --model model.gguf chat --gpu      # GPU; experts that miss VRAM stay on CPU
```

Sampling defaults come from the GGUF's `general.sampling.*` metadata when present; `--temp 0` forces greedy. This precedence (request field, then CLI flag, then GGUF value, then built-in default) is exactly what `emerald/src/sampling.emerald` ports.

### One-shot generation

```bash
rustingstrata --model model.gguf generate --prompt "Hello" -n 128
```

### Serve (OpenAI / Anthropic compatible)

```bash
rustingstrata serve --model model.gguf           # 127.0.0.1:8080, chat page at GET /
# POST /v1/chat/completions, GET /v1/models, POST /v1/messages (Anthropic)
rustingstrata serve --models-dir ~/models        # offer a folder of models on the chat page
```

Set an API key with `--api-key` or the `STRATA_API_KEY` environment variable. Hosting guidance for other people: `docs/HOSTING.md` (oracle reference).

### Inspect, tokenize, score

```bash
rustingstrata info --model model.gguf
rustingstrata tokenize --model model.gguf --input "Hello"
rustingstrata check --model model.gguf --backend vulkan   # SPIR-V shared-memory preflight
```

### Benchmark and calibrate

```bash
rustingstrata bench --model model.gguf --pp 512,4096 --tg 128
rustingstrata calibrate --model model.gguf       # writes the model's calibration file
```

Upstream benchmark records (Rust results, not Emerald results): `docs/BENCHMARKS.md`.

### Supported models (oracle)

Qwen3 / Qwen3-MoE, Qwen3-Next, Qwen3.5/3.6, Qwen3.8-Flash-Next, Qwen4-35B-A3B, MiniCPM5, Recursive Flint, Gemma 4, DeepSeek-V4.1-Flash, GLM-5.3-Flash, Hy4 / Hy4.1, Inkling 2 Mini, Kolibri 1.1, GigaChat 4, Muse Glimmer 1.5, NemoChonk Nano, Spark V1 / V1.1, Ternary Bonsai 2. Per-model GGUF types and notes: `docs/MODELS.md` (oracle reference).

## Configuration that matters

- Sampling: `--temp`, `--top-k`, `--top-p`, `--min-p`, `--repeat-penalty`, `--penalty-last-n`, plus presence/frequency penalties and DRY. Defaults resolve as described above.
- Execution: `--gpu`, `--backend cuda|vulkan|hip`, `--ctx`, `--chunk`, `--threads`, `--mtp` (speculative decoding with the model's MTP head), `--fixed-experts` (deterministic expert placement for parity runs), `--llama-numerics` (llama.cpp-matching numerics for parity runs).
- Environment: `STRATA_VERBOSE` (prints the greedy-default warning), `STRATA_API_KEY`, `STRATA_NVRTC`, `STRATA_CHUNK_MIN` / `STRATA_CHUNK_MAX`.

## Troubleshooting

- **Vulkan driver refused at start:** the engine lists the missing Vulkan 1.3 features; update the driver or use CUDA. Intel Arc notes: `docs/INTEL_ARC.md`.
- **CUDA falls back to Vulkan:** NVRTC was not found (`libnvrtc.so`, or `nvrtc64_130_0.dll` / `nvrtc64_120_0.dll` on Windows); set `STRATA_NVRTC` or install the CUDA toolkit. Pascal/Volta cards need the 12.x toolkit.
- **Replies look greedy/repetitive:** no temperature was set anywhere; run with `STRATA_VERBOSE=1` to see the warning, or pass `--temp`.
- **Emerald files will not build:** expected. There is no working Emerald compiler yet and the Blood toolchain gate (`blood check` / `blood lint`) has not been run on this tree. See `docs/EMERALD_REWRITE_SPEC.md`.

## FAQ

**Can I sell a service built on EmeraldStrata?** You may sell applications, tools, services and generated output that use EmeraldStrata, including a paid chat or API service answered by it. You may not sell EmeraldStrata itself as an inference engine. See the License section of the README and `LICENSE.md`.

**Is EmeraldStrata affiliated with RustingStudio?** No. It is a fork under the RustingStrata License 1.0, with attribution; no endorsement is implied.

**When will the Emerald engine run?** Phase by phase per `docs/EMERALD_REWRITE_SPEC.md`. No date is promised; the spec's gates, not a calendar, decide when the Rust oracle can retire.
