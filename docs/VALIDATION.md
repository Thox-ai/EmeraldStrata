# Validation report

What was checked, how, and what was not. Everything here was run on 30 December 2026.

| Check | Result |
|---|---|
| Tests in the language, Linux x86-64 | 702 of 702 pass |
| Tests in the language, macOS 27.4 on Apple silicon | 702 of 702 pass |
| Token ids against the Rust engine | 80 of 80 texts equal, on five model files |
| Logits against the Rust engine | 10,288,896 compared, all bits equal |
| Generated text against the Rust engine | Equal on 2 prompts of 40 tokens each, on two models |
| Apple silicon against Linux | The `score` output file has the same SHA-256 on both (Qwen3-0.6B Q8_0, 303,872 logits), and a 40-token text is equal |

## Logits and tokens

`tools/parity.py` gives both engines the same file and token ids, and compares every bit of every logit, once with a 32-bit KV cache and once with a 16-bit one. Rust ran its default CPU path. Each real model saw a prompt and six scored positions; each synthetic one saw 12 and 12.

| Model | Formats in the file | Tokens | Logits compared | Bits that differ |
|---|---|---|---|---|
| Qwen3-0.6B Q8_0 | F32, Q8_0 | 16 of 16 | 1,823,232 | 0 |
| Qwen3-0.6B Q4_K_M | F32, Q4_K, Q6_K | 16 of 16 | 1,823,232 | 0 |
| Qwen3-0.6B IQ4_XS | F32, IQ4_XS, Q6_K | 16 of 16 | 1,823,232 | 0 |
| Qwen3-0.6B UD-IQ1_S | F32, IQ1_M, IQ1_S, IQ2_S, IQ2_XXS, IQ3_S, IQ3_XXS, Q2_K, Q5_K | 16 of 16 | 1,823,232 | 0 |
| Qwen3.5-0.8B Q4_K_M (18 of 24 layers DeltaNet) | F32, Q4_K, Q5_K, Q6_K, Q8_0 | 16 of 16 | 2,979,840 | 0 |
| Synthetic `qwen3`, tied head | F32, BF16 | | 2,304 | 0 |
| Synthetic `qwen3moe` | F32, Q4_0 | | 2,304 | 0 |
| Synthetic `minicpm5_moe` | F32, Q8_0 | | 2,304 | 0 |
| Synthetic `flint`, sliding windows and sinks | F32, Q5_0 | | 2,304 | 0 |
| Synthetic `qwen35`, M-RoPE | F32, F16 | | 2,304 | 0 |
| Synthetic `qwen35moe`, shared expert | F32, Q8_0 | | 2,304 | 0 |
| Synthetic `qwen3next` | F32, Q4_1 | | 2,304 | 0 |

The synthetic models are small and random. They show that the arithmetic agrees, including expert routing, and say nothing about the quality of a real model of that kind.

The 16 texts cover accents, eight scripts, emoji, code, runs of spaces and line breaks, digits, contractions and chat markers.

### The 0.1.0 release files

Built from commit `8b283bf2`, which carries the tag `v0.1.0`.

| Archive | SHA-256 | Checked |
|---|---|---|
| `emeraldstrata-0.1.0-linux-x86_64.tar.gz` | `641b81535b45049bfc145fd9099c8146dfde225c2446fe09429671d64e1df78e` | `parity.py` on two real models and the seven synthetic ones: no bit differs. The published copy was downloaded again, and its checksum and `version` match |
| `emeraldstrata-0.1.0-macos-arm64.tar.gz` | `fb645f3575f2b29ec31d9f83d92911cfe7a56fd949f56573ea478f8696449cb9` | 702 tests on that Mac. The packaged command generates text, and its `score` output has the same SHA-256 as Linux's |

They were not run on an older Linux (glibc 2.34 to 2.38), on macOS 15 or 26, or on a second machine of either kind. Those minimums are read from the binaries.

### What the comparison caught

The check fails when it should. It found two faults before it passed:

- Blood's `exp`, `sin`, `cos` and `log1p` round some last bits differently from glibc. Logits differed by up to 7e-5, or 0.16 on the 1-bit file with a 16-bit cache.
- `powi` multiplied in a loop where Rust squares. This was a porting error in `ops.emerald`, and it affected models with M-RoPE.

## Speed

Generation of 40 tokens, greedy, in tokens per second. One run each, on two shared cloud cores (Intel Xeon, 2.30 GHz), so read these as rough.

| Model | Prompt | Emerald | Rust, default CPU path |
|---|---|---|---|
| Qwen3-0.6B Q8_0 | 1 | 4.69 | 3.69 |
| Qwen3-0.6B Q8_0 | 2 | 4.51 | 3.58 |
| Qwen3.5-0.8B Q4_K_M | 1 | 2.32 | 1.96 |
| Qwen3.5-0.8B Q4_K_M | 2 | 2.21 | 2.04 |

The Mac gave 1.79 on the first model while busy with other work, so it says little.

This is the accurate path in both. The Rust engine's `--fast-cpu` and `--gpu` modes are what its users run for speed. They were not measured here, and Emerald has no counterpart yet.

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

To repeat it, follow [Compare with the Rust engine](DEVELOPMENT.md#compare-with-the-rust-engine).

## Limits

- **No GPU code runs**, so nothing here is evidence about CUDA, Vulkan or HIP.
- **No real mixture-of-experts model was run.** Routing was compared on synthetic models only.
- **Long contexts were not compared.** The longest comparison was about 24 tokens.
- **Sampling with a temperature was not compared.** The parity runs are on logits and greedy text.
- **Only the Qwen tokenizers were compared on real vocabularies.** The other patterns load, but no file that uses them was checked.
- **20 of the 38 weight formats were not in any file compared.** Their decoders pass the tests ported from Rust.
- **Rust's bits depend on the platform's C library.** Exact equality was shown against Rust on Linux with glibc 2.39. A Rust build on macOS may differ in the last bit.
- **Windows and Linux on ARM were not tried.**
