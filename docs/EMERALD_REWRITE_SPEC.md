# EmeraldStrata — Emerald Rewrite Specification

**Status:** Rewrite in progress. Phase 1 starter ports landed; no working Emerald engine yet.
**Upstream oracle:** RustingStrata v1.9.1, upstream HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`, preserved on branch `rust-oracle-v1.9.1`.
**Original author:** Vasyl Trefilov / RustingStudio. **License:** RustingStrata License 1.0 (see `LICENSE.md`, `NOTICE.md`).
**Emerald language:** THOX fork-track of Blood 0.0.26 (pre-alpha). Phase 1 syntax is Blood syntax exactly; commands run as `blood` until the Phase 2 compiler rename. There is NO working Emerald compiler yet.

## Toolchain state for this spec

**Syntax-spec-only.** The `blood` toolchain is not installed in the build environment used for Phase 1, so no ported file has passed `blood check` or `blood lint`. Every Phase 1 file header states this. When the toolchain is available, the finish gate per module is `blood check` + `blood lint` (and `blood test` for modules with in-language tests); until then a module's status is "syntax-spec-only", never "verified".

## Rewrite method

- The Rust code is the parity oracle. It stays untouched on branch `rust-oracle-v1.9.1` and, in this pass, also on `main` alongside the new `emerald/` tree.
- Each Emerald module ports the real logic, constants and defaults of its Rust counterpart. Invented APIs are not allowed; where a port summarises, the file header says exactly what is elided.
- Parity approach per module group is listed below. The general pattern: same inputs through both implementations, outputs compared (exact for integer/config logic, tolerance-bound for float logic, token-exact for greedy generation once the engine runs).

## Module groups and group totals

| Group | Files | Rust LOC | Rewrite priority |
|---|---:|---:|---|
| Core engine (root files) | 33 | 55,884 | P0-P3 (see per-module table) |
| GPU model runtime (`gpu_model*`) | 6 | 10,166 | P3 |
| Model family: DeepSeek | 14 | 9,417 | P4 |
| Model family: Inkling 2 | 7 | 7,571 | P4 |
| Backends: Vulkan | 3 | 6,655 | P3 |
| CPU MoE (`cpu_moe*`) | 6 | 5,312 | P2 |
| Model family: NemoChonk | 5 | 4,866 | P4 |
| Backends: CUDA | 3 | 4,528 | P3 |
| Backends: HIP | 2 | 4,510 | P5 |
| Vision | 7 | 3,495 | P5 |
| Model core (`model/`) | 5 | 2,581 | P1 |
| Model family: Muse Glimmer | 4 | 2,560 | P4 |
| Model family: Raon | 4 | 2,548 | P4 |
| Model family: Gemma 4 | 4 | 2,243 | P4 |
| Model family: Hy4 | 5 | 2,084 | P4 |
| GPU arena (`gpu_arena/`) | 6 | 2,003 | P3 |
| Expert cache | 1 (+1 submodule counted in root total) | 1,770 | P2 |
| Model family: GigaChat 4 | 3 | 1,659 | P4 |
| Model family: Spark | 4 | 1,563 | P4 |
| Ops / quant | 4 | 1,393 | P1 |
| Model family: GLM | 2 | 1,350 | P4 |
| Model family: Mellum | 4 | 1,173 | P4 |
| Model family: Kolibri | 3 | 1,100 | P4 |
| Memory | 1 (+ windows_controls submodule) | 698 | P2 |
| Cascade | 2 | 620 | P5 |
| **Total** | **138** | **137,749** | |

Note: group totals are computed over the `src/` tree; submodules are counted in their parent group where the grouping is by directory, and root single files (for example `src/expert_cache.rs`, `src/memory.rs`) sit in the core-engine root group in the raw count. The per-module table below is the authoritative inventory.

## Parity approach by group

- **Core config / GGUF / tokenizer (P0-P1):** fixture GGUF files from the oracle's `tests/fixtures`; compare parsed metadata, `ModelConfig` fields and token id sequences exactly. The oracle's own Rust unit tests are ported as in-language `test "..." {}` blocks with identical cases (done for sampling and the Hadamard rotation in Phase 1).
- **Ops / quant / model core (P1):** numeric kernels compared element-wise against the oracle on fixed seeded inputs; float tolerance 1e-4 unless the oracle test states tighter. Existing oracle tests (`tests/ops.rs`, `tests/quant.rs`, `tests/quant_ggml.rs`, `tests/model.rs`) define the cases.
- **CPU MoE / expert cache / memory (P2):** greedy token-exact generation on small GGUF fixtures (oracle `tests/cpu_moe.rs` cases), plus expert-placement determinism under `--fixed-experts`.
- **Backends CUDA / Vulkan / HIP and GPU runtime (P3):** logits parity against the oracle's `--llama-numerics` mode and the oracle `tests/gpu_model.rs`, `tests/kernels.rs`, `tests/backend.rs` suites on named hardware; Vulkan preflight (`check` command) compared case by case. HIP is last: upstream marks it experimental.
- **Model families (P4):** per-family forward tests in the oracle tree (for example `tests/deepseek_forward.rs`, `tests/inkling2_forward.rs`, `tests/raon_forward.rs`, `tests/kolibri_forward.rs`, `tests/hy4_forward.rs`) ported as the family's gate: same fixture, same prompt, token-exact greedy output.
- **Server / chat / cascade / vision (P5):** HTTP contract tests against the oracle server (OpenAI `/v1/chat/completions`, Anthropic `/v1/messages`, `/v1/models`, `/props`) with identical requests; chat-template rendering compared byte-for-byte on the oracle's template fixtures.

## Rewrite phases and gates

- **Phase 0 — Preservation (done in this pass).** Branch `rust-oracle-v1.9.1` pinned at upstream HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`; upstream files untouched on `main`.
- **Phase 1 — Pure-logic starter ports (this pass, syntax-spec-only).** `emerald/package.emerald`, `emerald/src/main.emerald` (command surface), `emerald/src/config.emerald` (summarised-but-faithful; elisions listed in its header), `emerald/src/sampling.emerald` (complete). Gate to advance: `blood check` + `blood lint` clean once a toolchain is available, `blood test` green for sampling and config test blocks.
- **Phase 2 — GGUF + tokenizer + model core.** Port `gguf.rs`, `tokenizer.rs`, `weights.rs`, `quant/`, `ops*`, `model*`. Gate: fixture parity exact (metadata, token ids), kernel tolerances met.
- **Phase 3 — CPU engine.** Port `cpu_moe*`, `cpu_worker.rs`, `expert_cache*`, `memory*`. Gate: token-exact greedy fixtures.
- **Phase 4 — GPU backends + GPU runtime.** Port `backend.rs`, `cuda/`, `vulkan/`, `gpu_model*`, `gpu_arena/`, then `hip/`. Gate: logits parity on named hardware per backend.
- **Phase 5 — Model families.** One family at a time in oracle-test order, DeepSeek first (largest test surface). Gate: per-family forward test token-exact.
- **Phase 6 — Server, chat, CLI bodies.** Port `serve.rs`, `chat.rs`, `chats.rs`, `mcp.rs`, `grammar.rs`, `ngram.rs`, the `main.rs` bodies, `stream_cli.rs`, `term.rs`, `update.rs`, `calibrate.rs`, `cascade/`, `vision/`, `sandbox.rs`, `score.rs`. Gate: HTTP contract parity + CLI golden outputs.
- **Phase 7 — Oracle retirement decision.** Only when every group gate is green does THOX decide whether `main` drops the Rust tree. Not scheduled; the oracle branch is permanent.

## Per-module inventory

Priority key: P0 = Phase 1 (done or starter), P1 = Phase 2, P2 = Phase 3, P3 = Phase 4, P4 = Phase 5, P5 = Phase 6. Parity approach per module follows its group above unless a module note says otherwise.

| `src/backend.rs` | 1482 |
| `src/calibrate.rs` | 698 |
| `src/cascade/chat.rs` | 208 |
| `src/cascade/mod.rs` | 412 |
| `src/chat.rs` | 1963 |
| `src/chats.rs` | 235 |
| `src/config.rs` | 586 |
| `src/cpu_moe.rs` | 7503 |
| `src/cpu_moe/avx_vnni.rs` | 2648 |
| `src/cpu_moe/kprefill.rs` | 343 |
| `src/cpu_moe/kquant_fma.rs` | 1010 |
| `src/cpu_moe/mxfp4.rs` | 251 |
| `src/cpu_moe/partial_q8k.rs` | 93 |
| `src/cpu_moe/q8o.rs` | 967 |
| `src/cpu_worker.rs` | 775 |
| `src/crew.rs` | 145 |
| `src/cuda/host_share.rs` | 50 |
| `src/cuda/mod.rs` | 4298 |
| `src/cuda/nvrtc.rs` | 180 |
| `src/cvec.rs` | 919 |
| `src/deepseek/chat.rs` | 293 |
| `src/deepseek/forward.rs` | 1236 |
| `src/deepseek/forward/queued.rs` | 193 |
| `src/deepseek/host_pins.rs` | 220 |
| `src/deepseek/host_prefill.rs` | 282 |
| `src/deepseek/mat.rs` | 3676 |
| `src/deepseek/mat/dev/attn.rs` | 262 |
| `src/deepseek/mat/dev/gdn.rs` | 110 |
| `src/deepseek/mat/dev/rows.rs` | 202 |
| `src/deepseek/mat/dev/tests.rs` | 1317 |
| `src/deepseek/mod.rs` | 272 |
| `src/deepseek/moves.rs` | 837 |
| `src/deepseek/ops.rs` | 284 |
| `src/deepseek/prefill_chain.rs` | 233 |
| `src/expert_cache.rs` | 1955 |
| `src/expert_cache/indirect.rs` | 1770 |
| `src/gemma4/forward.rs` | 736 |
| `src/gemma4/forward/gpu.rs` | 589 |
| `src/gemma4/forward/gpu_prefill.rs` | 323 |
| `src/gemma4/mod.rs` | 595 |
| `src/gguf.rs` | 1781 |
| `src/gigachat4/chat.rs` | 475 |
| `src/gigachat4/forward.rs` | 1064 |
| `src/gigachat4/mod.rs` | 120 |
| `src/glm/forward.rs` | 815 |
| `src/glm/mod.rs` | 535 |
| `src/gpu_arena/budget.rs` | 1323 |
| `src/gpu_arena/contiguous.rs` | 132 |
| `src/gpu_arena/mod.rs` | 98 |
| `src/gpu_arena/segmented.rs` | 61 |
| `src/gpu_arena/sparse.rs` | 168 |
| `src/gpu_arena/weights.rs` | 221 |
| `src/gpu_model.rs` | 8165 |
| `src/gpu_model/dense_stream.rs` | 4836 |
| `src/gpu_model/dense_stream_runtime.rs` | 1283 |
| `src/gpu_model/host_share.rs` | 133 |
| `src/gpu_model/pf_prof.rs` | 121 |
| `src/gpu_model/prefill.rs` | 3108 |
| `src/gpu_model/rpc.rs` | 685 |
| `src/grammar.rs` | 1304 |
| `src/hf.rs` | 115 |
| `src/hip/ffi.rs` | 563 |
| `src/hip/mod.rs` | 3947 |
| `src/host_attn.rs` | 1025 |
| `src/hy4/chat.rs` | 321 |
| `src/hy4/forward.rs` | 1138 |
| `src/hy4/mod.rs` | 127 |
| `src/hy4/placement.rs` | 365 |
| `src/hy4/warmup.rs` | 133 |
| `src/inkling2/chat.rs` | 828 |
| `src/inkling2/dspark.rs` | 1489 |
| `src/inkling2/forward.rs` | 1862 |
| `src/inkling2/forward/device.rs` | 2788 |
| `src/inkling2/forward/pool.rs` | 356 |
| `src/inkling2/forward/worker.rs` | 115 |
| `src/inkling2/mod.rs` | 133 |
| `src/kolibri/chat.rs` | 266 |
| `src/kolibri/forward.rs` | 743 |
| `src/kolibri/mod.rs` | 91 |
| `src/kv_turbo.rs` | 307 |
| `src/lib.rs` | 61 |
| `src/main.rs` | 10853 |
| `src/mcp.rs` | 298 |
| `src/mellum/config.rs` | 139 |
| `src/mellum/cpu.rs` | 489 |
| `src/mellum/gguf.rs` | 539 |
| `src/mellum/mod.rs` | 6 |
| `src/memory.rs` | 1748 |
| `src/memory/windows_controls.rs` | 698 |
| `src/model.rs` | 3122 |
| `src/model/cpu_kv.rs` | 215 |
| `src/model/delta_avx2.rs` | 103 |
| `src/model/flash_attention.rs` | 1057 |
| `src/model/rollback.rs` | 1010 |
| `src/model/swa.rs` | 196 |
| `src/muse_glimmer/dev.rs` | 297 |
| `src/muse_glimmer/dflash.rs` | 558 |
| `src/muse_glimmer/forward.rs` | 736 |
| `src/muse_glimmer/mod.rs` | 969 |
| `src/nemochonk/chat.rs` | 959 |
| `src/nemochonk/dev.rs` | 379 |
| `src/nemochonk/forward.rs` | 3052 |
| `src/nemochonk/forward/mtp.rs` | 291 |
| `src/nemochonk/mod.rs` | 185 |
| `src/ngram.rs` | 1302 |
| `src/ops.rs` | 1036 |
| `src/ops/reductions.rs` | 405 |
| `src/quant/mod.rs` | 970 |
| `src/quant/tables.rs` | 14 |
| `src/quant/tq_lut.rs` | 4 |
| `src/raon/chat.rs` | 397 |
| `src/raon/dflash.rs` | 442 |
| `src/raon/forward.rs` | 1521 |
| `src/raon/mod.rs` | 188 |
| `src/sampling.rs` | 237 |
| `src/sandbox.rs` | 831 |
| `src/score.rs` | 256 |
| `src/serve.rs` | 2184 |
| `src/spark/gpu.rs` | 440 |
| `src/spark/mixer.rs` | 289 |
| `src/spark/mod.rs` | 551 |
| `src/spark/weights.rs` | 283 |
| `src/stream_cli.rs` | 1072 |
| `src/term.rs` | 1789 |
| `src/testutil.rs` | 151 |
| `src/tokenizer.rs` | 419 |
| `src/update.rs` | 145 |
| `src/vision/deepseek.rs` | 179 |
| `src/vision/image.rs` | 663 |
| `src/vision/mmproj.rs` | 297 |
| `src/vision/mod.rs` | 14 |
| `src/vision/projector.rs` | 1424 |
| `src/vision/prompt.rs` | 166 |
| `src/vision/video.rs` | 752 |
| `src/vulkan/mod.rs` | 6087 |
| `src/vulkan/preflight.rs` | 141 |
| `src/vulkan/spv_smem.rs` | 427 |
| `src/weights.rs` | 1422 |
TOTAL 138 files

## Phase 1 port coverage detail

| Emerald file | Rust oracle | Coverage |
|---|---|---|
| `emerald/package.emerald` | `Cargo.toml` | Manifest equivalent: name `emeraldstrata`, license, attribution, upstream link |
| `emerald/src/main.emerald` | `src/main.rs` (10,853) | Command surface only: `Cli`, `Engine` flag set with oracle defaults, `Cmd` (14 subcommands), `CalibrateSub::Spec`, `range(...)` validators. Bodies are loud NOT PORTED stubs |
| `emerald/src/config.emerald` | `src/config.rs` (586) | Summarised-but-faithful: all structs/fields, arch table, Hadamard rotation math + 2 of 3 oracle tests, support predicates, `from_gguf` read path. Elided: `Hadamard::from_gguf` body, MiniCPM5 shape loop, mHC/phys_layer derivation, Mellum validation |
| `emerald/src/sampling.emerald` | `src/sampling.rs` (237) | Complete: all logic and all 8 oracle test cases with identical expected values |

## Honest boundaries

- No Emerald file in this repo has been compiled or run. Emerald/Blood is pre-alpha; THOX has no working Emerald compiler yet.
- No benchmark in this repo is an Emerald result. Upstream Rust numbers quoted in the README are labelled as upstream Rust results.
- EmeraldStrata may not be sold as an inference engine under the RustingStrata License 1.0 (see README and NOTICE).
