# Agent Handoff — EmeraldStrata

Last verified: 2026-12-29, by Sadie Weaving (CAO) via the Phase 1 rewrite lane.

## Status

- Done: fork `Thox-ai/EmeraldStrata` (public fork of RustingStudio/RustingStrata, upstream v1.9.1, HEAD `ac53d84a03a0b4cc72eac992d3504fdc473b35a0`). Oracle branch `rust-oracle-v1.9.1` pinned at that HEAD and pushed. THOX Repository Standard v1.0 front-door pass on `main` (README rewritten, NOTICE, USER_GUIDE, QUICKSTART, DEVELOPMENT, previews policy, docs framing note). `docs/EMERALD_REWRITE_SPEC.md` written (138 files / 137,749 LOC inventory, phases, parity gates). Phase 1 Emerald ports in `emerald/`: `package.emerald`, `src/main.emerald` (command surface), `src/config.emerald` (summarised-but-faithful, elisions in header), `src/sampling.emerald` (complete, tests ported).
- In progress: nothing running. Phase 1 finish gate (blood check/lint/test) is owed.
- Next: install/obtain a Blood 0.0.26 toolchain, run `blood check` + `blood lint` + `blood test` over `emerald/`, record results here and in the spec; then Phase 2 ports (`gguf.rs`, `tokenizer.rs`, `weights.rs`, `quant/`, `ops*`, `model*`).

## Key files

| File | Role |
|---|---|
| `emerald/package.emerald` | Emerald package manifest (name `emeraldstrata`) |
| `emerald/src/sampling.emerald` | Complete port of `src/sampling.rs` |
| `emerald/src/config.emerald` | Port of `src/config.rs` with listed elisions |
| `emerald/src/main.emerald` | CLI command surface port of `src/main.rs`; bodies are NOT PORTED stubs |
| `docs/EMERALD_REWRITE_SPEC.md` | Rewrite control surface: module map, phases, gates |
| `src/` (Rust) | Parity oracle. Do not modify in rewrite passes |
| `LICENSE.md` | RustingStrata License 1.0, verbatim. Never replace with MIT |
| `NOTICE.md` | Attribution (Vasyl Trefilov) + THOX modifications list |

## Conventions

- License hard rules: credit Vasyl Trefilov everywhere the project is described; every distribution under RustingStrata License 1.0; never present EmeraldStrata as sellable as an inference engine; no endorsement implied.
- Emerald syntax: Blood 0.0.26 syntax exactly in Phase 1; `pub`/`priv`, immutable by default + explicit `mut`, `needs{}`/`fails` after return type, `provide{}` blocks, in-language `test "..." {}` blocks, `??` / `?`.
- Honesty rules: no Emerald compile/run/benchmark claim without a recorded toolchain run; upstream numbers always labeled "upstream Rust results".
- Commits: logical, prefixed (`emerald:`, `docs:`, `repo:`). Oracle branch is frozen.

## Blockers and open questions

- BLOCKER (toolchain): `blood` is not installed in the build environment; Phase 1 files are syntax-spec-only until the gate runs. Unblock: install Blood 0.0.26 per the Emerald skill's verified archive method (inspect installer first; human approval was previously required to process upstream Blood install — check current standing before running).
- Collaborator invites for `sadiethox` and `cross80127`: attempted in the Phase 1 pass; outcome recorded in the lane's final report (repo is public, so read access does not depend on them).
- No GitHub release: intentional. Nothing has shipped.

## Repository Standard compliance (2026-12-29 pass)

Partial compliance, reported as partial. Present: description, topics, README per Section 3 order, NOTICE, USER_GUIDE, QUICKSTART, previews folder (policy only, no images — nothing has shipped), DEVELOPMENT, HANDOFF. Exceptions: (1) license file is `LICENSE.md` (RustingStrata License 1.0) rather than a THOX-standard `LICENSE` — required by the upstream license, which mandates same-license distribution; (2) previews contain no screenshots because no product has shipped; (3) no formal release, because no version has shipped; (4) founder report email and SharePoint archive are handled by Sadie outside this lane.
