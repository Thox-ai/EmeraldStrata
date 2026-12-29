# Agent Handoff — EmeraldStrata

Last verified: 2026-12-29, by Sadie Weaving (CAO) via the Phase 2 rewrite lane.

## Status

- Done: fork `Thox-ai/EmeraldStrata` (public fork of RustingStudio/RustingStrata, upstream v1.9.1, HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`). Oracle branch `rust-oracle-v1.9.1` pinned at that HEAD. THOX Repository Standard v1.0 front-door pass on `main`. `docs/EMERALD_REWRITE_SPEC.md` is the rewrite control surface (138 files / 137,749 LOC inventory, phases, parity gates).
- Phase 1 (2026-12-29): starter ports `package.emerald`, `src/main.emerald` (command surface), `src/config.emerald` (summarised), `src/sampling.emerald` (complete) — written syntax-spec-only; several constructs were invented and did not parse under the real compiler.
- Phase 2 (2026-12-29, this pass):
  - TOOLCHAIN GATE CLOSED. Blood 0.0.26 installed user-local on mac-tommy at `~/.local/blood-0.0.26/` from the official anomalyco/blood release tarball `blood-0.0.26-macos-arm64.tar.gz`; SHA-256 verified against the release SHA256SUMS.txt (`d057a989731a975d68da322a5cee546b72dff5a0553ae9a7df0bf3cdbe2bf028`) before extraction; tarball contents inspected first (no install script; binaries + std store + docs only). `blood --version`: `blood 0.0.26 (#26b18274, store vintage #33f2e756)`.
  - All Phase 1 ports rewritten into verified Blood 0.0.26 syntax. Gate over a scratch copy of `emerald/` with files renamed `.emerald` → `.blood` (the toolchain's expected names; repo files are byte-identical): `blood check` OK; `blood test` 24 picked, 24 passed, 0 failed; `blood lint` clean except `unwired_export` warnings (expected mid-port) and one kept `bool_param_flag` advice mirroring the oracle signature.
  - `config.emerald` COMPLETED: all Phase 1 elisions ported (`Hadamard::from_gguf` body, MiniCPM5 shape loop, mHC/phys_layer derivation, Mellum validation incl. `src/mellum/config.rs`). Real bug fixed: Phase 1 OWN_ARCHS carried module names, not the oracle's architecture strings (`spark` → `kazet`, `inkling2` → `inkling2_loop`, etc.); corrected values are test-covered.
  - `gguf.emerald` NEW: pure parsing core of `src/gguf.rs` (681 Emerald LOC vs 1,781 oracle LOC, 6 tests). File IO / mmap / split shards / PLE substitution / preload threads / expert ranges / safetensors conversion are loud NOT PORTED stubs with reasons in the file header.
  - `main.emerald` rewritten in real syntax (command surface; `parse_cli` and env-reading chunk helpers are NOT PORTED stubs with reasons). `package.emerald` rewritten in the real `Package { name, version, entry }` manifest format.
  - Oracle health: `cargo check` on the untouched Rust tree in the Mac clone passes (Finished dev profile; 5 pre-existing upstream warnings). Rust tree remains byte-identical to the oracle branch.
- Module count: 3 of 138 fully ported (`config.rs`, `sampling.rs`, `mellum/config.rs`), 1 core-ported (`gguf.rs`), `main.rs` surface only, 134 untouched.
- Next, in spec order: `src/tokenizer.rs` (419 LOC), `src/weights.rs` (1,422 LOC), `src/quant/mod.rs` (970 LOC), then `ops*` and `model*`. `grammar.rs` / `ngram.rs` stay in Phase 6 per the spec.
- In progress: nothing running.
- Founder [THOX Report] email + SharePoint archive for this repo are handled by Sadie outside this lane (still owed as of this pass).

## Key files

| File | Role |
|---|---|
| `emerald/package.emerald` | Emerald package manifest (real Blood 0.0.26 format; name `emeraldstrata`) |
| `emerald/src/gguf.emerald` | Parsing-core port of `src/gguf.rs`; IO parts are NOT PORTED stubs |
| `emerald/src/config.emerald` | Complete port of `src/config.rs` + `src/mellum/config.rs` |
| `emerald/src/sampling.emerald` | Complete port of `src/sampling.rs` |
| `emerald/src/main.emerald` | CLI command surface port of `src/main.rs`; bodies are NOT PORTED stubs |
| `docs/EMERALD_REWRITE_SPEC.md` | Rewrite control surface: module map, phases, gates, toolchain record |
| `src/` (Rust) | Parity oracle. Do not modify in rewrite passes |
| `LICENSE.md` | RustingStrata License 1.0, verbatim. Never replace with MIT |
| `NOTICE.md` | Attribution (Vasyl Trefilov) + THOX modifications list |

## Conventions

- License hard rules: credit Vasyl Trefilov everywhere the project is described; every distribution under RustingStrata License 1.0; never present EmeraldStrata as sellable as an inference engine; no endorsement implied.
- Emerald syntax is Blood 0.0.26 syntax exactly. The compiler and the installed `blood guide` are the authority — Phase 1 proved that summary-level syntax knowledge produces files that do not parse. Verify every construct against the toolchain.
- Verification: run the gate over a scratch copy with `.blood` names (`blood check`, `blood test`, `blood lint`) and record results here and in the spec before claiming a port works.
- Honesty rules: no Emerald run/benchmark claim without a recorded toolchain run; upstream numbers always labeled "upstream Rust results". A port is "verified" only for what the toolchain actually ran.
- Commits: logical, prefixed (`emerald:`, `docs:`, `repo:`). Oracle branch is frozen.

## Blockers and open questions

- No toolchain blocker: Blood 0.0.26 is installed on mac-tommy (user-local). Other machines need the same verified-archive install before running the gate.
- Known Blood 0.0.26 gaps hit in this pass (all stubbed loudly in the ports, none silently worked around): no confirmed CLI-parsing (clap) equivalent, no confirmed env-var getter, integer narrowing conversions wrap instead of trapping (ports range-check first), no integer bitwise-NOT in std (rewritten arithmetically in `page_range`).
- Collaborators `sadiethox` and `cross80127` are confirmed direct collaborators (Phase 1).
- No GitHub release: intentional. Nothing has shipped.

## Repository Standard compliance (2026-12-29 pass)

Partial compliance, reported as partial. Present: description, topics, README per Section 3 order, NOTICE, USER_GUIDE, QUICKSTART, previews folder (policy only, no images — nothing has shipped), DEVELOPMENT, HANDOFF. Exceptions: (1) license file is `LICENSE.md` (RustingStrata License 1.0) rather than a THOX-standard `LICENSE` — required by the upstream license, which mandates same-license distribution; (2) previews contain no screenshots because no product has shipped; (3) no formal release, because no version has shipped; (4) founder report email and SharePoint archive are handled by Sadie outside this lane.
