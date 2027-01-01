# Decisions

Newest first. Each entry says what was decided, by whom, and why.

## 2027-01-01: release 0.1.7, speed, GLM and Muse Glimmer (Odette Lark)

Tommy Xaypanya said go on making Gemma 4 as fast as the original, and on the ten families left, starting with Muse Glimmer and GLM.

- **Release after two families, not after ten.** Each family is useful alone, and the speed helps everyone now.
- **One kernel for a batch, three forms of a decoded row.** A row is decoded once and kept as words, bytes, or bytes with separate signs, whichever its type needs. Every bit stays as it was.
- **AVX-512 stays out.** The original picks such code at run time. Blood 0.0.26 cannot compile it for ours, and a build for one processor would not run on most computers. That is most of what the 26B Gemma 4 still lacks.
- **The reference program is built for the processor it runs on.** Without AVX2 the original takes another path, and some last bits change. Its build settings are now in the repository, so nobody compares with the wrong one.
- **GLM-5.3-Flash ships without a run of the real model.** Its smallest file is 93 GB. Small made-up models agree bit for bit, and the real file's layout and vocabulary load. The limit is stated wherever GLM is listed.
- **`--no-think` is an error for GLM.** The model always reasons, and ignoring the option would hide that.

## 2026-12-31: release 0.1.6, Gemma 4 and DeepSeek V4.1 (Odette Lark)

Tommy Xaypanya said go on more model families.

- **These two first.** Gemma 4 has sizes for every computer, and DeepSeek V4.1 is the hardest of the twelve, so what it needed is there for the rest.
- **Families with their own forward pass share one small file, `runtime_own`.** It has their matrix products, attention rows and one type for "a loaded model of any family". The first engine file did not change shape.
- **`--fast-cpu` has no effect on them.** The original picks integer or plain products for each matrix, and gives no choice. A second path would have nothing to be compared with.
- **One difference from the original, on purpose.** For a reply without thinking, it ends every Gemma 4 prompt with an empty thought. The E2B and E4B models then think aloud in the reply. Their own template leaves the empty thought out, and so does this engine.
- **One oddity kept.** For a single token the original computes DeepSeek's activation in another order than for a batch, and the last bit differs. This engine does the same, because equal bits are the test.
- **Old attention rows are dropped** once a layer's sliding window has passed them. The original keeps them all.
- **The real DeepSeek was compared here, not on rented hardware.** A prompt uses a small part of the 233 GB, so only the parts that were read were downloaded.

## 2026-12-31: release 0.1.5, Qwen4 (Odette Lark)

Tommy Xaypanya asked for Qwen4 and other new models, in the engine and on the conversion page.

- **Qwen4 before the twelve families with their own forward pass.** It shares most of its layers with Qwen3.5, and its files are among the most downloaded on Hugging Face.
- **Several files stay separate.** Each is mapped, and a weight names its file. Merging them on the user's disk would need the space twice.
- **A loaded model keeps the file bytes, not the parsed header.** The compiler cannot follow a list of borrowed files through a function that takes the header and gives back the model. The loader now borrows the header instead.
- **Experts run side by side for a single token**, and narrow matrices go out in larger groups. Handing out small tasks had left both cores idle for part of the time.
- **The conversion page lists the newest families first**, and looks up models their makers published after the list was written.

## 2026-12-31: the product page is on thox.ai (Odette Lark)

Tommy Xaypanya asked for a page on GitHub, then for it to be part of our website, with the converter.

- **One page at https://www.thox.ai/emeraldstrata.** `site/` lived here for an hour and is gone. The `gh-pages` branch stays as a redirect, because its address was already sent out.
- **The converter runs in that page, not in a frame.** Hugging Face refuses to show its sign-in in a frame. The page signs in with a public client document, so there is no secret to keep.
- **The sample question has an answer that can be checked.** The 0.6B model's answer about the blue sky was wrong. It names the planets correctly in both modes.

## 2026-12-30: release 0.1.4, faster prompts, and a path for models (Odette Lark)

Tommy Xaypanya said go on prompt speed, and asked how the community can bring its own models.

- **A row is decoded once for a batch, not turned into eight-row tiles as in the original.** One decoder per type and one shared kernel cover all 20 types. Tiles would need a second kernel for the types that keep eight running sums.
- **Batches of 128 tokens, up from 32.** 128 was fastest for every model we timed. Bits do not depend on the batch size.
- **macOS builds use Apple silicon's byte dot product.** Blood cannot tell the processor when it compiles, only the system, so the switch is macOS.
- **No EmeraldStrata file format.** Standard GGUF already works, and a format of our own would split the community's files.
- **Conversion runs on the user's account.** The page in `hub/` has no server, so THOX.ai holds no sign-ins and pays for no conversions. It asks only to run jobs and to manage repositories it creates.
- **Nothing is published unless it ran.** The job loads the new file in EmeraldStrata and generates text first.

## 2026-12-30: release 0.1.3, memory-mapped files (Odette Lark)

Tommy Xaypanya said go on memory-mapped files.

- **The command owns the mapping, and the model borrows from it.** The compiler then refuses any code that closes the file too early. Alternative: the standard library's shared view, which is checked at run time and copies on every read. Rejected as slower and later to fail.
- **Mapping is the only way a file is opened.** The original does the same. A switch back to copying would be a second path to test, for no known need.
- **No read-ahead hint.** Asking the system to load the whole file early did not make a first run faster in our tests, and would work against a model larger than memory.

## 2026-12-30: release 0.1.2, the fast mode (Odette Lark)

Tommy Xaypanya said go on the faster CPU code.

- **`--fast-cpu` is a switch, off by default, as in the original.** It quantizes inputs to 8 bits, so logits change a little. The default stays the reference.
- **Its reference is the original's `--fast-cpu`, bit for bit.** The same check as for the default, not a tolerance.
- **One set of vector kernels for x86-64 and Apple silicon.** They use 16-bit multiply-adds. Byte dot products would need `@target_feature`, which Blood 0.0.26 keeps to its own library. Working around that rule was rejected.
- **Types without a kernel are refused with `--fast-cpu`.** The original multiplies them as integers, and decoding them instead would give other bits without a word.
- **Keys are stored in groups of eight positions.** Attention over a long chat then adds eight sums at once, each in its own order. It helps both modes.

## 2026-12-30: release 0.1.1 (Odette Lark)

Tommy Xaypanya asked for the next steps: the queue items that need no GPU, and a notarized Mac build.

- **A new version, not new files under 0.1.0.** People may hold the published checksums.
- **Unicode tables printed from the library the original uses.** It normalizes with an older set of Unicode data. A newer table would be more correct and would give different tokens.
- **One forward pass for batches and single tokens.** A batch of 32 adds one weight row to 32 sums at once, each in index order, so the bits do not depend on the batch size.
- **Spark's tokenizer is read in the one shape its files use.** Any other setting is refused. A general reader for that format would be mostly untested code.
- **The unused command types were deleted from `main.emerald`.** They described RustingStrata's options and ran nothing. The Rust branch has them, and each command gets its own when it is ported.

## 2026-12-30: release 0.1.0 (Tommy Xaypanya)

**Release it as a CPU-only preview.** Tommy Xaypanya gave the go-ahead. Version 0.1.0 promises the seven architectures that run on the CPU with output equal to the Rust engine's, and nothing else. It is marked as a pre-release.

Choices made in carrying it out (Odette Lark):

- **Archives for Linux x86-64 and Apple silicon.** Those are the two platforms that were tested.
- **The Mac build is not notarized.** The notes say so and give the `curl` route. (Notarized from 0.1.1.)
- **Version numbers start at 0.1.0** although the fork carries upstream's `v1.x` tags. Continuing from 1.9.1 would claim the original's features.

## 2026-12-30: first runnable engine (Odette Lark)

**Run the oracle's reference path first.** It is the slowest path, but its results are defined to the bit, so every later kernel can be checked against it. Alternative: port the fast integer kernels first. Rejected because an error there could not be told from rounding.

**Match glibc's `expf`, `log1pf`, `sinf` and `cosf`.** Rust calls the platform's C library. Blood's versions are as accurate but round differently, and one changed bit reached every logit. With `runtime_math.emerald` the comparison is exact, so any difference is a bug. Alternative: accept a tolerance of about 1e-4. Rejected because it would have hidden the `powi` error found the same day.

**Refuse what cannot be run.** An architecture, tokenizer or option that is not ported stops with a reason. Nothing falls back to an approximation.

**Use Blood's `regex` package.** The pre-tokenizer patterns need lookahead. It is pinned in `emerald/package.lock` and granted no capabilities.

**Read the whole file into memory.** Simple, and enough for models that fit. (Mapped since 0.1.3, above.)

**Correct an earlier premise.** The specification and several file headers say Blood 0.0.26 lacks file access, memory mapping, environment access, threads and C calls. It has all of them (`std.sys.Fs`, `std.os.mmap_ro_fd`, `std.sys.Env`, `std.tasks`, `extern`). Work described there as impossible is work not done yet.

**No release yet.** The engine runs, but covers a minority of the original. A release needs a decision on what version 0.1.0 promises. (Decided later that day, above.)

## 2026-12-30: Rust tree retired from `main` (Sadie Weaving)

Recorded in the [specification](EMERALD_REWRITE_SPEC.md), Phase 7. The Rust engine stays on `rust-oracle-v1.9.1`.

## 2026-12-29: keep the upstream license

RustingStrata License 1.0 requires modified versions to carry the same license, so there is no THOX license file. See [NOTICE.md](../NOTICE.md).
