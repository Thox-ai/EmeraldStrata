# EmeraldStrata — Emerald Rewrite Specification

**Status:** Rewrite in progress. Phase 6 pass landed 2026-12-29 (the whole `cpu_moe` CPU-engine group: q8o, kquant_fma policy + scalar-equivalent FMA references, kprefill surface, mxfp4 pack, partial_q8k, avx_vnni scalar equivalent, and the cpu_moe.rs scalar core); all landed ports compiler-checked and unit-tested under Blood 0.0.26 (106 in-language tests); no working Emerald engine yet.
**Upstream oracle:** RustingStrata v1.9.1, upstream HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`, preserved on branch `rust-oracle-v1.9.1`.
**Original author:** Vasyl Trefilov / RustingStudio. **License:** RustingStrata License 1.0 (see `LICENSE.md`, `NOTICE.md`).
**Emerald language:** THOX fork-track of Blood 0.0.26 (pre-alpha). Emerald syntax is Blood 0.0.26 syntax exactly; commands run as `blood` until the compiler rename lands.

## Toolchain state for this spec

**Installed and verified (2026-12-29, Phase 2).** Blood 0.0.26 (`blood 0.0.26 (#26b18274, store vintage #33f2e756)`) is installed user-local on the build Mac (mac-tommy) at `~/.local/blood-0.0.26/`, from the official `anomalyco/blood` release tarball `blood-0.0.26-macos-arm64.tar.gz`, SHA-256 verified against the release's SHA256SUMS.txt (`d057a989731a975d68da322a5cee546b72dff5a0553ae9a7df0bf3cdbe2bf028`) before extraction; the tarball contents were inspected first (binaries, std store, docs; no install script). The finish gate per module is `blood check` + `blood lint` + `blood test`.

Verification method: the toolchain reads `.blood` file names, so the gate runs over a scratch copy of `emerald/` with files renamed `.emerald` → `.blood` (package manifest included). The `.emerald` files in this repo are byte-identical to the checked copies. Current gate result over all landed ports (package, main, config, sampling, gguf, tokenizer, quant, quant tables, weights, ops, ops_reductions, model and the model/ group): `blood check` OK; `blood test` 86 picked, 86 passed, 0 failed; `blood lint` reports only `unwired_export` warnings (public library functions not yet reached from a runnable entry point — expected mid-port), `bool_param_flag` advice on `preload_ple_should_start` and `flash_try_attention` (multi-bool signatures mirror the Rust oracle and are kept deliberately), `while_push_grow` advice on `push_qsa_key` and `kvbuf_resize_zero` (resize semantics mirror the oracle), `silent_catch` warnings in rollback test assertions (the catch-all arm is the failure assertion), and `needless_clone` advice in one test helper.

Phase 1's ports were written against a skill summary of Blood syntax, not the compiler; several constructs were invented and did not parse. Phase 2 rewrote all Phase 1 ports into verified Blood 0.0.26 syntax against the real toolchain and the installed `blood guide`. One real bug was found and fixed in the process: Phase 1's `config.emerald` OWN_ARCHS list carried module names instead of the oracle's `general.architecture` strings (for example `spark` instead of `kazet`, `inkling2` instead of `inkling2_loop`); the corrected values are verified against `src/config.rs` and covered by tests.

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
- **Phase 1 — Pure-logic starter ports (done; superseded by the Phase 2 syntax rewrite).** `emerald/package.emerald`, `emerald/src/main.emerald` (command surface), `emerald/src/config.emerald` (summarised-but-faithful), `emerald/src/sampling.emerald` (complete). All four were rewritten into verified Blood 0.0.26 syntax in Phase 2; the Phase 1 drafts did not parse under the real compiler.
- **Phase 2 — GGUF + tokenizer + model core (in progress).** Port `gguf.rs`, `tokenizer.rs`, `weights.rs`, `quant/`, `ops*`, `model*`. Gate: fixture parity exact (metadata, token ids), kernel tolerances met. Landed: `gguf.rs` parsing core plus (Phase 3 pass, 2026-12-29) its per-tensor truncation check and single-file expert ranges completed via quant row_bytes, `tokenizer.rs` pure logic (BPE engine NOT PORTED, declared), `quant/` complete (mod + tables + tq_lut), `weights.rs` pure core (OS facilities NOT PORTED, declared), `config.rs` completed (all Phase 1 elisions ported, including `mellum/config.rs`), `sampling.rs` and the `main.rs` command surface verified. Rust oracle health: `cargo check` on the untouched Rust tree passes (5 pre-existing upstream warnings, 2026-12-29); oracle parity spot-checks on the same vectors the Emerald ports pass: `cargo test --release quant::` 7/7, `cargo test --release tokenizer::` 4/4 (2026-12-29). Landed in the Phase 4 pass (2026-12-29): `ops.rs` and `ops/reductions.rs` complete (all 23 oracle tests ported; Rust-side parity `cargo test --release ops::` passes the same 23 cases — 13 ops + 10 reductions — within its 29-test filter result, the other 6 being `deepseek::ops`), and the `model.rs` pure core (LoRA types + adapter parser over an in-memory Gguf, `rope_cs_slice`, `select_experts`, `push_qsa_key`, `State` construction and byte counters; the Model forward, rollback and KvBuf storage are NOT PORTED, declared in the file header; Rust-side `cargo test --release model::tests::` passes all 18 oracle tests, of which the 3 pure ones are ported). Landed in the Phase 5 pass (2026-12-29): the whole `model/` group — `cpu_kv.rs` and `swa.rs` complete, `delta_avx2.rs` as its scalar equivalent (the AVX2 kernel is not ported; the scalar reference math is, bit-exact against the oracle's own test reference), `rollback.rs` save/restore/rollback logic complete and wired into `model.emerald`'s State (which now holds the real snapshot/journal Option payloads; verify_with_rollback's stepping loop and rollback_tokens' replay paths stay NOT PORTED with the Model forward), and `flash_attention.rs`'s pure math core (SIMD kernels, Rayon parallelism and the env gate NOT PORTED, declared). Blood-side tests: 13 new (86 total). Rust-side parity on the Mac clone: `cargo test --release model::cpu_kv` 2/2, `model::swa` 1/1, `model::rollback` 3/3, `model::flash_attention` 6/6 — all Model-bound on the Rust side; the Blood ports verify the same logic at the State/buffer level (the delta_avx2 oracle test is target-gated to x86_64 AVX2 and does not exist in the arm64 Mac build: 0 tests matched, so delta's Rust-side parity on this host is the in-test scalar reference itself). Phase 2's module list is now complete; next in order is Phase 3 (CPU engine): `cpu_moe.rs`.
- **Phase 3 — CPU engine (complete).** Port `cpu_moe*`, `cpu_worker.rs`, `expert_cache*`, `memory*`. Gate: token-exact greedy fixtures. Landed in the Phase 6 pass (2026-12-29): the whole `cpu_moe` group — `q8o.rs` complete, `kquant_fma.rs` (dispatch policy complete; FMA kernels as their scalar-equivalent oracle test references), `kprefill.rs` pure surface + scalar matmul form, `mxfp4.rs` pure core (pack permutation + eligibility), `partial_q8k.rs` (eligibility + scalar matmul), `avx_vnni.rs` as its scalar equivalent (dispatch surface complete; VNNI kernels NOT PORTED, declared), and `cpu_moe.rs` scalar core (Q8K quantize, the full dedicated scalar dot set, float dots, sequential matvec_q8k, X8 block geometry, ready-chunk claim arithmetic; the affine shared path, the inline avx2/SSSE3/AVX-512 modules, runtime dispatch, the X8/prefill tiles and the Model-bound threaded experts forward are NOT PORTED, declared in the file header). Blood-side tests: 20 new (106 total). Rust-side parity on the Mac clone: `cargo test --release cpu_moe` 34 passed / 0 failed / 1 ignored (the tq_dot_speed bench) — every ported case passes on the Rust side too, including quantize_q8k_avx2_matches_scalar_reference and the x8/ptq1r tile tests (they run on arm64 through the oracle fallback paths). avx_vnni has no Rust tests; its parity source is the scalar dot set it dispatches to, labelled as such in the port. One real bug found by this pass in the Phase 3 quant port: `q3k_scales` read a fourth scale u32 at byte 108 (out of bounds for a 110-byte Q3K block, and overwritten before use); the oracle reads three. Fixed in quant.emerald; the cpu_moe int-dot parity test is what caught it. Next in order: `cpu_worker.rs`, `expert_cache.rs` + `expert_cache/indirect.rs`, `memory.rs` + `memory/windows_controls.rs`. Landed in the Phase 7 pass (2026-12-29), completing Phase 3: `cpu_worker.rs` pure logic (mailbox geometry, the tail-skip ranking tail_keep/cpu_picks complete, skip_word, the wait and bounded-wait decision predicates as single-step checks over supplied words, read_missed_y over an in-memory mailbox, the wait-timeout env rule, the scalar read_wc copy; the CpuWorker thread, HostExperts, the spin/sleep wait loops, process atomics, Linux core pinning and the SSE4.1 streaming path are NOT PORTED, declared in the file header), `expert_cache.rs` policy core (addressing parse, slot geometry, pool_slots/retry_frac in their gpu_arena-delegated form, the Evicted slab's FreeOffsets allocator, routing counts record/decay/blend, cold ranking, the swap DECISION as ec_swap_plan, residency accounting, mapped-mode address arithmetic, profile_update; every Backend/GPU placement, resize, sync and file path is NOT PORTED, declared), `expert_cache/indirect.rs` pure slot/segment logic (segment target rule, SegmentPlan in its gpu_arena-delegated form, initial slot locations, logical-slot allocation, vacant-physical-slot enumeration, sync byte accounting; the transactional resize and all device copies are NOT PORTED, declared), `memory.rs` pure logic complete (the full watchdog predicate set with every threshold, the floor rule, the governor target math quota_step/trim_cooldown/gov_file_room/sustainable_target_cap/anon_safe_*/gov_target, ram_cap over a supplied total; OS counter reads, the watchdog/governor threads and the atomic counters are NOT PORTED, declared — every predicate takes its measurements as parameters), and `memory/windows_controls.rs`'s platform-independent core (parse_system_pagefile_entries complete with its full oracle test set, the consumed-counter shapes, the trimmer's quota-min rule; all Win32/NT FFI is NOT PORTED, declared). Blood-side tests: 50 new (156 total). Rust-side parity on the Mac clone: `cargo test --release cpu_worker` 11/11 (the 3 thread/clock tests stay unported with the threading; the 8 pure cases are ported), `cargo test --release expert_cache` 23 passed / 1 ignored in the main binary plus 1 passed in a second binary (the ported pure cases — host slab, pool_slots, fully_resident, mapped accounting, active_set, profile_update, retry_frac, blend — pass on the Rust side too; the Backend/Model-bound cases stay unported), `cargo test --release memory::` 31/31 (19 memory + 12 windows_controls; every pure case is ported — the OS/state cases ram_guards_opt_in_gate and watchdog_measurements_do_not_panic stay unported with the facilities they exercise, and cgroup_limit_caps_total is cfg-Linux and does not exist in the macOS build). The gpu_arena helper contracts the expert_cache ports delegate to (pool_slots/retry_frac, SegmentPlan, FreeOffsets) also pass on the Rust side under `cargo test --release gpu_arena`. Phase 3 is complete; next is Phase 4 (GPU backends + GPU runtime): `backend.rs`, then `cuda/`, `vulkan/`, `gpu_model*`, `gpu_arena/`, `hip/`.
- **Phase 4 — GPU backends + GPU runtime (in progress).** Port `backend.rs`, `cuda/`, `vulkan/`, `gpu_model*`, `gpu_arena/`, then `hip/`. Gate: logits parity on named hardware per backend (no GPU host is available to this lane: the gate is discharged as pure-logic parity against the oracle's own unit tests, and device execution is never claimed). GPU GROUP INVENTORY (measured 2026-12-29, Phase 8 pass; 37,509 LOC total): `backend.rs` 1,482 (dispatch + capability surface; driver-bound), `gpu_arena/` 2,003 (budget 1,323, weights 221, sparse 168, contiguous 132, mod 98, segmented 61 — allocation POLICY, almost entirely pure), `gpu_model.rs` 8,165 + `gpu_model/` 10,166 (dense_stream 4,836, prefill 3,108, dense_stream_runtime 1,283, rpc 685, host_share 133, pf_prof 121 — runtime, device-bound), `cuda/` 4,528 (mod 4,298, nvrtc 180, host_share 50 — driver FFI + kernels), `vulkan/` 6,655 (mod 6,087, spv_smem 427, preflight 141 — driver FFI + shaders; spv_smem is a pure SPIR-V parser over committed shader bytes, data-bound), `hip/` 4,510 (mod 3,947, ffi 563 — driver FFI). Purity classes: PURE (port completely) = gpu_arena arithmetic/policy, backend dispatch/predicates, nvrtc names, spv_smem parser; DATA (port as values/tables) = capability/feature tables in cuda/vulkan entry modules; DEVICE (declare, never fake) = all driver FFI, kernel bodies, shader binaries, device memory operations, gpu_model runtime. Landed in the Phase 8 pass (2026-12-29): `backend.rs` pure core (dispatch, device_order, check_devices, check_margin with the strict/floor switches as parameters, Buf view arithmetic, mrope_segments, f16 upload conversion, AsyncCopyCapability, the trait capability surface as data; all device operations declared NOT PORTED), the whole `gpu_arena/` group in canonical ga_ form (mod/contiguous/segmented/sparse/weights complete; budget accounting complete — DeviceBudget/DeviceLedger/reservation lifecycle as pure functions, live device probes declared), and `cuda/nvrtc.rs` names() (FFI declared). This completes the gpu_arena contracts the Phase 7 expert_cache ports delegated to (ec_ forms now have canonical ga_ sources). Blood-side tests: 38 new (194 total). Rust-side parity on the Mac clone: `cargo test --release backend::` 7/7, `gpu_arena` filter 22 passed (the 21 gpu_arena module tests, all ported, plus one neighbouring match), `cuda::nvrtc` 1/1 — all on a host with no GPU: these are the oracle's host-runnable pure tests; every GPU-hardware-dependent test in cuda/vulkan/hip/gpu_model is unrunnable here and stays unverified on device, stated plainly. Next in Phase 4 order: `vulkan/spv_smem.rs` (427, pure parser; Rust-side 6/6 host-runnable), then `gpu_model` pure surfaces (host_share/pf_prof arithmetic), then the cuda/vulkan entry-module capability tables as data.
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

## Port coverage detail (Phases 1–8, as of 2026-12-29)

All rows below are verified with Blood 0.0.26 (`blood check` OK, `blood test` green) via the renamed scratch copy described in the toolchain section.

| Emerald file | Rust oracle | Emerald LOC | Tests | Coverage |
|---|---|---:|---:|---|
| `emerald/package.emerald` | `Cargo.toml` | 24 | — | Real Blood 0.0.26 manifest (`Package { name, version, entry }`); metadata the format has no fields for lives in README/NOTICE (see file header) |
| `emerald/src/main.emerald` | `src/main.rs` (10,853) | 460 | 3 | Command surface only: `Cli`, `Engine` flag set with oracle defaults, `Cmd` (14 subcommands), `CalibrateSub::Spec`, `range(...)` validators, hand-rolled number parsers. Bodies, `parse_cli` (clap) and the env-reading chunk helpers are loud NOT PORTED stubs |
| `emerald/src/config.emerald` | `src/config.rs` (586) + `src/mellum/config.rs` (139) | 1,399 | 7 | Complete: arch table (OWN_ARCHS values corrected against the oracle in Phase 2), `ModelConfig::from_gguf`, full `Hadamard::from_gguf`, MiniCPM5 shape validation, mHC/phys-layer derivation, Mellum layout + YaRN validation, Eagle3/DFlash configs, support predicates. All 3 oracle Hadamard/config tests + the MiniCPM5 load-rejection test ported |
| `emerald/src/sampling.emerald` | `src/sampling.rs` (237) | 294 | 8 | Complete: all logic and all 8 oracle test cases with identical expected values |
| `emerald/src/gguf.emerald` | `src/gguf.rs` (1,781) | 814 | 7 | Parsing core complete plus (Phase 3) `gguf_bytes` (row-bytes bounds via quant), the per-tensor truncation check (`gguf_validate_truncation`, oracle message) and single-file expert ranges / expert tensor listing (file offsets in place of mapped addresses, declared). NOT PORTED (loud stubs, reasons in header): file open/mmap/split shards, PLE substitution and preload threads, the safetensors conversion subsystem |
| `emerald/src/tokenizer.emerald` | `src/tokenizer.rs` (419) | 523 | 8 | Pure logic complete: pre-tokenizer pattern constants byte-for-byte (incl. RAON), GPT-2 byte alphabet, merge filtering, BOS derivation, full EOS derivation (gpt2 + gemma4 paths), id/byte/grammar accessors, support predicates (incl. Spark arch gate). NOT PORTED (loud stubs): BPE encode/decode and `from_gguf` construction — the tokenizers-crate engine, regex pre-tokenizer and NFC normalisation have no Blood 0.0.26 std equivalent |
| `emerald/src/quant.emerald` | `src/quant/mod.rs` (970) | 1,236 | 8 | Complete: `GgmlType` (all 38 types, oracle error strings incl. Gyro TQP rejection), type geometry (`float_x`/`block_elems`/`block_bytes`/`gpu`/`row_bytes`/`name`), FP8 LUT helpers (computed from the oracle formulas, identical values), `dequant_row` for every type (K-quants, IQ grids, trellis, affine ternary, MXFP4/MXFP8, NVFP4), TQ state/points/stream, PTQ1_0 repack, exact BF16→MXFP8 conversion. All 7 oracle tests ported; Rust-side `cargo test --release quant::` also passes 7/7 on the same vectors. Phase 6 correction: `q3k_scales` now reads the oracle's three scale u32s (the port previously read a fourth at byte 108, out of bounds for a 110-byte block); caught by the cpu_moe int-dot parity test. Declared adaptations: TQ_STATES cache computed on demand; `dequant_row` returns an owned Vec; stored closures cannot capture in Blood, so decoders write the output row directly instead of the oracle's emit-closure pattern |
| `emerald/src/quant_tables.emerald` | `src/quant/tables.rs` (14) + `src/quant/tq_lut.rs` (4) | 1,152 | — (exercised by the quant tests) | Complete: IQ2XXS / IQ3XXS / IQ1S grids, IQ2S/IQ3S codebooks and sign tables, TQ LUT — ~10,048 values converted value-for-value from the oracle source by script |
| `emerald/src/weights.emerald` | `src/weights.rs` (1,422) | 813 | 5 | Pure core: owned `Tensor` with row/expert views, sequential matvec/matmul, `weights_new` construction including all synthesised splits (qkv_gate, ssm beta/alpha, ssm_ba regroup, hc down/inject) and the DFlash/EAGLE3 aux remaps, `weights_get` (built → main → aux, alias fallback, NVFP4 `<stem>.scale`), `weights_layer`, `weights_validate`, PTQ1_0 repack, mountinfo parsing and the preload-thread heuristic (oracle tests ported). NOT PORTED (declared): OS facilities (madvise/mlock/preload threads/DirectRows/RAM probes), LoRA bake (needs `model::Lora` + the memory module), tiled matmul (the oracle's sgemm_nt sums in a different order) |

| `emerald/src/ops.emerald` | `src/ops.rs` (1,036) | 1,339 | 13 | Complete: scalar ops (rms_norm, l2_norm, activations, softmax/softmax_sink, layer_norm, GELU), the full RoPE family (RopeFreq neox/yarn, neox/norm/vision/vision_norm/mrope, imrope_axis), packed grouped attention (pack_heads, head_dots, packed_dots, grouped_attention; const generics become a runtime head count over a flat packed layout, accumulation order unchanged), top_k/argmax (f32 total_cmp reproduced exactly by a total-order bit key; full sort in place of select_nth, identical result), and the whole Sampler (repeat/presence/frequency/DRY penalties, cands/draw, pick/accept in full, _mut and _topk forms, draft_dist, accept_dist; xorshift RNG). All 13 oracle tests ported; Rust-side `cargo test --release ops::` passes the same 13 cases. NOT PORTED (declared): Sampler.limit (grammar::Constraint, Phase 6), seed from the clock, dry_breakers (BPE decode + global cache) |
| `emerald/src/ops_reductions.emerald` | `src/ops/reductions.rs` (405) | 374 | 10 | Complete: ReductionPrecision/ReductionPolicy, FP64-accumulation RMSNorm and softmax (incl. sink form) following the llama.cpp ggml reduction contract the oracle documents, and the Fp32/Fp64 dispatchers (Fp32 paths bit-identical to ops). All 10 oracle tests ported; Rust-side parity passes the same 10 cases |
| `emerald/src/model.emerald` | `src/model.rs` (3,122) | 575 | 4 | Pure core: LoraEntry/Lora types, load_lora's parsing core over an in-memory Gguf (`load_lora_from_gguf`; the oracle's adapter test ported in in-memory form), rope_cs_slice, select_experts (oracle MiniCPM5 test ported), push_qsa_key + PLE/QSA constants (oracle QSA test ported; finish callback returns the finished block), LayerState/State construction with the oracle's exact size math (state_new/state_new_with_kv, Mtp default, reset, K/V byte counters — real since Phase 5, over the ported KvBuf), model_ram_estimate arithmetic, and (Phase 5) State's real saved/undo payloads with rollback byte counters reading them. NOT PORTED (declared): the Model struct and its entire forward (load/prefill/layer bodies, ~1,700 lines; needs cpu_moe kernels, mellum cpu, Weights lifetimes), load_lora path form (GGUF file open). 3 of the 4 tests are the oracle's own pure tests; the 4th (State construction) checks the oracle's size formulas; the other 15 oracle model tests need Model::load or GGUF files and stay unported |
| `emerald/src/model_cpu_kv.emerald` | `src/model/cpu_kv.rs` (215) | 265 | 2 | Complete: CpuKvPrecision and the full KvBuf storage enum (F32/F16 via Blood std.f16, bit-exact conversions), push/write_slice/write_row/resize_zero/set/row_to_f32/dot_slice/axpy_slice with the oracle's accumulation order, logical/allocated byte counters, plus the truncate/slice-clone/copy-slice helpers the rollback port shares. The oracle's storage/roundtrip test is ported with the same values; its Model-bound Qwen3 test stays unported with the forward. Declared adaptations: Blood Vec has reserve but no reserve_exact (kvbuf_reserve_exact calls reserve), and Blood's Vec growth differs from the Rust allocator's, so the oracle's cross-precision capacity equality is not asserted (logical bytes are exact) |
| `emerald/src/model_swa.emerald` | `src/model/swa.rs` (196) | 128 | 3 | Complete: ring_slot and write_row (unbounded append; bounded ring growth with the oracle's exact target arithmetic) over the ported KvBuf. The oracle's only test is Model-bound and stays unported; the ported tests exercise write_row at the buffer level with the oracle's window (W=4), crossing points and length/content assertions for both precisions (the capacity-bound assertion is allocator-specific and not ported — Blood's reserve may over-grant, see cpu_kv row) |
| `emerald/src/model_delta.emerald` | `src/model/delta_avx2.rs` (103) | 113 | 1 | Scalar-equivalent complete: delta_update implements the oracle kernel's scalar reference math exactly (per-row decay, dot with k in increasing key order, beta update, dot with q, scale), and the oracle's test is ported unchanged in structure (LCG seed 617, decay/beta cycles, 12 updates, bit-exact state + output assertions). The AVX2 transpose/FMA kernel itself is NOT PORTED and not faked; the port proves the scalar math, which is also the SIMD kernel's contract. Rust-side parity note: the oracle test is target-gated to x86_64 AVX2 and does not exist in the arm64 Mac build |
| `emerald/src/model_rollback.emerald` | `src/model/rollback.rs` (1,010) | 806 | 4 | Logic complete: QSA tail capture/restore, LayerSnapshot/StateSnapshot capture + validated restore (oracle error strings verbatim) + payload bytes, RowUndo/LayerAttnUndo/StepUndo capture/apply/byte counters, RollbackJournal counters + base restore + journal construction (journal_begin + step_undo_capture_before), save_state/restore_state/commit_rollback/rollback operating on model's State, and rollback_tokens' validation + pure delegation path. NOT PORTED (declared): verify_with_rollback's stepping loop and rollback_tokens' replay paths (Model::step_raw, the unported forward); the oracle's 3 Model-bound tests stay unported — the ported tests rebuild the same scenarios at State level (save/restore across ring wraps, O(R) journal rewind, error cases, prefix validation). Declared adaptation: restores rebuild buffers, so capacities after restore can differ from the oracle's (contents and logical bytes identical). Rust-side parity: `cargo test --release model::rollback` 3/3 |
| `emerald/src/model_flash_attention.emerald` | `src/model/flash_attention.rs` (1,057) | 370 | 3 | Pure math core: full eligibility/bounds validation with the oracle's fallback contract, flash_group blocked online softmax (TILE_KV = 64, Fp32/Fp64Accum policies, summation order mirrored via the ops port's pack_heads/head_dots), both GQA dispatch shapes sequentially, scalar f16 widening / slice scaling / axpy_heads. NOT PORTED (declared): the AVX/F16C/AVX2+FMA SIMD kernels and SimdCaps detection (the oracle's scalar fallbacks run instead), Rayon parallelism (sequential branches, identical outputs), and cpu_flash_attn_enabled's env read (no Blood env getter). The oracle's two-pass equivalence test is ported in reduced shape sets (4 shapes x 5 tile lengths x 4 KV format pairs x 2 policies, tolerance 1e-5 as in the oracle) plus its fallback and -inf/NaN cases; Rust-side parity: `cargo test --release model::flash_attention` 6/6 |
| `emerald/src/cpu_moe.emerald` | `src/cpu_moe.rs` (7,503) | 1,092 | 5 | Scalar core: Q8K quantize (the oracle's scalar signed-peak path, never -128), the full dedicated scalar dot set (IQ2/IQ3 grids, IQ1S/IQ1M, IQ4XS/IQ4NL, NVFP4, Q2K/Q3K/Q2_0/TQ1_0, the affine Q4 layout family, Q8_0, Q4K/Q5K/Q6K) with float accumulation order mirrored, the trellis/MXFP8/F8 float dots + float_dot dispatch, sequential matvec_q8k, X8 block geometry constants, ready-chunk claim arithmetic, prefer_shared_int default. NOT PORTED (declared): the affine shared-integer path (quant's emit-closure unpack API has no Blood counterpart; the oracle affine dot/matrix tests stay unported), the inline avx2 module (~3,100 lines), SSSE3 dots, the AVX-512 TQ tile path, CPUID/env/fn-pointer dispatch (predicates return the scalar-build answers; env gates are parameters), the X8 tile kernels and prefill tiles, Mellum grouped dots, PTQ1R tiles, Q8O/partial entry glue, and the Model-bound threaded experts forward (the phase declared stopping point). Tests ported: int dots vs dequant (22 dedicated types; the oracle's affine types excluded with the path), q8k_never_holds_minus_128, trellis + mxfp8/f8 float dots vs dequant (Tensor::row scale semantics reproduced), claim_down + flip/affine gates. Rust-side parity: `cargo test --release cpu_moe` 34 passed / 0 failed / 1 ignored overall (see the submodule rows) |
| `emerald/src/cpu_moe_q8o.emerald` | `src/cpu_moe/q8o.rs` (967) | 502 | 5 | Complete scalar core: Q8O quantize (direct-inverse, ties-even), the four packed unpack families (Q4_0/Q5_0/Q8_0/IQ4NL), scalar dot, row_group sequential form, the Q8_1-contract matmul_q8a (8-lane FMA order, offset accumulated separately), ggml_uses table, input fingerprint (FNV-1a; pointer mixing dropped, declared). NOT PORTED (declared): AVX2/SSSE3/AVX-512 dot kernels and their CPUID/env gates (the port is the oracle's scalar build: q8o_simd_enabled = false), the Q8K-cache matvec/mm entry points (they consume cpu_moe int_dot dispatch, itself NOT PORTED; the sequential cores they wrap are ported). Q8OScratch::quantize rebuilds the buffer value (Blood ownership); the oracle pointer-reuse assertion is not ported, declared. 5 of the oracle 8 q8o tests ported (the 3 cache tests need the dispatch entry points); Rust-side `cargo test --release cpu_moe::q8o` 8/8 |
| `emerald/src/cpu_moe_kquant_fma.emerald` | `src/cpu_moe/kquant_fma.rs` (1,010) | 323 | 2 | Dispatch policy complete (ScalarOrder default; SimdFma opt-in via STRATA_KQUANT_FMA, env value as parameter; kernel identity as tag enums in place of fn pointers) and the FMA accumulation contract as scalar equivalents: the oracle test module's scalar FMA references (ref_q4k/ref_q6k, llama.cpp 7b923e6 lane order) ported as the kernels' Emerald form. NOT PORTED (declared): the AVX2+FMA / AVX-VNNI / AVX-512 VNNI kernels themselves and their CPUID gates (kquant_is_supported = false, the answer on any host without the intrinsics). Both non-gated oracle tests ported (reference agreement at 1e-4, policy surface); Rust-side `cargo test --release cpu_moe::kquant_fma` 2/2 |
| `emerald/src/cpu_moe_avx_vnni.emerald` | `src/cpu_moe/avx_vnni.rs` (2,648) | 273 | 2 | Scalar equivalent: the full dispatch surface (VnniVariant from STRATA_AVXVNNI_VARIANT, select_dot/select_dot4/select_span_dot tag tables for Q4K/Q5K/Q6K x Pack/Dpwssd) and the scalar dot/dot4 forms the selections resolve to (the cpu_moe scalar dots, bit-identical to the Dpwssd contract the module documents). NOT PORTED (declared): the packed VNNI kernels themselves, the Dpwssd kernels, CPUID detection (vnni_has_avx_vnni = false), and Q5K Pack divergent f32 rounding order (documented in the oracle; not reproduced). The oracle module has no Rust tests; parity is against the scalar dot set (ported test asserts bit-equality with cmoe_dot_q4k/q6k and the dequant tolerance) |
| `emerald/src/cpu_moe_mxfp4.emerald` | `src/cpu_moe/mxfp4.rs` (251) | 107 | 2 | Pure core complete: the pack() 8x8 transpose permutation (verified for all 256 positions) and the rows() eligibility predicate (CPUID/env inputs as parameters). NOT PORTED (declared): the AVX512-VNNI/VBMI packed-dot kernel and the Rayon row split — mxfp4_rows returns None, which is also the oracle's answer without that hardware. The oracle only non-gated test (partial_blocks_fall_back) ported; Rust-side `cargo test --release cpu_moe::mxfp4` matched 0 tests on arm64 (its kernel test is cfg-gated to the AVX-512 feature set) |
| `emerald/src/cpu_moe_partial_q8k.emerald` | `src/cpu_moe/partial_q8k.rs` (93) | 150 | 2 | Complete: the eligibility predicate (affine geometry via cpu_moe's ported gate) and the scalar partial matmul. Declared substitution: the oracle's inner product is quant's AFFINE dot; the port uses cpu_moe dedicated scalar dots — integer parts identical, f32 bits may differ from the affine path accumulation; the oracle's own assertions for this module (batch == single-row bits, dequant reference at 1e-4) hold for the dedicated dots and are ported unchanged. Both oracle tests ported; Rust-side `cargo test --release cpu_moe::partial_q8k` 2/2 |
| `emerald/src/cpu_moe_kprefill.emerald` | `src/cpu_moe/kprefill.rs` (343) | 144 | 2 | Pure surface complete: the STRATA_KPREFILL gate, the K-quant type table, the x8 crossover table, and the non-AVX2 scalar matmul form (rows via the scalar dots, the oracle's own fallback arithmetic). NOT PORTED (declared): the X8 repack layout and tile kernels and the AVX2 construction gate (kprefill_new_available = false — the oracle's answer on any non-AVX2 host, this Mac included). Both oracle tests ported in scalar form (type/dot-mismatch rejections; tails == single dots asserted bit-exact on Q4K); Rust-side `cargo test --release cpu_moe::kprefill` 2/2 |
| `emerald/src/backend.emerald` | `src/backend.rs` (1,482) | 977 | 14 | Pure core: constants (ATT_SPLITS/GEMM_BM/INDIRECT_STRIDE_FLAG/SAME_X/BATCHED/MOE_GATE_X), att_gqa_min (env as parameter, hand-written i32 parse), check_devices, device_order (all 7 oracle cases), mrope_segments + address arithmetic, Buf view bounds arithmetic (owner tag stands in for Arc identity, declared), f16_to_f32 via quant's dequant_row, upload_type, AsyncCopyCapability predicates, check_margin with strict-depth/margin-floor as parameters (all oracle margin cases exact), the Backend/Portions trait surface as BackendCaps data. All 7 oracle tests ported. NOT PORTED (declared): open/open_all + device probing, every Backend device method, Portions device ops, timers, the SIDE_BYTES/MARGIN_FLOOR/StrictMargin globals, rope dispatch |
| `emerald/src/gpu_arena.emerald` | `src/gpu_arena/{mod,contiguous,segmented,sparse,weights}.rs` (680) | 763 | 8 | Canonical ga_ forms complete: StorageStrategy select_for_capability + as_str, ReclamationTarget, pool_slots/retry_frac/FreeOffsets (source contracts for the Phase 7 ec_ delegated copies), SegmentPlan, FreeRanges + portion arithmetic, weight-chunk packing + OwnedAllocTracker in value form. 7 oracle tests ported + 1 extra. NOT PORTED (declared): grow_portions and all Backend::Portions device binding, WeightArena::upload |
| `emerald/src/gpu_arena_budget.emerald` | `src/gpu_arena/budget.rs` (1,323) | 1,246 | 15 | Accounting complete: reserve/headroom/slack arithmetic with all constants, DeviceBudget + parts + invariants, DeviceLedger (categories, expert commit/eviction telemetry, host memory, reconcile), ExpertBudgetReservation checked arithmetic with oracle error strings as data, the full transactional reservation lifecycle as pure functions. All 14 oracle tests ported + 1 extra. NOT PORTED (declared): live device probes (Backend usage queries), formatted summary strings (numeric parts instead, cpu_worker precedent) |
| `emerald/src/cuda_nvrtc.emerald` | `src/cuda/nvrtc.rs` (180) | 81 | 1 | names() complete: the NVRTC candidate list (forced-path short-circuit, Windows DLL set + toolkit-root joins, Linux SO set + lib dirs), paths as strings joined by clone+push (Blood interpolation of str views yields empty strings — recorded gap; cudarc's base candidate list arrives as a parameter, declared). The oracle test ported exactly; Rust-side `cuda::nvrtc` 1/1. NOT PORTED (declared): candidates/toolkit_roots (env/fs), open/lib/present/version/cubin (libloading + NVRTC FFI) |
| `emerald/src/cpu_worker.emerald` | `src/cpu_worker.rs` (775) | 505 | 10 | Pure logic complete: mailbox word layout + Mailbox geometry, tail_keep / tail_select / cpu_picks (the tail-skip scheduling arithmetic, complete), skip_word (wrapping sequence comparison), the wait_req and wait_done_with_timeout decision steps over supplied words, read_missed_y_from_host over an in-memory mailbox, the wait-timeout env rule (value as parameter), pin_cores/n_cores counting over a supplied sibling table, the scalar read_wc copy. NOT PORTED (declared): the CpuWorker thread and spawn/join, HostExperts/ModelExperts, the spin/sleep wait loops and Rayon broadcast, process-wide atomics, Linux sysfs core pinning + sched_setaffinity, the SSE4.1 streaming-load path, the report's formatted string (ported as numeric parts). Rust-side parity: `cargo test --release cpu_worker` 11/11; the 3 thread/clock tests stay unported with the threading |
| `emerald/src/expert_cache.emerald` | `src/expert_cache.rs` (1,955) | 871 | 11 | Policy core: ExpertAddressing parse, slot_layout arithmetic + full_cache_bytes (checked), pool_slots / retry_frac / rate (gpu_arena-delegated forms), the Evicted slab's FreeOffsets first-fit coalescing allocator, routing-count state (record / record_prompt / decay / blend_prompt), cold ranking (expert_score, cold_experts, coldest_slot), the swap decision (ec_swap_plan: swap_inner's selection + 1.5x+2.0 threshold, placement removed), residency accounting (slot / resident / resident_count / total_experts / fully_resident / active_set_bytes / token_bytes / mapped_bytes / slot_bytes_total), mapped-mode address arithmetic (expert_mat_addrs / mat_addrs in value form), profile_update. NOT PORTED (declared): everything Backend/GPU (pool allocation, placement, table sync, fit_below, resize, eviction copies, settle/adapt's placement half, save_profile's file write, map_experts, prefetch geometry, quarantine) and ExpertSource/Model + path/env reads. Rust-side parity: the ported pure cases pass under `cargo test --release expert_cache` (23 passed / 1 ignored overall) |
| `emerald/src/expert_cache_indirect.emerald` | `src/expert_cache/indirect.rs` (1,770) | 267 | 5 | Pure slot/segment logic: indirect_segment_bytes (env value as parameter, [1,512] MiB clamp), SegmentPlan (gpu_arena-delegated form) + total_slot_bytes, Pool::indirect's initial slot-location assignment, alloc_logical_slot, vacant_physical_slots, the sync functions' metadata byte accounting. NOT PORTED (declared): all device allocations/copies, copy_slot, segment push/relocate/invalidate/retire, the transactional resize_indirect (admit/evict/shrink/grow against a live backend + ledger), quarantine/rollback/poison. The module's oracle tests are Backend/Model-bound and stay unported with that half; Rust-side they pass under `cargo test --release expert_cache` (indirect cases included in the 23) |
| `emerald/src/memory.emerald` | `src/memory.rs` (1,748) | 627 | 12 | Pure logic complete: the watchdog floor rule (env value as parameter, clamp [512, 16384]), bisect_off / wd_gating_enabled / read-storm kill switch as env predicates, the full watchdog predicate set with every threshold constant (below-floor, no-measure, pagefile, spill + ceiling, avail collapse, disk IO, read storm x3 signatures, anon thrash, shed/refault thrash in both gating forms), and the governor target math (quota_step, trim_cooldown as seconds, gov_file_room, sustainable_target_cap, anon_safe_target / anon_safe_shed_ok, gov_target), ram_cap over a supplied total. NOT PORTED (declared): OS counter reads (total/avail/cgroup/pagefile/process), the watchdog and governor threads and their process control, the atomic counter state, the env reads themselves. Ported tests cover 17 of the oracle's 20 memory tests (all pure ones, incl. the fork-mapping governor cases verbatim); Rust-side parity: `cargo test --release memory::` passes all 19 macOS-built memory tests (cgroup_limit_caps_total is cfg-Linux) |
| `emerald/src/memory_windows_controls.emerald` | `src/memory/windows_controls.rs` (698) | 253 | 12 | Platform-independent core complete: parse_system_pagefile_entries (every validation rule; the absolute-address alignment check arrives as the base_aligned parameter, declared) with the oracle's full 11-case parser test set, the consumed-counter shapes (MemoryStatus / ProcessMemory / ProcessIoCounters / PrivilegeOutcome), and SoftQuotaTrimmer's quota-min rule. NOT PORTED (declared): all Win32/NT FFI (GlobalMemoryStatusEx, K32 counters, IO counters, NtQuerySystemInformation, token privileges, working-set trim calls) and the oracle's FFI-bound privilege tests. Rust-side parity: `cargo test --release memory::` passes all 12 windows_controls tests on macOS (the parser set runs cross-platform; privileges_stub_reports_token_open_failed asserts the non-Windows stub, which is the declared NOT PORTED itself) |


## Honest boundaries

- The landed Emerald ports have been compiler-checked and unit-tested with the real Blood 0.0.26 toolchain (106 in-language tests, all passing, 2026-12-29), via a scratch copy with `.blood` file names; the `.emerald` files in this repo are byte-identical to the checked copies. Emerald/Blood is pre-alpha.
- There is still no working Emerald engine: 18 of 138 Rust modules are fully ported (`config.rs`, `sampling.rs`, `mellum/config.rs`, `quant/mod.rs`, `quant/tables.rs`, `quant/tq_lut.rs`, `ops.rs`, `ops/reductions.rs`, `model/cpu_kv.rs`, `model/swa.rs`, `model/delta_avx2.rs` (scalar equivalent), `model/rollback.rs`, `cpu_moe/q8o.rs`, `cpu_moe/kquant_fma.rs` (policy + scalar-equivalent references), `cpu_moe/kprefill.rs` (pure surface), `cpu_moe/mxfp4.rs` (pure core), `cpu_moe/partial_q8k.rs`, `cpu_moe/avx_vnni.rs` (scalar equivalent)), 11 are core-ported (`gguf.rs`, `tokenizer.rs`, `weights.rs`, `model.rs`, `model/flash_attention.rs`, `cpu_moe.rs` (scalar core), `cpu_worker.rs`, `expert_cache.rs`, `expert_cache/indirect.rs`, `memory.rs`, `memory/windows_controls.rs`), the `main.rs` command surface is declared with NOT PORTED bodies, and 108 modules are untouched. Nothing in `emerald/` loads or runs a model.
- No benchmark in this repo is an Emerald result. Upstream Rust numbers quoted in the README are labelled as upstream Rust results.
- EmeraldStrata may not be sold as an inference engine under the RustingStrata License 1.0 (see README and NOTICE).
