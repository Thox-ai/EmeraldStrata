<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.png">
  <img src="docs/assets/banner-light.png" alt="EmeraldStrata. A GGUF inference engine, being rewritten in Emerald. Your AI. Your Data. Your Rules." width="100%">
</picture>

[![License: RustingStrata 1.0](https://img.shields.io/badge/license-RustingStrata%201.0-05A451)](LICENSE.md)
[![Last commit](https://img.shields.io/github/last-commit/Thox-ai/EmeraldStrata/main?color=05A451)](https://github.com/Thox-ai/EmeraldStrata/commits/main)
[![Release: 0.1.7, CPU preview](https://img.shields.io/badge/release-0.1.7%20CPU%20preview-05A451)](https://github.com/Thox-ai/EmeraldStrata/releases/tag/v0.1.7)
[![THOX.ai](https://img.shields.io/badge/THOX.ai-05A451)](https://thox.ai)
[![Tests: 741 passing](https://img.shields.io/badge/tests-741%20passing-05A451)](docs/VALIDATION.md)
[![Parity: bit-identical on CPU](https://img.shields.io/badge/CPU%20parity-bit--identical-05A451)](docs/VALIDATION.md)
[![Emerald, Blood engine 0.0.26](https://img.shields.io/badge/Emerald-Blood%20engine%200.0.26-3F3F46)](https://github.com/ttracx/emerald)
[![Upstream: RustingStrata 1.9.1](https://img.shields.io/badge/upstream-RustingStrata%201.9.1-3F3F46)](https://github.com/RustingStudio/RustingStrata)
[![Status: rewrite in progress](https://img.shields.io/badge/status-rewrite%20in%20progress-B45309)](#status)

[Website](https://www.thox.ai/emeraldstrata) · [Quick start](#quick-start) · [Status](#status) · [User guide](docs/USER_GUIDE.md) · [Validation](docs/VALIDATION.md) · [Development](docs/DEVELOPMENT.md)

</div>

EmeraldStrata runs GGUF language models on your own computer. It is THOX.ai's rewrite of [RustingStrata](https://github.com/RustingStudio/RustingStrata) by Vasyl Trefilov, from Rust into [Emerald](https://github.com/ttracx/emerald). The CPU engine works today, and its output is bit-for-bit the same as the Rust original's on every model tested. The GPU engines, the server and eight model families are not running yet.

> Uses RustingStrata by Vasyl Trefilov.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/previews/run-dark.png">
  <img src="docs/previews/run-light.png" alt="Terminal output. The info command lists a Qwen3 0.6B file and says it runs on the CPU. The generate command then names the eight planets in order, at 5.83 tokens a second." width="100%">
</picture>

*Real output on a two-core Linux machine, set in TXF colours.*

## Quick start

On Linux x86-64, or an Apple silicon Mac with `p=macos-arm64`:

```sh
p=linux-x86_64
curl -LO https://github.com/Thox-ai/EmeraldStrata/releases/download/v0.1.7/emeraldstrata-0.1.7-$p.tar.gz
tar xzf emeraldstrata-0.1.7-$p.tar.gz && cd emeraldstrata-0.1.7-$p
curl -L -o qwen3-0.6b.gguf https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q8_0.gguf
./emeraldstrata generate --model qwen3-0.6b.gguf --chat --no-think --prompt "Name the planets in order from the Sun."
```

Add `--fast-cpu` for a much faster reply. The wording can differ a little from the default.

To build it instead, you need [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26) (Emerald's compiler), Clang 16 or later, and Git. The [quick start guide](docs/QUICKSTART.md) covers installing them.

```sh
git clone --depth 1 https://github.com/Thox-ai/EmeraldStrata && cd EmeraldStrata
tools/gate.sh build
```

| Command | Does |
|---|---|
| `emeraldstrata info MODEL` | Lists what is in a file and whether this engine runs it |
| `emeraldstrata generate` | Continues a prompt, or answers it with `--chat` |
| `emeraldstrata tokenize` | Prints the token ids of a text |
| `emeraldstrata score` | Writes the model's raw logits, for comparing engines |

## Status

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/coverage-dark.png">
  <img src="docs/assets/coverage-light.png" alt="Of 138 Rust modules, 35 are complete, 81 have their core logic ported, and 22 are not started." width="100%">
</picture>

| Part | State |
|---|---|
| GLM-5.3-Flash, Muse Glimmer, Gemma 4, DeepSeek V4.1, Qwen4, Qwen3.5 to Qwen3.8 (dense and MoE), Qwen3, Qwen3-MoE, Qwen3-Next, MiniCPM5-MoE, Flint | **Run on the CPU**, text only, bit-identical to Rust. GLM was compared on small made-up models only |
| Tokenizers | Every one the Rust engine reads, for `tokenize`. Six kinds were compared on real vocabularies |
| Quantized formats | All 38 decode. The parity runs cover 23 |
| Hy4, Inkling 2, Kolibri, GigaChat 4, NemoChonk, Raon, Spark, Cascade | Their logic is ported and tested in parts. They do not run |
| CUDA, Vulkan and HIP | Policy and tables are ported. No GPU code runs |
| HTTP server, chat page, vision, tools | Request handling is ported and tested in parts. They do not run |
| Speed | With `--fast-cpu`, five small models wrote 15 to 18 tokens a second on two cores, and read a prompt at 59 to 93. On an M4 Pro Mac, one of them wrote 57.6. The default, accurate mode wrote 3 to 5. Gemma 4 E2B wrote 6.6 on two cores, against 6.4 in Rust. The larger Gemma 4 26B wrote 3.5, against 4.6 |

If you need those today, use the Rust engine. It is kept unchanged on the [`rust-oracle-v1.9.1`](https://github.com/Thox-ai/EmeraldStrata/tree/rust-oracle-v1.9.1) branch. The order of the remaining work is in the [queue](docs/QUEUE.md).

> [!WARNING]
> Emerald is early pre-alpha, and so is this engine. Do not use it in production.

## How it is checked

The engine is compared with the Rust original: same file, same tokens, every bit of every logit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/previews/parity-dark.png">
  <img src="docs/previews/parity-light.png" alt="Parity results: five public models and seven synthetic ones, each with all token ids and all logit bits equal to the Rust engine's." width="100%">
</picture>

The method, hardware, file hashes and limits are in the [validation report](docs/VALIDATION.md).

## Repository layout

| Path | Contents |
|---|---|
| `emerald/src/cli.emerald` | The command |
| `emerald/src/runtime_*.emerald` | The CPU engine: model, tokenizer, exact math, tests |
| `emerald/src/` (other files) | The ported modules, each naming the Rust file it comes from |
| `emerald/src/spv_data_*.emerald` | Generated shader tables, 52 MB of the tree |
| `tools/` | `gate.sh` checks, tests and builds; `parity.py` compares engines; `gguf_header.py` cuts a model file down to its tokenizer; `reference/` gives the Rust engine's logits for the families its `score` command refuses; `package.sh` makes a release archive |
| `hub/` | A page for Hugging Face that checks whether a model runs, and converts one |
| `docs/` | Guides, and the upstream Rust documentation for reference |

## Documentation

| For | Read |
|---|---|
| Using it | [Quick start](docs/QUICKSTART.md), [User guide](docs/USER_GUIDE.md) |
| Trusting it | [Validation report](docs/VALIDATION.md) |
| Running or adding a model | [Add a model](docs/ADD_A_MODEL.md) |
| Working on it | [Development](docs/DEVELOPMENT.md), [Decisions](docs/DECISIONS.md), [Queue](docs/QUEUE.md), [Ecosystem map](docs/ecosystem_map.md) |
| Module by module | [Rewrite specification](docs/EMERALD_REWRITE_SPEC.md) |
| The Rust engine | [Upstream documentation](docs/README.md) |

## Releases

[0.1.7](https://github.com/Thox-ai/EmeraldStrata/releases/tag/v0.1.7), 1 January 2027: a CPU-only preview, for Linux x86-64 and Apple silicon. It is also on [Hugging Face](https://huggingface.co/Thox-ai/EmeraldStrata). Every release is on the [releases page](https://github.com/Thox-ai/EmeraldStrata/releases). The `v1.x` tags in this fork are RustingStrata's own; its releases are [upstream](https://github.com/RustingStudio/RustingStrata/releases).

## Agent handoff

Agents: start at [.agents/HANDOFF.md](.agents/HANDOFF.md).

## License

EmeraldStrata is a modified version of RustingStrata, Copyright (c) 2026 Vasyl Trefilov, and is distributed under the same [RustingStrata License 1.0](LICENSE.md). You may use it in commercial products and services. You may not sell it, or access to it, as an inference engine. THOX.ai LLC's changes and third-party notices are in [NOTICE.md](NOTICE.md). THOX.ai is not affiliated with or endorsed by RustingStudio.
