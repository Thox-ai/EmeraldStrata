# Agent Handoff — EmeraldStrata

Last verified: 2026-12-29, by Sadie Weaving (CAO) via the Phase 3 rewrite lane.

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
- Phase 3 (2026-12-29, this pass):
  - `tokenizer.emerald` NEW: pure logic of `src/tokenizer.rs` complete (523 Emerald LOC vs 419 oracle LOC, 8 tests). Pre-tokenizer pattern constants byte-for-byte (RAON's `\u{...}` escapes written as the literal UTF-8 chars), GPT-2 byte alphabet, merge filtering, BOS/EOS derivation (gpt2 + gemma4), support predicates incl. the Spark arch gate. NOT PORTED (loud stubs): BPE encode/decode and `from_gguf` construction — tokenizers-crate engine + regex pre-tokenizer + NFC have no Blood std equivalent.
  - `quant.emerald` + `quant_tables.emerald` NEW: `src/quant/` COMPLETE (1,236 + 1,152 Emerald LOC vs 970 + 14 + 4 oracle LOC, 8 tests). All 38 GgmlTypes with oracle error strings, type geometry incl. `row_bytes`, `dequant_row` for every type, TQ state/stream, PTQ1_0 repack, exact BF16→MXFP8. Tables converted value-for-value by script (~10,048 values). All 7 oracle tests ported; Rust-side parity: `cargo test --release quant::` passes 7/7 and `tokenizer::` 4/4 on the same vectors.
  - `gguf.emerald` COMPLETED STUBS: `gguf_bytes` now bounds-checks via quant `row_bytes`, `gguf_validate_truncation` ports the oracle's open-time check with its exact message, `gguf_expert_ranges`/`gguf_expert_tensors` ported in single-file form (file offsets, not mapped addresses — declared). 814 LOC, 7 tests. Remaining stubs: file open/mmap/split shards, PLE substitution, preload threads, safetensors conversion.
  - `weights.emerald` NEW: pure core of `src/weights.rs` (813 Emerald LOC vs 1,422 oracle LOC, 5 tests). Owned Tensor + views, sequential matvec/matmul, full `weights_new` construction incl. synthesised splits and DFlash/EAGLE3 aux remaps, lookup/validate/repack, mountinfo parsing + preload heuristic (oracle tests ported). NOT PORTED (declared): OS facilities (madvise/mlock/preload/DirectRows/RAM probes), LoRA bake, tiled matmul.
  - Gate over the whole `emerald/` tree (scratch `.blood` rename copy, repo files byte-identical): `blood check` OK; `blood test` 46 picked, 46 passed, 0 failed (24 prior + 8 tokenizer + 8 quant + 1 gguf + 5 weights); `blood lint` only `unwired_export` warnings (expected mid-port) + the one kept `bool_param_flag`.
  - Blood 0.0.26 gaps hit this pass (all declared in the ports): stored closures cannot capture (the oracle's `unpack_*` emit-closure pattern is impossible; decoders write the output row directly), no `std.bf16` (decoded via `f32.from_bits(bits << 16)`), no `f32.is_sign_negative` (bit test), `is` is a keyword, slices have no `.slice()` method (range syntax instead), variable shifts must match the base type width.
- Phase 4 (2026-12-29, this pass):
  - `ops.emerald` NEW: `src/ops.rs` COMPLETE (1,339 Emerald LOC vs 1,036 oracle LOC, 13 tests). Scalar ops, full RoPE family, packed grouped attention (const generics become a runtime head count over a flat packed layout; per-dot accumulation order mirrored exactly), top_k/argmax (f32 total_cmp reproduced by a total-order bit key; full sort in place of select_nth), and the whole Sampler (penalties incl. DRY, cands/draw, pick/accept/_mut/_topk, draft_dist, accept_dist). NOT PORTED (declared): Sampler.limit (grammar Constraint, Phase 6), clock seed, dry_breakers builder. One real bug caught by the ported tests during this pass: the first rank comparator sorted ascending instead of descending (self-consistent in top_k's own test, caught by the min_p/topk oracle cases); fixed and re-gated.
  - `ops_reductions.emerald` NEW: `src/ops/reductions.rs` COMPLETE (374 Emerald LOC vs 405 oracle LOC, 10 tests). ReductionPrecision/Policy, FP64-accum RMSNorm/softmax per the llama.cpp ggml contract the oracle documents, dispatchers bit-identical on the Fp32 path.
  - `model.emerald` NEW: pure core of `src/model.rs` (597 Emerald LOC vs 3,122 oracle LOC, 4 tests). LoraEntry/Lora + load_lora parsing core over an in-memory Gguf, rope_cs_slice, select_experts, push_qsa_key + PLE/QSA constants, State construction (exact size math), Mtp default, reset, K/V byte counters, ram_estimate arithmetic. NOT PORTED (declared): the Model struct and entire forward (load/prefill/layer bodies), load_lora path form, State save/restore/rollback (model/rollback.rs), KvBuf storage (model/cpu_kv.rs). Stopping point is deliberate: the forward is bound to cpu_moe kernels, mellum cpu and Weights lifetimes; a correct core beats a sloppy full claim.
  - Gate over the whole `emerald/` tree (scratch `.blood` rename copy, repo files byte-identical): `blood check` OK; `blood test` 73 picked, 73 passed, 0 failed (46 prior + 13 ops + 10 reductions + 4 model); `blood lint` only `unwired_export` warnings (expected mid-port) + the one kept `bool_param_flag` + one `while_push_grow` advice on push_qsa_key (reserve-then-grow mirrors the oracle's resize semantics).
  - Parity: Rust oracle on the Mac clone — `cargo test --release ops::` 29 passed / 0 failed, of which ops::tests 13/13 and ops::reductions::tests 10/10 are exactly the ported cases on the same vectors (the other 6 are deepseek::ops); `cargo test --release model::tests::` passes all 18 oracle model tests, of which the 3 pure ones (qsa pooling, MiniCPM5 selection, load_lora adapter) are ported and pass in Blood.
- Module count: 8 of 138 fully ported (`config.rs`, `sampling.rs`, `mellum/config.rs`, `quant/mod.rs`, `quant/tables.rs`, `quant/tq_lut.rs`, `ops.rs`, `ops/reductions.rs`), 4 core-ported (`gguf.rs`, `tokenizer.rs`, `weights.rs`, `model.rs`), `main.rs` surface only, 125 untouched.
- Next, in spec order: the `model/` group — `src/model/cpu_kv.rs` (215 LOC), `src/model/delta_avx2.rs` (103 LOC), `src/model/flash_attention.rs` (1,057 LOC), then `src/model/rollback.rs` (1,010 LOC) and `src/model/swa.rs` (196 LOC). cpu_kv completes the KvBuf surface stubbed in model.emerald; rollback completes State save/restore. `grammar.rs` / `ngram.rs` stay in Phase 6 per the spec.
- In progress: nothing running.
- Founder [THOX Report] email + SharePoint archive for this repo are handled by Sadie outside this lane (still owed as of this pass).

## Key files

| File | Role |
|---|---|
| `emerald/package.emerald` | Emerald package manifest (real Blood 0.0.26 format; name `emeraldstrata`) |
| `emerald/src/gguf.emerald` | Port of `src/gguf.rs`: parsing core + truncation check + expert ranges; file IO/mmap parts are NOT PORTED stubs |
| `emerald/src/tokenizer.emerald` | Pure-logic port of `src/tokenizer.rs`; BPE engine is a NOT PORTED stub |
| `emerald/src/quant.emerald` | Complete port of `src/quant/mod.rs` (all dequantizers) |
| `emerald/src/quant_tables.emerald` | Complete port of `src/quant/tables.rs` + `src/quant/tq_lut.rs` (data tables) |
| `emerald/src/weights.emerald` | Pure-core port of `src/weights.rs`; OS facilities are NOT PORTED stubs |
| `emerald/src/ops.emerald` | Complete port of `src/ops.rs` incl. the full Sampler; grammar limit, clock seed and DRY breaker builder are NOT PORTED stubs |
| `emerald/src/ops_reductions.emerald` | Complete port of `src/ops/reductions.rs` (FP64-accumulation reductions) |
| `emerald/src/model.emerald` | Pure-core port of `src/model.rs` (LoRA parser, select_experts, QSA, State construction); the Model forward, rollback and KvBuf storage are NOT PORTED stubs |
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
