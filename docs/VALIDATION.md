# Validation report

What was checked, how, and what was not. Everything here was run from 30 December 2026 to 1 January 2027.

| Check | Result |
|---|---|
| Tests in the language, Linux x86-64 | 741 of 741 pass |
| Tests in the language, macOS 27.4 on Apple silicon | 741 of 741 pass |
| Token ids against the Rust engine | 176 of 176 texts equal, on eleven models |
| Token ids for every Unicode character against the Rust engine | Equal, on eight vocabularies |
| Logits against the Rust engine, default mode | 21,184,832 compared, all bits equal |
| Logits against the Rust engine, both with `--fast-cpu` | 13,321,728 compared, all bits equal |
| Generated text against the Rust engine | Equal on 2 prompts of 40 tokens each, on two models |
| Apple silicon against Linux | The `score` output has the same SHA-256 on both, for Qwen3-0.6B Q8_0 (303,872 logits) and Gemma 4 E2B Q4_K_M (524,288) |

## Logits and tokens

`tools/parity.py` gives both engines the same file and token ids, and compares every bit of every logit, once with a 32-bit KV cache and once with a 16-bit one. Rust ran its default CPU path. The whole table was then repeated with `--fast-cpu` given to both engines, and no bit differed there either. Each real model saw a prompt of about 80 tokens and six scored positions; each synthetic one saw 75 and 12. DeepSeek V4.1 Flash saw 6 and 2. For 0.1.0 the prompts were 12 to 18 tokens.

| Model | Formats in the file | Tokens | Logits compared | Bits that differ |
|---|---|---|---|---|
| Qwen3-0.6B Q8_0 | F32, Q8_0 | 16 of 16 | 1,823,232 | 0 |
| Qwen3-0.6B Q4_K_M | F32, Q4_K, Q6_K | 16 of 16 | 1,823,232 | 0 |
| Qwen3-0.6B IQ4_XS | F32, IQ4_XS, Q6_K | 16 of 16 | 1,823,232 | 0 |
| Qwen3-0.6B UD-IQ1_S | F32, IQ1_M, IQ1_S, IQ2_S, IQ2_XXS, IQ3_S, IQ3_XXS, Q2_K, Q5_K | 16 of 16 | 1,823,232 | 0 |
| Qwen3.5-0.8B Q4_K_M (18 of 24 layers DeltaNet) | F32, Q4_K, Q5_K, Q6_K, Q8_0 | 16 of 16 | 2,979,840 | 0 |
| Qwen4-35B-A3B UD-IQ1_S, 21.9 GB in two files (30 of 40 layers DeltaNet, 256 experts) | F32, F16, BF16, IQ1_S, IQ1_M, IQ2_XXS, IQ2_XS, IQ4_NL, Q4_K, Q5_K, Q8_0 | 16 of 16 | 2,979,840 | 0 |
| Gemma 4 E2B Q4_K_M (per-layer embeddings, shared keys and values) | F32, BF16, Q4_K, Q5_K, Q6_K | 16 of 16 | 1,572,864 | 0 |
| Gemma 4 26B-A4B UD-IQ2_XXS (mixture of experts) | F32, IQ2_S, IQ2_XXS, IQ4_NL, Q4_K, Q5_K, Q6_K, Q8_0 | 16 of 16 | 1,572,864 | 0 |
| Gemma 4 unified 0.8B tiny Q8_0 | F32, Q8_0 | 16 of 16 | 1,572,864 | 0 |
| Gemma 4 unified 0.8B tiny Q2_K | F32, Q2_K, Q3_K, Q6_K | 16 of 16 | 1,572,864 | 0 |
| Muse Glimmer 1.5 30B UD-IQ2_XXS | F32, IQ2_S, IQ2_XXS, IQ3_S, IQ3_XXS, Q3_K, Q4_K | 16 of 16 | 1,212,288 | 0 |
| DeepSeek V4.1 Flash UD-IQ1_S, 233 GB in five files | F32, BF16, IQ1_S, IQ2_XXS, IQ4_NL, Q5_K, Q6_K, Q8_0 | 2 of 2 | 258,560 | 0 |
| Synthetic `qwen3`, tied head | F32, BF16 | | 2,304 | 0 |
| Synthetic `qwen3moe` | F32, Q4_0 | | 2,304 | 0 |
| Synthetic `minicpm5_moe` | F32, Q8_0 | | 2,304 | 0 |
| Synthetic `flint`, sliding windows and sinks | F32, Q5_0 | | 2,304 | 0 |
| Synthetic `qwen35`, M-RoPE | F32, F16 | | 2,304 | 0 |
| Synthetic `qwen35moe`, shared expert | F32, Q8_0 | | 2,304 | 0 |
| Synthetic `qwen3next` | F32, Q4_1 | | 2,304 | 0 |
| Synthetic `qwen4exp`, sparse attention | F32, Q8_0 | | 2,304 | 0 |
| Synthetic `qwen4exp`, two streams, no sparse attention | F32, Q4_0 | | 2,304 | 0 |
| Synthetic `qwen4exp`, in several files | F32, Q8_0 | | 2,304 | 0 |
| 20 synthetic `qwen3`, one per packed type | Q8_0, Q2_K to Q6_K, Q4_0, Q4_1, Q5_0, Q5_1, Q2_0, IQ1 to IQ4 | | 46,080 | 0 |
| 4 synthetic `gemma4`: per-layer embeddings, shared keys and values, values used as they are, experts | F32, Q8_0, Q4_0, BF16 | | 28,800 | 0 |
| 4 synthetic `deepseek41` | F32, Q8_0, Q4_1, BF16, Q5_1 | | 28,800 | 0 |
| 3 synthetic `glm5-next`: two kinds of attention, experts | F32, Q8_0, Q4_0, BF16 | | 21,600 | 0 |
| 3 synthetic `muse-glimmer`: windows, gated attention | F32, Q8_0, Q5_1, BF16 | | 21,600 | 0 |

Gemma 4, DeepSeek V4.1, GLM and Muse Glimmer keep a 32-bit KV cache and choose their arithmetic by matrix, so they have one mode and one count. The Rust `score` command does not take them, so `tools/reference` asks the Rust engine for the same numbers through its library, on its CPU path.

The real DeepSeek V4.1 Flash is larger than this machine's disk. Both engines read it through a view that fetched each part from Hugging Face when it was first used. Its prompt was "The capital of Japan is", and both rank " Tokyo" first. That is one short text, compared for 0.1.6. It was not repeated for 0.1.7.

The synthetic Gemma 4 and DeepSeek models were also compared with prompts of 1 to 700 tokens and in Q5_0 and F16, and the tiny Gemma 4 after 1,200 tokens. No bit differed. These runs are not in the totals. For 0.1.7, all 14 synthetic models of the four families were also compared after prompts of 1, 40 and 300 tokens. No bit differed.

**The real GLM-5.3-Flash was not run.** Its smallest file is 93 GB, more than this machine holds. What was checked is its layout (45 layers, 288 experts), which the engine reads and accepts, its vocabulary, and the small made-up models.

The synthetic models are small and random. They show that the arithmetic agrees, including expert routing, and say nothing about the quality of a real model of that kind.

The 16 texts cover accents, eight scripts, emoji, code, runs of spaces and line breaks, digits, contractions and chat markers.

Two longer runs with six scored positions each, for 0.1.1: Qwen3-0.6B Q4_K_M after 1,500 tokens (911,616 logits) and Qwen3.5-0.8B Q4_K_M after 400 (1,489,920). No bit differed. They are not in the totals above.

For 0.1.2, and again for 0.1.4, the same was done with `--fast-cpu`: Qwen3-0.6B Q4_K_M after 1,500 tokens and Qwen3.5-0.8B Q4_K_M after 700. No bit differed.

Seven of the small architecture models have rows too short for the integer kernels, so with `--fast-cpu` they test the plain products. The 20 packed models exist to test the kernels.

### Tokenizers

`tools/parity.py --tokens-only` compares token ids alone. It uses the 16 texts, three more with markers, and one long text holding every Unicode character up to U+DFFFF, assigned or not, each between a letter and two combining marks.

| Vocabulary | Kind | Token ids compared | Texts that differ |
|---|---|---|---|
| Gemma 4 E2B | Spaces as U+2581, bytes as `<0xXX>` | 8,134,362 | 0 |
| Raon-1 nano | Characters composed first (NFC) | 8,990,480 | 0 |
| Mellum 2.1 | Each digit alone | 9,009,324 | 0 |
| SparkV1 | Its own JSON, a space in front | 9,998,738 | 0 |
| SparkV1.1 | Its own JSON | 9,999,879 | 0 |
| Qwen3 | GPT-2 with a split pattern | 8,908,168 | 0 |
| GLM-5.3-Flash | GPT-2 with a split pattern | about 8.08 million | 0 |
| Muse Glimmer 1.5 | GPT-2 with a split pattern | about 8.08 million | 0 |

Most of these files hold only the metadata of the published model, cut out by `tools/gguf_header.py`. That is all a tokenizer reads. A further run used random mixes of characters, marks, digits and spaces, and lines of up to 200,000 characters. Nothing differed.

### The 0.1.7 release files

Built from commit `21b3be99`, which carries the tag `v0.1.7`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.7-linux-x86_64.tar.gz` | `328a892d260d4dd4a1b852a6f81872a6e2af04cd9b9fa25ff3068e90539dacaf` | `parity.py` on 55 of the 56 models, the real Qwen4 35B and Muse Glimmer 30B among them, in both modes for the families that have two: no bit differs. DeepSeek V4.1 Flash was not repeated. The published copy was downloaded again: its checksum matches, and it answers a prompt |
| `emeraldstrata-0.1.7-macos-arm64.tar.gz` | `e580ffe903e807d9e0934e1f5f9b440d6477e3535126fd7b0cbfdc5329ab289c` | 741 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output has the same SHA-256 as Linux's for Qwen3-0.6B in both modes, and for Gemma 4 E2B. Muse Glimmer was not run on the Mac |

### The 0.1.6 release files

Built from commit `7ed797f6`, which carries the tag `v0.1.6`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.6-linux-x86_64.tar.gz` | `1e6f3cd0c13fb54bf85dbd6d5bd3dcd6503a0cfc52c448b2cd6007af2f08a3f5` | `parity.py` on all 49 models, in both modes for the families that have two: no bit differs. The published copy was downloaded again: its checksum matches, and it answers a prompt |
| `emeraldstrata-0.1.6-macos-arm64.tar.gz` | `474e9e9bcff9e51c4f548567093927a56c7e79684855b9af694ede9fe7916893` | 733 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output has the same SHA-256 as Linux's for Qwen3-0.6B in both modes, and for Gemma 4 E2B |

The engine refuses a Gemma 4 file in MXFP4 and names the format. That was checked on a small made-up file.

### The 0.1.5 release files

Built from commit `46f6e121`, which carries the tag `v0.1.5`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.5-linux-x86_64.tar.gz` | `13649d09c77496796c36f7936243c33218a6a7e7f58df37e13b7bfa77abb5a36` | `parity.py` on all 36 models, the real Qwen4 35B among them, in both modes: no bit differs. The published copy was downloaded again: its checksum matches, and it answers a prompt |
| `emeraldstrata-0.1.5-macos-arm64.tar.gz` | `c06d0cd0b8b0b82319d0c7f528f9fdacdf2a4769a1422b731942ec11066deb72` | 722 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output for Qwen3-0.6B has the same SHA-256 as Linux's in both modes. Qwen4 was not run on the Mac |

A longer run of the real Qwen4 35B, with a prompt of 2,300 tokens so that its sparse attention is active, was also equal bit for bit (1,489,920 logits, `--fast-cpu`, 16-bit KV cache). That used a build of the same source, made before packaging.

### The 0.1.4 release files

Built from commit `f76617cf`, which carries the tag `v0.1.4`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.4-linux-x86_64.tar.gz` | `fb0e3f013df4c1eb687c4505202093e5e36b2b364009238b8d47fd4d2d725d2a` | `parity.py` on all 32 models, in both modes: no bit differs |
| `emeraldstrata-0.1.4-macos-arm64.tar.gz` | `014f40e3db41c896048d31b225c186288ddd691d9ac76806ade131027f78dd9a` | 719 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output has the same SHA-256 as Linux's in both modes |

### The model check and the conversion job

`hub/engine.js` gave the same answer as the engine's `info` on 12 files: six that run and six that do not. The page was used in Chrome against live Hugging Face pages, with the job service simulated. The conversion job ran here in full for Qwen3-0.6B in Q8_0, without publishing. For Q4_K_M, the quantizing step and the engine's check ran, on a file made from Q8_0. 

On Hugging Face's own machines, the job then converted Qwen3-0.6B to Q4_K_M, ran it in EmeraldStrata 0.1.4 and published it to a private page, in three and a half minutes on `cpu-upgrade`. That was commit `ad8a78bd`. An earlier run stopped at publishing, because the converter's packages replaced the upload library; they now have a Python of their own. The job was started through the Hugging Face API, not from the page, so signing in on the page was not tried.

The page was rebuilt the same night, after Tommy Xaypanya opened it on an iPhone and saw it without its styles. A private Space cannot load a second file inside Hugging Face's frame when the browser blocks third-party cookies, so the page is now one file. It was tested in Chrome inside a frame on another address, with every other file refused, in light and dark, at 393 and 1280 px. Search, checking, the move of sign-in to its own tab, and the conversion screens (finished, failed, no credit) were run, the last three with the job service simulated. It was not run in Safari here. On 31 December the page was opened on Hugging Face in Tommy Xaypanya's Chrome, where searching and checking worked. Sign-in moved to the top, and a conversion became one button.

Later on 31 December the page became public and got EmeraldStrata 0.1.5. The converter now takes any text family that llama.cpp b13849 converts, and tests a file in llama.cpp if EmeraldStrata does not run the family. These jobs ran in full on Hugging Face's `cpu-xl` machines, without publishing. Each new file loaded and named the planets in order:

| Model | File | Tested in |
|---|---|---|
| Qwen/Qwen4-35B-A3B, 113.6 GB | Q4_K_M, 36.08 GB | EmeraldStrata 0.1.5. 24 min 23 s for the whole job, with `hub/job/convert.py` at `6bc03dcd` |
| meta-models/Muse-Glimmer-1.5-30B | Q4_K_M | llama.cpp b13849 |

Five more ran the same way before 0.1.5: `docs/verification/emeraldstrata-page-2026-12-31.md` in the website's repository lists them. All of them were started through the Hugging Face API. Nobody has yet signed in and converted a model from the page.

The page is now a short `index.html` that loads its style and script from this repository at a pinned commit, with integrity hashes. That needs no file from the Space itself, so the iPhone fault above cannot come back that way. The public Space was tested in Chrome, signed out, at 430 px against live Hugging Face pages: Qwen4 runs, Llama does not, Qwen4 and Qwen3.5 can be converted, and Inkling 2 can be converted for llama.cpp. Safari was not tested.

With 0.1.6, `google/gemma-4-E2B-it` was converted to Q4_K_M by the same job, started through the API and without publishing: 4 min 10 s on `cpu-upgrade`, and the new file answered in EmeraldStrata 0.1.6. This conversion needs more than 15 GB of memory: it was stopped for that reason on a machine of that size. The public Space and the page on thox.ai were opened in Chrome, signed out, at 430 px: both say that Gemma 4 E2B runs and offer its 21 files.

With 0.1.7, `meta-models/Muse-Glimmer-1.5-30B` was converted to Q4_K_M by the same job, started through the API and without publishing: 8 min 54 s on `cpu-xl`. The new file is 16.94 GB, and it named the planets in order in EmeraldStrata 0.1.7, at 3.27 tokens a second on that machine. The public Space and the page on thox.ai were opened in Chrome, signed out, at 430 px: both say that Muse Glimmer runs. For GLM-5.3 the job now leaves out `--no-think`, which this engine refuses there. That was checked on the command it builds; no GLM model was converted.

### The 0.1.3 release files

Built from commit `ec230799`, which carries the tag `v0.1.3`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.3-linux-x86_64.tar.gz` | `8524cf5a87e69326ff64faf8b11029eb15517401725f4e53de8db99f9085dcc5` | `parity.py` on all 32 models, in both modes: no bit differs |
| `emeraldstrata-0.1.3-macos-arm64.tar.gz` | `5428fbe03c5e8efedde7d9f89294f8fc9f91475c4fe9340154b4ea2229a029b0` | 718 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output has the same SHA-256 as Linux's in both modes |

### The 0.1.2 release files

Built from commit `3ff3d57e`, which carries the tag `v0.1.2`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.2-linux-x86_64.tar.gz` | `87d965fab0db903eec46b3fe73b14456b8dc1aa55ae8e0e9d34e0421e0be06bb` | `parity.py` with `--fast-cpu` on all 32 models, and in the default mode on the 27 synthetic ones: no bit differs. A build of the same engine passed the default mode on the five real models. The published copy was downloaded again: its checksum matches, and it answers a prompt |
| `emeraldstrata-0.1.2-macos-arm64.tar.gz` | `630286ae14ea28e61a00feb3be4e379dc6a0d5bf2b4bf6b1615d76538f1ea403` | 716 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output has the same SHA-256 as Linux's in both modes |

### The 0.1.1 release files

Built from commit `69806b9e`, which carries the tag `v0.1.1`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.1-linux-x86_64.tar.gz` | `b3e0361e2d11c0f50c804c99f383638c21bc2056ce64752f58db93dfc63c8506` | `parity.py` on all twelve models above: no bit differs. The published copy was downloaded again: its checksum matches, and it answers a prompt |
| `emeraldstrata-0.1.1-macos-arm64.tar.gz` | `af4256e7fab340810eb5dd5d052613c7578ac162cf708c58b827ea37b30a4f33` | 709 tests on that Mac. macOS reports "accepted, Notarized Developer ID". Its `score` output has the same SHA-256 as Linux's |

On an earlier, busier run on that Mac, two tests hit their default time limit. With `BLOOD_TEST_TIMEOUT_MS=300000` all of them pass.

### The 0.1.0 release files

Built from commit `8b283bf2`, which carries the tag `v0.1.0`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.0-linux-x86_64.tar.gz` | `641b81535b45049bfc145fd9099c8146dfde225c2446fe09429671d64e1df78e` | `parity.py` on two real models and the seven synthetic ones: no bit differs. The published copy was downloaded again, and its checksum and `version` match |
| `emeraldstrata-0.1.0-macos-arm64.tar.gz` | `fb645f3575f2b29ec31d9f83d92911cfe7a56fd949f56573ea478f8696449cb9` | 702 tests on that Mac. The packaged command generates text, and its `score` output has the same SHA-256 as Linux's |

They were not run on an older Linux (glibc 2.34 to 2.38), on macOS 15 or 26, or on a second machine of either kind. Those minimums are read from the binaries.

### What the comparison caught

Writing the fast kernels showed a fault in three older functions (Q2_K, Q4_K and Q5_K in `cpu_moe.emerald`): two terms were added to the sum one after the other, where Rust adds their difference. No command used them.

The check fails when it should. It found two faults before 0.1.0 passed:

- Blood's `exp`, `sin`, `cos` and `log1p` round some last bits differently from glibc. Logits differed by up to 7e-5, or 0.16 on the 1-bit file with a 16-bit cache.
- `powi` multiplied in a loop where Rust squares. This was a porting error in `ops.emerald`, and it affected models with M-RoPE.

A hand-made vocabulary showed a third, which 0.1.0 has: a character without a token stopped the text around it from merging. The files compared for 0.1.0 have no such gap.

## Speed

Generation of 40 tokens, greedy, in tokens per second. One run each, on two shared cloud cores (Intel Xeon, 2.30 GHz), so read these as rough.

| Model | Prompt | Emerald | Rust, default CPU path |
|---|---|---|---|
| Qwen3-0.6B Q8_0 | 1 | 4.69 | 3.69 |
| Qwen3-0.6B Q8_0 | 2 | 4.51 | 3.58 |
| Qwen3.5-0.8B Q4_K_M | 1 | 2.32 | 1.96 |
| Qwen3.5-0.8B Q4_K_M | 2 | 2.21 | 2.04 |

The Mac gave 1.79 on the first model while busy with other work, so it says little.

Reading a prompt is faster since 0.1.1, because 32 tokens go through each layer together. The same 201-token prompt, one run each on the same machine:

| Model | One token at a time, as in 0.1.0 | In batches |
|---|---|---|
| Qwen3-0.6B Q8_0 | 5.35 | 22.36 |
| Qwen3-0.6B Q4_K_M | 3.00 | 20.85 |
| Qwen3-0.6B UD-IQ1_S | 2.19 | 19.93 |
| Qwen3.5-0.8B Q4_K_M | 2.57 | 16.37 |

Both tables above are the default, accurate mode, and older than 0.1.2.

For 0.1.2: a 221-token prompt, then 32 tokens, greedy, one run each, on the same kind of machine. Each cell is prompt, then reply, in tokens per second.

| Model | 0.1.1 | 0.1.2 | 0.1.2 `--fast-cpu` | Rust `--fast-cpu` |
|---|---|---|---|---|
| Qwen3-0.6B Q8_0 | 23.5, 3.8 | 25.4, 5.1 | 50.7, **14.7** | 52.9, 9.6 |
| Qwen3-0.6B Q4_K_M | 21.7, 2.2 | 23.6, 3.2 | 43.9, **16.9** | 69.8, 13.1 |
| Qwen3-0.6B IQ4_XS | 22.4, 2.0 | 27.6, 5.2 | 44.7, **18.1** | 68.2, 13.9 |
| Qwen3-0.6B UD-IQ1_S | 21.0, 1.8 | 22.9, 2.5 | 24.2, **15.2** | 51.7, 12.7 |
| Qwen3.5-0.8B Q4_K_M | 15.9, 1.8 | 20.3, 2.7 | 36.0, 13.8 | 89.1, **17.1** |

Rust read prompts faster in every row then. After a 991-token prompt, Qwen3-0.6B Q4_K_M wrote 12.7 tokens a second here and 5.6 in Rust. Only two cores were tried, so this says nothing about a larger processor.

For 0.1.4: the same test, one run each, all in one sitting on an otherwise idle machine of two cores (Intel Xeon, 2.10 GHz). Both engines used `--fast-cpu`.

| Model | 0.1.3 | 0.1.4 | Rust |
|---|---|---|---|
| Qwen3-0.6B Q8_0 | 49.7, 16.4 | 59.0, **16.4** | **64.2**, 11.7 |
| Qwen3-0.6B Q4_K_M | 43.0, 17.2 | **88.0**, **17.3** | 79.1, 14.3 |
| Qwen3-0.6B IQ4_XS | 42.4, 16.8 | **89.6**, **18.1** | 78.2, 14.7 |
| Qwen3-0.6B UD-IQ1_S | 26.2, 16.9 | **93.3**, **17.0** | 57.5, 12.9 |
| Qwen3.5-0.8B Q4_K_M | 35.9, 12.9 | 74.0, 14.9 | **97.4**, **16.3** |

In the default mode, Qwen3-0.6B Q4_K_M read the prompt at 31.5 instead of 24.4, and Qwen3.5-0.8B at 28.5 instead of 20.7.

On the M4 Pro Mac, with Qwen3-0.6B Q8_0, the same prompt was read at 34.3 and 36.7 tokens a second instead of 17.7 and 20.0, and 64 tokens were written at 16.2 and 15.5 instead of 11.5 and 10.9. Those runs had low priority, so only the comparison between them means something.

On a Mac with an M4 Pro, 0.1.2 with `--fast-cpu` read an 8-token prompt at 136.2 tokens a second and wrote 200 tokens at 57.6 (Qwen3-0.6B Q8_0). Tommy Xaypanya ran it once from Terminal, with the build from commit `20675176`, whose engine is the released one. The default mode and the Rust engine were not timed there. Earlier runs on that Mac, started by a background service at low priority, wrote only 7.4 to 8.7.

For 0.1.5: Qwen4-35B-A3B UD-IQ1_S on the same two cores, `--fast-cpu`, a 48-token prompt and 48 tokens. The file is larger than that machine's 15 GB of memory, and part of it was cached. 0.1.5 read the prompt at 7.3 tokens a second and wrote 3.0. Before experts ran side by side it wrote 2.7. Rust read it at 11.4 and wrote 4.4.

For 0.1.6: Gemma 4 on the same two cores, a 31-token prompt and then 20 tokens one at a time, one run each. E2B Q4_K_M wrote 4.0 tokens a second here and 5.4 in Rust. 26B-A4B UD-IQ2_XXS wrote 2.6 here and 4.5 in Rust. DeepSeek V4.1 Flash was not timed.

For 0.1.7: the same two Gemma 4 files on two cores (Intel Xeon, 2.30 GHz), nothing else running. Each figure is the middle one of three runs, in tokens a second. Replies are 32 tokens one at a time; prompts are 221 tokens.

| Model | | 0.1.6 | 0.1.7 | Rust |
|---|---|---|---|---|
| E2B Q4_K_M | Reply | 4.4 | **6.6** | 6.4 |
| E2B Q4_K_M | Prompt | 20.0 | **28.7** | 27.2 |
| 26B-A4B UD-IQ2_XXS | Reply | 2.6 | 3.5 | **4.6** |
| 26B-A4B UD-IQ2_XXS | Prompt | 10.0 | 12.4 | **15.7** |

Two things about these numbers. They come from the `score` command, which in 0.1.6 spent about 50 ms a token sorting all 262,144 scores, so the 0.1.6 figures made that engine look slower than it was at writing text. With `generate`, 60 tokens in two runs each, E2B went from 5.2 and 5.3 to 6.3 and 6.2, and the 26B from 2.9 and 2.9 to 3.4 and 3.5. And this processor has AVX-512, which the original uses and this engine cannot, which is most of what the 26B still lacks.

Muse Glimmer 1.5 30B UD-IQ2_XXS wrote 0.41 tokens a second on the same two cores and read a prompt at 2.41, one run. It was not timed in Rust.

The Rust engine's `--gpu` mode was not measured, and Emerald has no counterpart yet.

## Memory

Since 0.1.3 the model file is mapped: the system reads each part of it on first use. "Own memory" is what only the program can use. The system can take back the rest, which is the file's data. Linux, two cores, `--fast-cpu`, an 8-token prompt and 40 tokens, one run each.

| Model file | Version | Own memory | With the file's data | Whole run, file not cached | Whole run, file cached |
|---|---|---|---|---|---|
| Qwen3-0.6B Q8_0, 610 MB | 0.1.2 | 660 MB | 663 MB | 3.76 s | 3.12 s |
| | 0.1.3 | 50 MB | 663 MB | 4.22 s | 2.88 s |
| Qwen3.5-0.8B Q4_K_M, 508 MB | 0.1.2 | 595 MB | 598 MB | 4.18 s | 4.16 s |
| | 0.1.3 | 87 MB | 598 MB | 4.47 s | 3.72 s |

With the file not cached, repeat runs took 0.3 to 0.9 seconds longer than 0.1.2. `info` on the first file took 0.02 seconds instead of about 0.9.

With all memory limited to 300 MB, the system stopped 0.1.2 on the first model. 0.1.3 finished: the prompt at 4.07 tokens a second, 12 tokens at 0.56, and the same text as without the limit. That is one small model under an artificial limit. For 0.1.5, a 21.9 GB Qwen4 ran on the Linux machine with 15 GB of memory. No model larger than a Mac's memory was tried.

On the M4 Pro Mac, the first model and the same 40 tokens had a peak memory footprint of 1,515 MB with 0.1.2 and 70 MB with 0.1.3, by `/usr/bin/time -l`. One run each.

Reply speed did not change: across the five models, 12.5 to 18.9 tokens a second with 0.1.3 and 12.3 to 18.6 with 0.1.2, two runs each.

A file emptied while a command was using it stopped the command with a bus error. That is how mapped files work, and the original maps its files too.

## Setup

| | |
|---|---|
| Mac | macOS 27.4, Apple silicon, other work running |
| Compiler | Blood 0.0.26, Clang 18.1.3 on Linux, Apple Clang 21.0.0 on macOS |
| Linux | x86-64, glibc 2.39, 2 cores, 15 GB of memory |
| Rust engine | RustingStrata 1.9.1, commit `ac53d84a`, Rust 1.100.1, release build for the same CPU |

| Model file | Source, revision | SHA-256 |
|---|---|---|
| Qwen3-0.6B-Q8_0 | `Qwen/Qwen3-0.6B-GGUF`, `23749fef` | `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031` |
| Qwen3-0.6B-Q4_K_M | `unsloth/Qwen3-0.6B-GGUF`, `50968a44` | `ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a` |
| Qwen3-0.6B-IQ4_XS | same | `dacc1fe1dc6f4799f366ac3385299f71c7e02c58b8702448a174f14d91b1c64d` |
| Qwen3-0.6B-UD-IQ1_S | same | `fcb165efedaee2cfbdefe02bd3bbf22c80cfdb728915fbbe54fa809a8556710a` |
| Qwen3.5-0.8B-Q4_K_M | `unsloth/Qwen3.5-0.8B-GGUF`, `6ab46149` | `bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517` |
| Qwen4-35B-A3B-UD-IQ1_S, part 1 | `unsloth/Qwen4-35B-A3B-GGUF` | `defe6c22cfd4134054eb8fdd157834f01c69e6c8855b124a170f429f1496c053` |
| Same, part 2 | same | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| Gemma 4 E2B Q4_K_M | `unsloth/gemma-4-E2B-it-GGUF` | `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8` |
| Gemma 4 26B-A4B UD-IQ2_XXS | `unsloth/gemma-4-26B-A4B-it-GGUF` | `52f98e6fc6df62438dff8f57ac049f60b4c36acf93786b6aeeedc129acc02343` |
| Gemma 4 unified 0.8B tiny, Q8_0 | `mradermacher/gemma-4-unified-0.8B-tiny-GGUF` | `509c45bdca183ea73ae1c1f248cce7f4e33d1b07e04fb1873f4ebb9321d12c78` |
| Same, Q2_K | same | `929f391b3fc9c2194c628666b165cfb6175dd678e91f4311caf9551141daa0f7` |
| Muse Glimmer 1.5 30B UD-IQ2_XXS | `unsloth/Muse-Glimmer-1.5-30B-GGUF` | `e47bd96abd79f277b86a73869b8cdcd29236b8a3a292940aff608cf5ea921339` |
| DeepSeek V4.1 Flash UD-IQ1_S | `unsloth/DeepSeek-V4.1-Flash-1214-GGUF` | Not computed; it was read in parts |
| Gemma 4 E2B, metadata only | `unsloth/gemma-4-E2B-it-GGUF`, `0314792d`, `MTP/mtp-gemma-4-E2B-it-BF16.gguf` | `e36741883d402517b5a98ea7936d1901319d360b38c178889007d3237086319f` |
| Raon-1 nano, metadata only | `KRAFTON/Raon-1-nano-gguf`, `680b8f82`, `raon-1-nano-F16.gguf` | `d2e62d33482b493de8e7141e7ac48a8abfcd7eca16c323fd9b196984873e073f` |
| Mellum 2.1 12B-A2.5B, metadata only | `JetBrains/Mellum2.1-12B-A2.5B-Instruct-GGUF`, `a7b59537`, `Mellum2.1-12B-A2.5B-Instruct-BF16.gguf` | `cda232b9be94d2e71229003df335381afc1cf1fa18ac990da9b2d891d24e8dcf` |
| SparkV1-10M-A7M Q4_K | `rusting-studio/SparkV1-10M-A7M` | `e09f68883f2f0818670670da72f52f29657d37910e436fa86cdd07417fd4307b` |
| SparkV1.1-50M Q4_K | `rusting-studio/SparkV1.1-50M` | `d3082e35f89170ec16a429ca8109110408ea71bf419ba6f770a47c63a0ad1a63` |

To repeat it, follow [Compare with the Rust engine](DEVELOPMENT.md#compare-with-the-rust-engine).

## Limits

- **No GPU code runs**, so nothing here is evidence about CUDA, Vulkan or HIP.
- **The real GLM-5.3-Flash was not run**, only small made-up models of its kind. Muse Glimmer was run as one file, the 30B in UD-IQ2_XXS.
- **Gemma 4 E4B, 12B and 31B were not run**, and DeepSeek V4.1 Flash on one short text only.
- **Three real mixture-of-experts models were run**, Qwen4 35B, Gemma 4 26B and DeepSeek V4.1 Flash, each in one quantization. Qwen3.8-Flash-Next shares its code and was not run. The other expert families were compared on synthetic models only.
- **Long contexts were compared once each.** 1,500 tokens on Qwen3-0.6B Q4_K_M and 400 on Qwen3.5-0.8B Q4_K_M, both with a 32-bit cache. Nothing longer was tried.
- **Sampling with a temperature was not compared.** The parity runs are on logits and greedy text.
- **Eight vocabularies were compared**: Qwen, GLM, Muse Glimmer, Gemma 4, Raon, Mellum 2 and both Sparks. The other split patterns load, but no file that uses them was checked.
- **15 of the 38 weight formats were not in any file compared.** Their decoders pass the tests ported from Rust.
- **Rust's bits depend on the platform's C library.** Exact equality was shown against Rust on Linux with glibc 2.39. A Rust build on macOS may differ in the last bit.
- **Windows and Linux on ARM were not tried.**
