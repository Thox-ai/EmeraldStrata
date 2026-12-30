# NOTICE — EmeraldStrata

## Original work

EmeraldStrata is a modified version of **RustingStrata**.

- Original author: **Vasyl Trefilov**
- Upstream project: RustingStudio / RustingStrata — https://github.com/RustingStudio/RustingStrata
- Upstream version forked: v1.9.1, HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`
- Copyright (c) 2026 Vasyl Trefilov
- License: RustingStrata License 1.0 — see `LICENSE.md` in this repository, preserved verbatim. EmeraldStrata is distributed under that same license.

> Uses RustingStrata by Vasyl Trefilov.

## THOX modifications

Significant modifications made by THOX.ai (Tommy Xaypanya, CTO; Sadie Weaving, CAO), starting 2026-12-29:

1. Repository forked to the Thox-ai GitHub organisation as `Thox-ai/EmeraldStrata`; repository description, topics and front-door documentation rewritten for the EmeraldStrata identity (THOX Repository Creation Standard v1.0 pass).
2. Branch `rust-oracle-v1.9.1` created to preserve the unmodified upstream Rust engine as the parity oracle.
3. New `emerald/` tree: the start of a rewrite of the engine in the Emerald language (THOX fork-track of Blood 0.0.26, pre-alpha; Emerald syntax is Blood syntax exactly).
   - `emerald/package.emerald` — package manifest (real Blood 0.0.26 manifest format as of Phase 2).
   - `emerald/src/main.emerald` — CLI command surface ported from `src/main.rs` (bodies not ported; loud stubs).
   - `emerald/src/config.emerald` — port of `src/config.rs` (summarised in Phase 1; completed in Phase 2, including `src/mellum/config.rs`).
   - `emerald/src/sampling.emerald` — complete port of `src/sampling.rs`, including its test cases.
   - `emerald/src/gguf.emerald` — (Phase 2) pure parsing core of `src/gguf.rs`; (Phase 3) per-tensor truncation check and single-file expert ranges completed via the quant port; file-IO and conversion parts remain loud NOT PORTED stubs, listed in the file header.
   - `emerald/src/tokenizer.emerald` — (Phase 3) pure-logic port of `src/tokenizer.rs`; the BPE encode/decode engine is a loud NOT PORTED stub, listed in the file header.
   - `emerald/src/quant.emerald` — (Phase 3) complete port of `src/quant/mod.rs`, including every dequantizer and the oracle's test cases.
   - `emerald/src/quant_tables.emerald` — (Phase 3) complete port of `src/quant/tables.rs` and `src/quant/tq_lut.rs` (quantization data tables, converted value-for-value).
   - `emerald/src/weights.emerald` — (Phase 3) pure-core port of `src/weights.rs`; OS facilities (memory pinning, preload threads) are loud NOT PORTED stubs, listed in the file header.
   - `emerald/src/ops.emerald` — (Phase 4) complete port of `src/ops.rs`, including the full Sampler.
   - `emerald/src/ops_reductions.emerald` — (Phase 4) complete port of `src/ops/reductions.rs` (FP64-accumulation reductions).
   - `emerald/src/model.emerald` — (Phase 4) pure-core port of `src/model.rs`; the Model forward is a loud NOT PORTED stub, listed in the file header.
   - `emerald/src/model_cpu_kv.emerald` — (Phase 5) complete port of `src/model/cpu_kv.rs` (KV cache storage, F32/F16).
   - `emerald/src/model_swa.emerald` — (Phase 5) complete port of `src/model/swa.rs` (sliding-window ring index/storage logic).
   - `emerald/src/model_delta.emerald` — (Phase 5) scalar-equivalent port of `src/model/delta_avx2.rs` (the AVX2 kernel itself is not ported; the port is its scalar reference math, bit-exact against the oracle's own test reference).
   - `emerald/src/model_rollback.emerald` — (Phase 5) port of `src/model/rollback.rs` save/restore/rollback logic; the Model-stepping verify/replay paths are loud NOT PORTED stubs, listed in the file header. `model.emerald`'s State now carries the real snapshot/journal payloads.
   - `emerald/src/model_flash_attention.emerald` — (Phase 5) pure-math-core port of `src/model/flash_attention.rs` (blocked online softmax); the SIMD kernels, Rayon parallelism and the env gate are loud NOT PORTED stubs/absent, listed in the file header.
   - `emerald/src/cpu_moe.emerald` — (Phase 6) scalar-core port of `src/cpu_moe.rs`: Q8K quantize, the dedicated scalar dot set, the float dots, sequential matvec_q8k, X8 block geometry and ready-chunk claim arithmetic; the affine shared-integer path, the inline SIMD modules, runtime dispatch, the tile kernels and the threaded experts forward are loud NOT PORTED stubs/absent, listed in the file header.
   - `emerald/src/cpu_moe_q8o.emerald` — (Phase 6) complete scalar-core port of `src/cpu_moe/q8o.rs`; the SIMD dot kernels and the Q8K-cache entry points are loud NOT PORTED stubs/absent, listed in the file header.
   - `emerald/src/cpu_moe_kquant_fma.emerald` — (Phase 6) port of `src/cpu_moe/kquant_fma.rs`: dispatch policy complete, FMA kernels ported as their scalar equivalents (the oracle test references); the SIMD kernels are not ported.
   - `emerald/src/cpu_moe_avx_vnni.emerald` — (Phase 6) scalar-equivalent port of `src/cpu_moe/avx_vnni.rs` (dispatch surface + scalar dots); the VNNI kernels are not ported.
   - `emerald/src/cpu_moe_mxfp4.emerald` — (Phase 6) pure-core port of `src/cpu_moe/mxfp4.rs` (pack permutation + eligibility); the AVX-512 kernel is not ported.
   - `emerald/src/cpu_moe_partial_q8k.emerald` — (Phase 6) complete port of `src/cpu_moe/partial_q8k.rs`.
   - `emerald/src/cpu_moe_kprefill.emerald` — (Phase 6) pure-surface port of `src/cpu_moe/kprefill.rs`; the X8 tile kernels are not ported.
   - `emerald/src/cpu_worker.emerald` — (Phase 7) pure-logic port of `src/cpu_worker.rs`: mailbox geometry, the tail-skip ranking, the wait decision predicates and missed-result extraction; the worker thread, host-experts glue, core pinning and the SSE streaming path are not ported, listed in the file header.
   - `emerald/src/backend.emerald` — (Phase 8) pure-core port of `src/backend.rs`: dispatch and capability predicates, device ordering, margin rule, buffer-view arithmetic, mrope segmentation and the capability surface as data; all device operations are loud NOT PORTED stubs/absent, listed in the file header.
   - `emerald/src/gpu_arena.emerald` + `emerald/src/gpu_arena_budget.emerald` — (Phase 8) canonical port of `src/gpu_arena/`: storage strategy, offset/range allocators, segment plans, weight-chunk packing and the full budget/ledger/reservation accounting as pure functions; device allocation is not ported.
   - `emerald/src/cuda_nvrtc.emerald` — (Phase 8) port of `src/cuda/nvrtc.rs`'s candidate-name construction; the NVRTC FFI is not ported.
   - `emerald/src/vulkan_spv_smem.emerald` — (Phase 9) complete parser port of `src/vulkan/spv_smem.rs` over supplied shader bytes; (Phase 10) SPV_MAGIC corrected to the oracle's 0x07230203; the module cache is not ported.
   - `emerald/src/gpu_model_host_share.emerald` — (Phase 9) arithmetic port of `src/gpu_model/host_share.rs`; the host-registration FFI is not ported.
   - `emerald/src/gpu_model_pf_prof.emerald` — (Phase 9) core port of `src/gpu_model/pf_prof.rs`; the formatted report line is not ported.
   - `emerald/src/vulkan_preflight.emerald` — (Phase 9) core port of `src/vulkan/preflight.rs`; the pipeline-warming half is not ported.
   - `emerald/src/cuda_caps.emerald` — (Phase 9) capability-surface port of `src/cuda/mod.rs`; the driver FFI, cubin cache and device runtime are not ported.
   - `emerald/src/hip_caps.emerald` — (Phase 10) capability-surface port of `src/hip/mod.rs` + `src/hip/ffi.rs`; all HIP driver FFI, hiprtc compilation and device work are not ported.
   - `emerald/src/spv_data_*.emerald` (153 files), `emerald/src/vulkan_spv_index.emerald`, `emerald/src/vulkan_spv_data.emerald` — (Phase 10) the committed SPIR-V shader byte table from `src/vulkan/mod.rs` as generated data (generator: `emerald/tools/gen_spv_data.py`, SHA-256-verified against the oracle .spv files), with the oracle's six committed-shader spv_smem tests ported.
   - `emerald/src/vulkan_caps.emerald` — (Phase 9) capability-surface port of `src/vulkan/mod.rs`; the Vulkan device runtime is not ported.
   - `emerald/src/expert_cache.emerald` — (Phase 7) policy-core port of `src/expert_cache.rs`: addressing, slot geometry, pool sizing/retry, the evicted-slab allocator, routing counts, cold ranking, the swap decision and residency accounting; all GPU placement, resize and sync work is not ported, listed in the file header.
   - `emerald/src/expert_cache_indirect.emerald` — (Phase 7) pure slot/segment-logic port of `src/expert_cache/indirect.rs`: the segment plan, slot assignment/allocation and vacancy rules; the transactional resize and device copies are not ported, listed in the file header.
   - `emerald/src/memory.emerald` — (Phase 7) pure-logic port of `src/memory.rs`: the full RAM-watchdog predicate set and the governor target math; OS counter reads, the watchdog/governor threads and atomic counters are not ported, listed in the file header.
   - `emerald/src/memory_windows_controls.emerald` — (Phase 7) port of the platform-independent core of `src/memory/windows_controls.rs`: the validated pagefile-entries parser and the trimmer's quota-min rule; the Win32/NT FFI is not ported, listed in the file header.
   - `emerald/src/quant.emerald` — (Phase 6 correction) `q3k_scales` reads the oracle's three scale u32s; the Phase 3 port had read a fourth, out of bounds for a 110-byte block.
   - `emerald/src/ops.emerald` — (Phase 4) complete port of `src/ops.rs`: scalar ops, the RoPE family, packed grouped attention, top_k/argmax and the full Sampler, with the oracle's 13 test cases; the grammar-constraint field, clock seeding and the DRY breaker table builder are loud NOT PORTED stubs, listed in the file header.
   - `emerald/src/ops_reductions.emerald` — (Phase 4) complete port of `src/ops/reductions.rs`: precision-selectable FP64-accumulation RMSNorm/softmax reductions, with the oracle's 10 test cases.
   - `emerald/src/model.emerald` — (Phase 4) pure-core port of `src/model.rs`: LoRA types and the adapter parser, rope_cs_slice, select_experts, push_qsa_key, and State construction with the oracle's size math; the Model forward implementation, rollback and KV-buffer storage are loud NOT PORTED stubs, listed in the file header.
   - `emerald/src/deepseek_ops.emerald` — (Phase 11) complete port of `src/deepseek/ops.rs`: rms norms, the YaRN RoPE, hyper-connection Sinkhorn coefficients, collapse/post, the sqrt-softplus router and swiglu_clamp, with all 6 oracle test cases; the router's env-gated debug print is not ported, listed in the file header.
   - `emerald/src/deepseek_mod.emerald` — (Phase 11) config-surface port of `src/deepseek/mod.rs`: the full DsConfig derivation from GGUF metadata with the oracle's validation messages, the expected-tensor table and its validator; the submodule wiring is not ported, listed in the file header.
   - `emerald/src/deepseek_mat.emerald` — (Phase 11) pure-core port of `src/deepseek/mat.rs`: the host matrix view and its matvec forms, q8_roundtrip, chain_ok, the reserve arithmetic and the pure device-manager helper rules, with 14 of the oracle's host-side test cases; the Dev device manager and every GPU entry point are not ported, listed in the file header.
   - `emerald/src/deepseek_host_pins.emerald` — (Phase 12) complete port of `src/deepseek/host_pins.rs`: the page-range coalescing and the PinTable registration/release policy over a supplied stub backend, with all 6 oracle test cases; HostPins device-open glue is not ported, listed in the file header.
   - `emerald/src/deepseek_host_prefill.emerald` — (Phase 12) pure-surface port of `src/deepseek/host_prefill.rs`: the RoPE coefficient table, rotate/pad/transpose, the slab/workspace buffer policy and project's pure guard, with all 4 oracle test cases; the device project path is not ported, listed in the file header.
   - `emerald/src/deepseek_chat.emerald` — (Phase 12) pure-surface port of `src/deepseek/chat.rs`: the device-defaults string, image-mark placement, the follow-up turn template, ctx-limit arithmetic and the SSE-head decision, with the oracle's device-defaults test; the generate/chat/serve bodies are not ported, listed in the file header.
   - `emerald/src/inkling2_mod.emerald` — (Phase 12) config port of `src/inkling2/mod.rs`: both architecture strings, the full Inkling2Config derivation for the loop and runs GGUF layouts with the oracle's validations, and n_slot, with 4 tests of the port's own (the oracle module has no Rust tests).
   - `emerald/src/inkling2_dspark.emerald` - (Phase 13) pure/host-core port of `src/inkling2/dspark.rs`: the Q8_0 requantisation to Q4_0/Q5_0 with the oracle's test, the DSparkSpec metadata derivation and tensor checks, feature mixing and the host inject form; the GPU sections and the draft loop are not ported, listed in the file header.
   - `emerald/src/inkling2_chat.emerald` - (Phase 13) pure-surface port of `src/inkling2/chat.rs`: the prompt template renderer, effort parsing, call parsing, the prefix-reuse policy and the request sampler's seed resolution; the HTTP/SSE server runtime is not ported, listed in the file header.
   - `emerald/src/inkling2_forward_pool.emerald` - (Phase 13) host-logic port of `src/inkling2/forward/pool.rs`: the pool floor rule with the oracle's test, slot layout, fill order, steady counts and the adapt decision; device allocation and placement are not ported, listed in the file header.
   - `emerald/src/inkling2_forward_worker.emerald` - (Phase 13) host-logic port of `src/inkling2/forward/worker.rs`: mailbox arithmetic, the sequence predicates, the wait decision and the CPU-pick filter; the worker thread is not ported, listed in the file header.
   - `emerald/src/inkling2_forward_core.emerald` - (Phase 13) pure/host-core port of `src/inkling2/forward.rs`: the scalar exp/tanh/sigmoid, clip, mix, convolve, situ, route, the host run_experts form and the staged-split policy arithmetic, with 4 of the oracle's tests; the device forward body is not ported, listed in the file header.
   - `emerald/src/nemochonk_mod.emerald` — (Phase 14) complete config port of `src/nemochonk/mod.rs`: the architecture string, the full NemoConfig derivation from GGUF with the oracle's validations, recurrent-layer and context-limit predicates, with both oracle tests.
   - `emerald/src/nemochonk_chat.emerald` — (Phase 14) pure-surface port of `src/nemochonk/chat.rs`: the prompt template, effort mapping, tool-call parsing, the Parts state machine, Steer forcing and the checkpoint policy; the server runtime and tokenizer-bound tests are not ported, listed in the file header.
   - `emerald/src/nemochonk_dev.emerald` — (Phase 14) host-side surface port of `src/nemochonk/dev.rs`: chunk geometry, residency predicates and size gates; the device body is not ported, listed in the file header.
   - `emerald/src/nemochonk_forward_core.emerald` — (Phase 14) pure/host-core port of `src/nemochonk/forward.rs`: the chunk option, scalar helpers, the router, the recurrent scan and the stream host forms, with all 7 oracle tests; the device forward body is not ported, listed in the file header.
   - `emerald/src/nemochonk_mtp.emerald` — (Phase 14) pure-surface port of `src/nemochonk/forward/mtp.rs`: the policy defaults, attach gates, the draft probability gate and the rollback arithmetic; the model-bound bodies are not ported, listed in the file header.
   - `emerald/src/muse_glimmer_forward.emerald` - (Phase 15) config-complete plus pure-core port of `src/muse_glimmer/forward.rs`: MuseConfig derivation with the oracle validations, the expected-tensor table, the rope table, heads-per-task, the softcap row, the greedy prefix and the window trim arithmetic; the model and device forward are not ported, listed in the file header.
   - `emerald/src/muse_glimmer_dev.emerald` - (Phase 15) host-side surface port of `src/muse_glimmer/dev.rs`: window geometry, section and scratch sizes and the Kv placement arithmetic, with all 3 oracle tests; the device body is not ported, listed in the file header.
   - `emerald/src/muse_glimmer_dflash.emerald` - (Phase 15) spec plus kernels port of `src/muse_glimmer/dflash.rs`: the DFlashSpec derivation with both validations, the selector presence rule, the neox rope and the conv kernel, with both oracle tests; weight loading and the draft machinery are not ported, listed in the file header.
   - `emerald/src/muse_glimmer_mod.emerald` - (Phase 15) chat pure-surface port of `src/muse_glimmer/mod.rs`: the marker constants, the prompt template and tool-def rendering, effort, the reply parser and the stream state machine; decode, the server bodies and gpu_defaults are not ported, listed in the file header.
   - `emerald/src/raon_mod.emerald` - (Phase 15) complete config port of `src/raon/mod.rs`: the architecture string, the full RaonConfig derivation with the oracle validations (hybrid RDA/MLA layout, effort steering) and effort_alpha_for.
   - `emerald/src/raon_chat.emerald` - (Phase 16) pure-surface port of `src/raon/chat.rs`: the ChatML render in full (tools as caller-supplied dump texts), parse_calls over a hand-rolled JSON validator, and decode's pure decisions, with the oracle test; the decode loop and the generate/chat/serve bodies are not ported, listed in the file header.
   - `emerald/src/raon_dflash.emerald` - (Phase 16) spec plus kernels port of `src/raon/dflash.rs`: the DFlashSpec derivation, the selector presence rule and scoring core, the neox rope and the conv kernel; weight loading, commit_ctx and draft_block are not ported, listed in the file header.
   - `emerald/src/raon_forward.emerald` - (Phase 16) pure/host-core port of `src/raon/forward.rs`: the mHC coefficients, conv1d step, the RDA recurrence and gate math, the router, MLA geometry and attention over supplied rows, and the verify prefix rule, with all 5 oracle tests; RaonModel and the execution bodies are not ported, listed in the file header.
   - `emerald/src/gemma4_mod.emerald` - (Phase 16) config-complete plus pure-surfaces port of `src/gemma4/mod.rs`: the Gemma4Config derivation (per-layer array-or-broadcast, shared-KV), the chat template and the visual prefix-cache surface, with all 5 oracle tests; the generate/chat/serve bodies, prompt_seq and the forward group are not ported, listed in the file header.
   - `emerald/src/glm_forward.emerald` - (Phase 21) pure/host-core port of `src/glm/forward.rs`: the scalar helpers, the sigmoid router, max_ctx, hc_expand, the KDA conv/gate/recurrence and the DSA indexer/attention core and dense swiglu, with both oracle tests; GlmModel and the Mat-bound execution bodies are not ported, listed in the file header.
   - `emerald/src/glm_chat.emerald` - (Phase 21) pure-surface port of the chat template in `src/glm/mod.rs` (lines 269-343): chat_prompt / chat_prompt_tools and parse_calls over caller-supplied data with a hand-rolled JSON validator/renderer, with the oracle's parses_calls test; generate/chat/serve are not ported, listed in the file header.
   - `emerald/src/mellum_cpu.emerald` - (Phase 21) pure/host-surface port of `src/mellum/cpu.rs`: the policy selectors, the portable router dot and projection, route normalisation and the RoPE profiles, with the oracle's router tests in portable form; the AVX router kernels are not ported, listed in the file header. The router reference quoted in the oracle file is llama.cpp (MIT License, Copyright (c) 2023-2026 The ggml authors).
   - `emerald/src/mellum_gguf.emerald` - (Phase 21) fixture and header-test port of `src/mellum/gguf.rs`: the Mellum-Tiny GGUF byte builder and the production-headers fixture with the config-level tests; the Model-execution, tokenizer and template tests are not ported, listed in the file header.
   - `emerald/src/kolibri_mod.emerald` - (Phase 22) config-complete port of `src/kolibri/mod.rs`.
   - `emerald/src/kolibri_chat.emerald` - (Phase 22) pure-surface port of `src/kolibri/chat.rs`; the generate/chat/serve bodies and the Jinja engine are not ported, listed in the file header.
   - `emerald/src/kolibri_forward.emerald` - (Phase 22) pure/host-core port of `src/kolibri/forward.rs`; KolibriModel execution is not ported, listed in the file header.
   - `emerald/src/cascade_mod.emerald` - (Phase 22) config + pure-core port of `src/cascade/mod.rs`; Cascade::new and the step bodies are not ported, listed in the file header.
   - `emerald/src/cascade_chat.emerald` - (Phase 22) pure-surface port of `src/cascade/chat.rs`; the Jinja engine and the generate/chat/serve bodies are not ported, listed in the file header.
   - `emerald/src/chats.emerald` - (Phase 25) pure-surface port of `src/chats.rs` over a supplied store; sandbox::chat_ok/query are transcribed from `src/sandbox.rs`; the filesystem IO is not ported, listed in the file header.
   - `emerald/src/mcp.emerald` - (Phase 25) pure protocol-surface port of `src/mcp.rs`; the stdio process and HTTP transports are not ported, listed in the file header.
   - `emerald/src/grammar.emerald` - (Phase 25) complete pure-surface port of `src/grammar.rs` (GBNF parser and matcher, schema writer, response_format, parse_bias, the Constraint sampling logic). The embedded JSON GBNF texts are the oracle's own constants, whose JSON grammar derives from llama.cpp's json.gbnf as recorded in the oracle source.
   - `emerald/src/ops.emerald` - (Phase 13 fix) `seed` now multiplies with std.u64.wrapping_mul, matching the oracle's wrapping_mul; the trapping multiply trapped for seeds >= 2.
   - Phase 2 (2026-12-29) also rewrote all Phase 1 Emerald files into verified Blood 0.0.26 syntax (the Phase 1 drafts did not parse under the real compiler) and corrected the supported-architecture list in `config.emerald` to the oracle's exact `general.architecture` strings. All landed ports pass `blood check` and `blood test` (73 tests as of Phase 4) under Blood 0.0.26; see `docs/EMERALD_REWRITE_SPEC.md` for the toolchain record.
4. New documentation: `docs/EMERALD_REWRITE_SPEC.md` (module map, phases, parity gates), `docs/USER_GUIDE.md`, `docs/QUICKSTART.md`, `docs/DEVELOPMENT.md`, `docs/previews/README.md`, `.agents/HANDOFF.md`, and a framing note at the top of `docs/README.md` marking the retained upstream docs as oracle reference.
5. No upstream Rust source file has been modified in this pass. The Rust tree on `main` is byte-identical to the oracle branch.

## No endorsement

Nothing in this repository implies endorsement by Vasyl Trefilov or RustingStudio of THOX.ai, EmeraldStrata, or any THOX product. The RustingStrata name is used only for attribution and to describe the upstream origin, as the license requires and permits.

## Third-party components

Third-party libraries, tools, models and assets remain subject to their own license terms (RustingStrata License 1.0, Section 7). The Rust oracle's dependency set is recorded in `Cargo.toml` / `Cargo.lock`.
