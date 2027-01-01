# Queue

What is left, in order. Each item is done when its check passes. Line counts are of the Rust source.

| # | Work | Done when |
|---|---|---|
| 5 | Rest of the fast CPU path: the 13 packed types `--fast-cpu` refuses (TQ, PTQ, NVFP4, MXFP4, Q1_0, PQ2_0, Q8_1, Q8_K), and prompts for Q8_0 and Qwen3.5, where the original is still faster | Same bits as the oracle's `--fast-cpu`; prompts as fast as the oracle's |
| 6 | Rest of `model.rs`: Hadamard files, SenseNova-Loop, Mellum, LoRA, MTP, control vectors (`cvec.rs`, 919) | `parity.py --synthetic` gains a passing case for each |
| 7 | The eight families left with their own forward pass, on the CPU: Hy4, Kolibri, GigaChat 4, Inkling 2, Raon, NemoChonk, Cascade, Spark | `parity.py` passes with `--reference` for each |
| 8 | Server and chat page over `pkg/http`: `serve.rs`, `mcp.rs`, `sandbox.rs`, `crew.rs` (145), `hf.rs` (115) | The oracle's HTTP contract tests pass |
| 9 | Vision input | Same embeddings as the oracle |
| 10 | One GPU backend end to end: Vulkan or CUDA through `extern`, then `gpu_model.rs` and its parts (18,077 lines not started) | Same logits as the oracle on a named card |

Done on 30 December 2026: items 1 to 3 (header corrections, one command surface, the remaining tokenizers), batched prompts and memory-mapped files (item 4), notarizing the Mac build, and from item 5 `--fast-cpu` for 20 packed types and faster prompts.

Done on 31 December 2026, from item 6: Qwen4 (hyper-connections, n-gram embeddings, sparse attention) and models in several files.

From item 7, the same day: Gemma 4 and DeepSeek V4.1.

Done on 1 January 2027, from item 7: GLM-5.3-Flash and Muse Glimmer. Gemma 4 E2B reached the speed of the original; for larger mixture-of-experts files the original keeps a lead from AVX-512 kernels, which Blood 0.0.26 cannot compile for this code.

Items 5 to 7 need no special hardware. Item 10 needs a machine with a supported GPU, and it is most of the untouched code.
