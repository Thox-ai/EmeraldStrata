# User guide

EmeraldStrata runs GGUF language models on your computer's CPU. This guide covers the `emeraldstrata` command. To install it, follow the [quick start](QUICKSTART.md).

It suits people who want to try the Emerald engine, or need logits they can compare exactly with another engine. If you need a GPU, a server or one of the models that do not run here yet, use the [Rust engine](#the-rust-engine).

## Models that run

| Architecture in the file | Models |
|---|---|
| `gemma4` | Gemma 4: E2B, E4B, 12B, 26B-A4B and 31B, text only |
| `deepseek41` | DeepSeek V4.1 Flash, text only. Its smallest file is 233 GB |
| `muse-glimmer` | Muse Glimmer 1.5 30B, text only |
| `glm5-next` | GLM-5.3-Flash. Its smallest file is 93 GB. The real model has not been run here: see [limits](VALIDATION.md#limits) |
| `qwen4exp` | Qwen4 and Qwen3.8-Flash-Next, text only |
| `qwen3`, `qwen3moe` | Qwen3 |
| `qwen3next` | Qwen3-Next |
| `qwen35`, `qwen35moe` | Qwen3.5, Qwen3.6 and Qwen3.8, text only |
| `minicpm5_moe` | MiniCPM5 |
| `flint` | Recursive Flint |

Any GGUF quantization the Rust engine reads will load, from 1-bit to 32-bit. No conversion is needed. If a model has no GGUF file, see [Add a model](ADD_A_MODEL.md). Ask about a file with `info`:

```sh
emeraldstrata info MODEL.gguf
```

Its last line starts with `runs here     yes, on the CPU` or `no:` with the reason.

The model file is read from the drive as it is needed, not copied into memory first. The command itself takes little: 50 to 90 MB for the two small models we measured, more as the chat grows. The system keeps the file's data in spare memory, and it can drop that data when another program needs room.

For good speed, have free memory for the whole file. With less, the model still runs, but it reads the drive again for every token and becomes very slow. The first run after a restart is also slower, because the file is read during the prompt.

### Models in several files

Large models often come in parts, such as `MODEL-00001-of-00002.gguf` and `MODEL-00002-of-00002.gguf`. Download all of them into one folder, keep their names, and pass the first one:

```sh
emeraldstrata generate --model MODEL-00001-of-00002.gguf --chat --fast-cpu --prompt "Hello"
```

Do not change, shorten or replace a model file in place while a command uses it. The command can stop with an error, or answer wrongly. Deleting the file, or moving a new one over it, is safe on Linux and macOS.

## Generate text

```sh
emeraldstrata generate --model MODEL.gguf --prompt "Once upon a time" -n 200
emeraldstrata generate --model MODEL.gguf --chat --prompt "Explain tides in one paragraph."
cat notes.txt | emeraldstrata generate --model MODEL.gguf --prompt -
```

Without `--chat` the model continues your text. With it, your text becomes one user message in the model's own chat format, which is what instruction-tuned models expect. Each run is one message: there is no conversation memory yet.

| Option | Meaning | Default |
|---|---|---|
| `-n N` | Most tokens to generate | 128 |
| `--chat` | Treat the prompt as a chat message | off |
| `--no-think` | With `--chat`, ask for a reply without reasoning. GLM-5.3-Flash always reasons, so it refuses this | off |
| `--temp T` | Randomness; 0 always picks the likeliest token | the file's, else 0 |
| `--top-k K` | Choose among the K likeliest tokens | the file's, else all |
| `--top-p P` | Choose among tokens making up probability P | the file's, else 1 |
| `--min-p P` | Drop tokens less likely than P times the best | the file's, else 0 |
| `--seed N` | Same seed, same text | 0 |
| `--fast-cpu` | Integer arithmetic: replies come several times faster, and the text can differ a little. Gemma 4, DeepSeek, GLM and Muse Glimmer always work this way | off |
| `--kv f16` | Store the context in half the memory, slightly less precisely. No effect on those four | `f32` |

The answer goes to standard output. The speed line goes to standard error, so `> answer.txt` saves only the answer.

## Count tokens

```sh
emeraldstrata tokenize --model MODEL.gguf --input "Hello world"
```

This prints `{"tokens":[9707,1879]}` for a Qwen3 model. `--parse-special` puts the model's start token in front when it has one. `--input -` reads standard input.

## Compare logits

`score` feeds a prompt and a continuation, and reports what the model predicted at each step of the continuation:

```sh
echo '{"prompt":[785,6722,315,9625,374],"continuation":[12095,13]}' > in.json
emeraldstrata score --model MODEL.gguf --input in.json --full-logits out.bin
```

It prints the best token and the top five with log-probabilities. `--full-logits` also writes every logit as little-endian 32-bit floats, one row per continuation token. It never overwrites a file.

## Exit status

| Status | Meaning |
|---|---|
| 0 | Done |
| 1 | The work failed: the message says what and where |
| 2 | The request was wrong, such as an unknown option |

## Troubleshooting

**"the Emerald runtime does not run '...' models yet"**: the file is fine, but this engine lacks that model's forward pass. Use the Rust engine.

**"GGUF truncated ... re-download it"**: the download stopped early. Fetch the file again.

**"this model is in 2 parts and 1 can be read here"**: some files of the model are missing. See [models in several files](#models-in-several-files).

**"there is no ... kernel yet"**: Gemma 4, DeepSeek, GLM and Muse Glimmer files with one of 13 rarer weight types, such as NVFP4 or MXFP4, do not run. Choose another version of the model, such as `Q4_K_M`.

**"unsupported tokenizer model" or "unsupported pre-tokenizer"**: neither this engine nor the Rust one reads the file's vocabulary format.

**The reply rambles or ignores the question**: add `--chat`. Without it the model only continues text.

**The reply has tags such as `<|message|>` in it**: Muse Glimmer marks the parts of its answer this way, and the command prints them as they are. With `--no-think` it can still reason for a few lines first.

**The reply repeats itself**: greedy output does this with small models. Try `--temp 0.7 --top-p 0.9`.

## Questions

**Does it send anything over the network?** The command opens no network connection. Building it downloads one compiler package.

**Can I sell a product that uses it?** Yes, including a paid service that answers with it, if you include the line "Uses RustingStrata by Vasyl Trefilov." in its credits. You may not sell EmeraldStrata itself as an inference engine. The [license](../LICENSE.md) has the exact terms.

**Is it as fast as the Rust engine?** On the CPU, about. With `--fast-cpu` in both, on the five models we timed, this engine wrote replies faster on four and read prompts faster on three. Gemma 4 E2B is as fast here. The 26B is about a quarter slower, because the original also has code for newer processors (AVX-512). The [validation report](VALIDATION.md#speed) has the numbers. There is no equivalent of the Rust engine's `--gpu`.

## The Rust engine

The original, unchanged, with GPU support, a server, a chat page and every model family:

```sh
git clone --depth 1 --branch rust-oracle-v1.9.1 https://github.com/Thox-ai/EmeraldStrata strata-rust
cd strata-rust && cargo build --release
./target/release/rustingstrata --help
```

It needs Rust 1.95 or later. Its guide is [USAGE.md](USAGE.md), and current versions are [upstream](https://github.com/RustingStudio/RustingStrata).
