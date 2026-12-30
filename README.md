# EmeraldStrata

![License: RustingStrata License 1.0](https://img.shields.io/badge/License-RustingStrata%201.0-05A451.svg)
![THOX](https://img.shields.io/badge/THOX-05A451.svg)
![Status: rewrite in progress](https://img.shields.io/badge/Status-rewrite%20in%20progress-05A451.svg)
![Upstream: RustingStrata v1.9.1](https://img.shields.io/badge/Upstream-RustingStrata%20v1.9.1-05A451.svg)
[![Last commit](https://img.shields.io/github/last-commit/Thox-ai/EmeraldStrata?color=05A451)](https://github.com/Thox-ai/EmeraldStrata/commits/main)

EmeraldStrata is THOX.ai's Emerald-language rewrite of [RustingStrata](https://github.com/RustingStudio/RustingStrata) by Vasyl Trefilov: a pure GGUF LLM inference engine built for MoE models bigger than VRAM, with CUDA, Vulkan and HIP backends and an OpenAI/Anthropic-compatible server. The Rust original is retained in this repository as the parity oracle while the engine is ported, module by module, to Emerald (THOX's fork-track of the Blood language).

> Uses RustingStrata by Vasyl Trefilov.

## Status — read this first

**Rewrite in progress. There is no working Emerald engine yet.**

- The upstream Rust engine (v1.9.1) is fully present and unchanged: on branch `rust-oracle-v1.9.1` (pinned at upstream HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`) and, in this pass, also on `main` alongside the new Emerald tree. `cargo check` on the Rust tree passes (2026-12-29).
- The Emerald rewrite lives in [`emerald/`](emerald/). Landed ports: the package manifest, the CLI command surface (`main`), `config` (complete, including Mellum validation), `sampling` (complete), the `gguf` parsing core (plus its truncation check and expert ranges), the `tokenizer` pure logic, `quant` (complete, including the data tables) and the `weights` pure core, `ops` and `ops/reductions` (complete, including the full Sampler) and the `model` pure core, and (Phase 5, 2026-12-29) the whole `model/` group: `cpu_kv` and `swa` complete, `delta_avx2` as its scalar equivalent, `rollback` save/restore/rollback logic wired into `model`'s State, and the `flash_attention` pure math core, and (Phase 6, 2026-12-29) the whole `cpu_moe` CPU-engine group: `q8o` complete, `kquant_fma` policy + scalar-equivalent FMA references, the `kprefill` pure surface, the `mxfp4` pure core, `partial_q8k` complete, `avx_vnni` as its scalar equivalent, and the `cpu_moe` scalar core (the SIMD kernels, runtime dispatch and threaded experts forward are declared NOT PORTED in the file headers), and (Phase 7, 2026-12-29) the rest of the Phase 3 CPU-engine group: `cpu_worker` pure logic (mailbox geometry, tail-skip ranking, wait decision predicates; the worker thread is declared NOT PORTED), the `expert_cache` policy core plus `expert_cache/indirect` slot/segment logic (Backend placement and resize are declared NOT PORTED), `memory` pure logic (the full RAM-watchdog predicate set and governor target math; OS reads and threads are declared NOT PORTED) and the `memory/windows_controls` pagefile parser, and (Phase 8, 2026-12-29) the first Phase 4 GPU group: the `backend` pure core (dispatch, capability predicates, margin rule, buffer-view arithmetic; every device operation declared NOT PORTED), the whole `gpu_arena` group in canonical form (storage strategy, offset/range allocators, segment plans, weight-chunk packing, and the budget/ledger/reservation accounting as pure functions), and `cuda/nvrtc`'s library-name construction (the NVRTC FFI declared NOT PORTED). and (Phase 9, 2026-12-29) the first GPU pure surfaces of Phase 4's remainder: the `vulkan/spv_smem` SPIR-V shared-memory parser (complete over supplied shader bytes; the committed shader byte table is not ported), the `gpu_model/host_share` arithmetic and `gpu_model/pf_prof` profiler core, the `vulkan/preflight` pair accounting, and the `cuda` and `vulkan` entry modules' capability surfaces as data plus pure functions (KV modes, architecture predicates, kernel-name tables, subgroup/attention/memory predicates; every driver FFI, kernel/shader body and device runtime is declared NOT PORTED in the file headers). No GPU is present on the build host and no device execution is claimed. As of Phase 8 every landed port is **compiler-checked and unit-tested** with the real Blood 0.0.26 toolchain: `blood check` OK, `blood test` 224/224 passing, `blood lint` warnings only (expected not-yet-wired exports plus declared advice mirroring oracle signatures). Verification runs over a scratch copy with `.blood` file names (the toolchain's expected names); the `.emerald` files here are byte-identical to the checked copies.
- That is verification of the ported modules, not a working engine: 27 of 138 Rust modules are fully ported, 16 are core-ported, the CLI bodies are NOT PORTED stubs, and nothing in `emerald/` loads or runs a model.
- Emerald is THOX's fork-track of Blood 0.0.26, which is pre-alpha. Emerald syntax is Blood 0.0.26 syntax exactly.
- The full module map, rewrite phases and parity gates are in [docs/EMERALD_REWRITE_SPEC.md](docs/EMERALD_REWRITE_SPEC.md).

## Preview

No screenshots or rendered previews exist for EmeraldStrata yet. See [docs/previews/README.md](docs/previews/README.md). No fake or mockup previews are shipped. The upstream Rust engine's own documentation (including its benchmark records) is retained under `docs/` as oracle reference, framed by the note at the top of [docs/README.md](docs/README.md).

## Upstream Rust results (not Emerald results)

The numbers below were measured by the upstream project with the **Rust** engine. They are quoted so the oracle's capability is on record; they are **not** EmeraldStrata Emerald results, and no Emerald benchmark exists.

Qwen3.6-35B-A3B on an RTX 3060 12 GB (Ryzen 5 7600X, 32 GB RAM), CUDA, greedy, against llama.cpp tuned for the same file. Neither file fits in VRAM. Source: upstream README, v1.9.1.

| | RustingStrata (Rust) | llama.cpp |
|---|---|---|
| UD-Q5_K_M (25.2 GiB), decode after a 4K prompt | 80.5 tok/s | 64.4 |
| UD-Q5_K_M, prefill of a 4K prompt | 1530 tok/s | 1118-1122 |
| UD-Q2_K_XL (11.7 GiB), decode after a 4K prompt | 113.4 tok/s | 66.5 |
| UD-Q2_K_XL, prefill of a 4K prompt | 2216 tok/s | ~2236 |

## Quick start

Two different things can be run today: the **Rust oracle** (works, upstream engine) and the **Emerald sources** (readable, not yet runnable).

```bash
# The fork, including both trees
git clone https://github.com/Thox-ai/EmeraldStrata.git
cd EmeraldStrata

# --- Rust oracle (upstream engine, unchanged) ---
git checkout rust-oracle-v1.9.1   # or stay on main; the Rust tree is identical in this pass
cargo build --release             # Rust 2024 edition, rust >= 1.95
./target/release/rustingstrata --model /path/to/model.gguf chat
# Full upstream usage: docs/USAGE.md (oracle reference)

# --- Emerald rewrite (ports verified, engine not runnable yet) ---
ls emerald/ emerald/src/          # package.emerald, main, config, sampling, gguf, tokenizer, quant, quant_tables, weights, ops, ops_reductions, model + the model/ group ports
# The module gate (Blood 0.0.26; run over a scratch copy with .blood names):
#   blood check + blood lint + blood test   # last run 2026-12-29: check OK, 224/224 tests
```

Emerald-focused guides: [docs/QUICKSTART.md](docs/QUICKSTART.md) and [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## Repository layout

| Path | Contents |
|---|---|
| `emerald/` | The Emerald rewrite: `package.emerald` + `src/` ports |
| `src/`, `Cargo.toml`, `tests/`, `examples/`, `tools/` | Upstream Rust engine, unchanged (the parity oracle) |
| `docs/EMERALD_REWRITE_SPEC.md` | Module map (138 files, 137,749 LOC), phases, parity gates |
| `docs/` (other files) | Upstream oracle documentation, retained as reference (see framing note in `docs/README.md`) plus the THOX guides below |
| `docs/USER_GUIDE.md` | EmeraldStrata user guide |
| `docs/QUICKSTART.md` | Five-minute path |
| `docs/DEVELOPMENT.md` | Development handoff |
| `docs/previews/` | Previews policy (none yet) |
| `.agents/HANDOFF.md` | Agent handoff |
| `LICENSE.md` | RustingStrata License 1.0, verbatim from upstream |
| `NOTICE.md` | Attribution and THOX modifications |

## Documentation map

- User guide: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- Quick start: [docs/QUICKSTART.md](docs/QUICKSTART.md)
- Development: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)
- Rewrite spec: [docs/EMERALD_REWRITE_SPEC.md](docs/EMERALD_REWRITE_SPEC.md)
- Upstream oracle docs index: [docs/README.md](docs/README.md)

## Releases

No EmeraldStrata release has been cut and nothing has shipped. No speculative release will be created. The upstream project's own releases live in the [upstream repository](https://github.com/RustingStudio/RustingStrata/releases). Formal GitHub releases for EmeraldStrata will be created per version only when a version actually ships.

## Agent handoff

See [.agents/HANDOFF.md](.agents/HANDOFF.md).

## Governance note

Public publishing (social posts, website, store listings, public repo visibility flips, registries, campaigns) requires Craig Ross's explicit approval via craig@thox.ai, CC tommy@thox.ai. A public release order means a release announcement, never public code; repository visibility changes only on an explicit order naming this exact repository.

## License

EmeraldStrata is distributed under the **RustingStrata License 1.0** — see [LICENSE.md](LICENSE.md), preserved verbatim from upstream. Copyright (c) 2026 Vasyl Trefilov.

What that license means in plain terms:

- Use, copy, study, modify and distribute are allowed, including commercial use, and you may build and sell applications, tools, services and other works that use EmeraldStrata, and sell what you generate with it.
- **Resale restriction:** you may **not** sell, license for a fee, rent, or charge for access to EmeraldStrata itself, in original or modified form, when the product or service offered is substantially EmeraldStrata / RustingStrata or is marketed as a substitute for it. Running a paid chat or API service that answers requests with EmeraldStrata is allowed; selling EmeraldStrata itself as an inference engine is not.
- Every distributed copy must include the license, clearly identify **Vasyl Trefilov** as the original author of RustingStrata, clearly describe any significant modifications, and be distributed under this same license.
- The license grants no right to use the author's name, the RustingStrata name, or RustingStrata branding to imply endorsement.

THOX's modifications are described in [NOTICE.md](NOTICE.md). There is no MIT license on this repository; earlier THOX Emerald (Blood fork-track) material is a separate project with its own license.
