# Queue

What is left, in order. Each item is done when its check passes. Line counts are of the Rust source.

| # | Work | Done when |
|---|---|---|
| 1 | Correct the "NOT PORTED" reasons that blame Blood for missing file, thread, environment or C support | No header names a gap that `blood guide std` contradicts |
| 2 | Wire `main.emerald`'s ported command surface to the runtime, and retire its stubs along with `tokenizer_encode`, `gguf_open` and `model_load` | One command surface; `tools/gate.sh` passes |
| 3 | Remaining tokenizers: Gemma 4, Spark, `raon`, `mellum2` | `parity.py` token checks pass on one file of each |
| 4 | Batched prefill, and memory-mapped files | Same bits as now; prefill faster |
| 5 | Fast CPU path: Q8_K kernels with `std.simd` | Same bits as the oracle's `--fast-cpu` |
| 6 | Rest of `model.rs`: hyper-connections, n-gram embeddings, QSA, Hadamard files, Mellum, LoRA, MTP, control vectors (`cvec.rs`, 919) | `parity.py --synthetic` gains a passing case for each |
| 7 | The twelve families with their own forward pass, on the CPU, starting with DeepSeek | The oracle's own fixtures match for each |
| 8 | Server and chat page over `pkg/http`: `serve.rs`, `mcp.rs`, `sandbox.rs`, `crew.rs` (145), `hf.rs` (115) | The oracle's HTTP contract tests pass |
| 9 | Vision input | Same embeddings as the oracle |
| 10 | One GPU backend end to end: Vulkan or CUDA through `extern`, then `gpu_model.rs` and its parts (18,077 lines not started) | Same logits as the oracle on a named card |

Packaging, at any time: sign and notarize the Mac build, so that a copy saved by a browser opens.

Items 1 to 6 need no special hardware. Item 10 needs a machine with a supported GPU, and it is most of the untouched code.
