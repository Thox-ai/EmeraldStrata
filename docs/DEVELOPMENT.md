# EmeraldStrata — Development

## Architecture overview

EmeraldStrata has two trees with two roles:

- **Rust oracle (`src/`, upstream v1.9.1, unmodified).** A pure-Rust GGUF inference engine: GGUF loader and tokenizer, per-architecture model configs, CPU MoE execution for experts that miss VRAM, CUDA/Vulkan/HIP GPU backends, GPU weight streaming and expert arena, dedicated forwards for model families with their own runtimes (DeepSeek, Gemma 4, GLM, Hy4, Inkling 2, Kolibri, GigaChat 4, Muse Glimmer, NemoChonk, Raon, Spark, Cascade), vision projectors, and an OpenAI/Anthropic-compatible server with a chat page. Entry point: `src/main.rs` (clap CLI, 14 subcommands).
- **Emerald rewrite (`emerald/`).** The port of that engine to Emerald (THOX fork-track of Blood 0.0.26; Phase 1 syntax is Blood syntax exactly). Currently: manifest, CLI command surface, `config`, `sampling`. The governing document is `docs/EMERALD_REWRITE_SPEC.md`: full module inventory (138 Rust files, 137,749 LOC), group priorities, per-phase gates and the parity approach against the oracle.

The oracle branch `rust-oracle-v1.9.1` is permanent. The Rust tree also remains on `main` until every rewrite phase gate is green (Phase 7 decision in the spec; not scheduled).

## Dev environment setup

Rust oracle:

```bash
# Rust >= 1.95 (edition 2024). On Windows, Visual Studio C++ Build Tools for some dependencies.
cargo build --release
cargo test           # upstream test suite under tests/
```

GPU development additionally needs an NVIDIA driver with NVRTC (CUDA), a Vulkan 1.3 driver (Vulkan), or a ROCm runtime with hiprtc (HIP, experimental). See `docs/SUPPORTED_GPUS.md`, `docs/HIP.md`, `docs/INTEL_ARC.md` (oracle reference).

Emerald: no working Emerald compiler exists yet. Emerald Phase 1 work uses the Blood 0.0.26 toolchain where available (`blood check`, `blood lint`, `blood test`); file and command naming stays Blood until the Phase 2 compiler rename (`emerald`, `.emerald`, `package.emerald` are the rename targets — this repo already uses the target file names inside `emerald/` and states the mapping in the spec).

## Build and test commands

| Task | Command | Status |
|---|---|---|
| Build oracle | `cargo build --release` | Upstream-verified route |
| Oracle tests | `cargo test` | Upstream suite |
| Emerald check | `blood check` (over `emerald/`) | **Not yet run — toolchain unavailable in the Phase 1 build environment** |
| Emerald lint | `blood lint` | **Not yet run** |
| Emerald tests | `blood test` | **Not yet run** |

## Branching and commit conventions

- `main`: THOX front door + Emerald tree + oracle tree.
- `rust-oracle-v1.9.1`: frozen upstream HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`. Never commit to it.
- Commits: logical, one concern per commit, imperative subject naming the tree (`emerald:`, `docs:`, `repo:` prefixes used in the Phase 1 pass).
- Every ported module commit names its Rust oracle file and its coverage (complete / summarised with elisions listed in the file header).

## Conventions for Emerald ports

- Port real logic, constants and defaults from the actual Rust source. Invented APIs are a defect.
- Emerald/Blood syntax rules: `pub`/`priv` visibility, immutable bindings by default with explicit `mut`, `needs{...}`/`fails` clauses after the return type, `provide{Impl}` blocks, in-language `test "name" {}` blocks, `??` fallback and `?` propagation.
- Pure-logic oracle unit tests are ported as in-language tests with identical cases and expected values.
- TXF accent `#05A451` is the sole accent in THOX docs and tooling themes.

## Work log

- 2026-12-29 — Fork created (Thox-ai/EmeraldStrata, public fork of RustingStudio/RustingStrata). Oracle branch pinned. THOX Repository Standard v1.0 front-door pass (README, NOTICE, guides, previews policy, handoff). Rewrite spec written. Phase 1 Emerald ports landed (package, main command surface, config summarised-but-faithful, sampling complete). Toolchain gate not run (no `blood` binary available); all Emerald files marked syntax-spec-only.

## Known limitations

- No Emerald file has been compiled, linted or run. There is no working Emerald compiler yet; Blood itself is pre-alpha with known ownership-checker gaps and unaudited crypto/TLS (do not use in production).
- `emerald/src/config.emerald` elides: `Hadamard::from_gguf` body, the MiniCPM5 shape-validation loop, the mHC layer-kind derivation and `phys_layer` loop reconstruction, Mellum validation. Listed in its header and the spec.
- `emerald/src/main.emerald` ports the command surface only; all bodies are explicit NOT PORTED stubs.
- HIP backend parity is last in the phase order; upstream marks HIP experimental.

## Roadmap

Phases 2-7 as defined in `docs/EMERALD_REWRITE_SPEC.md`: GGUF/tokenizer/model core, CPU engine, GPU backends and runtime, model families, server/chat/CLI bodies, then the oracle retirement decision.
