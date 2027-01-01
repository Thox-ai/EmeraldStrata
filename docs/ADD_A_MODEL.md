# Add a model

There are three cases. Find yours with `emeraldstrata info MODEL.gguf`.

| What it says | What to do |
|---|---|
| `runs here     yes` | Nothing. Every standard GGUF file of a supported family works as it is |
| The family runs, but there is no GGUF file | [Convert it](#convert-a-model) |
| `unsupported architecture`, or `does not run ... yet` | [Add the family](#add-a-model-family) to the engine. Converting cannot help |

Families that run: GLM-5.3-Flash, Muse Glimmer (text), Gemma 4 (text), DeepSeek V4.1 (text), Qwen4, Qwen3.5 to Qwen3.8 (text), Qwen3, Qwen3 MoE, Qwen3-Next, MiniCPM5 MoE and Recursive Flint. A model may come in several files: pass the one that ends in `-00001-of-` and the number of parts.

## Convert a model

EmeraldStrata has no format of its own. [llama.cpp](https://github.com/ggml-org/llama.cpp) makes the files it reads:

```sh
git clone --depth 1 https://github.com/ggml-org/llama.cpp && cd llama.cpp
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements/requirements-convert_hf_to_gguf.txt huggingface_hub
hf download Qwen/Qwen3-0.6B --local-dir qwen3
python convert_hf_to_gguf.py qwen3 --outfile Qwen3-0.6B-Q8_0.gguf --outtype q8_0
```

For a smaller file, convert with `--outtype auto` and then quantize:

```sh
cmake -B build && cmake --build build --target llama-quantize -j
./build/bin/llama-quantize model.gguf model-Q4_K_M.gguf Q4_K_M
```

`Q4_K_M` suits most people. Then prove it:

```sh
emeraldstrata info model-Q4_K_M.gguf
emeraldstrata generate --model model-Q4_K_M.gguf --chat --fast-cpu --prompt "Why is the sky blue?"
```

Before you publish the file, read the model's license. Keep it with the copy, name the original model, and say how you converted it.

`hub/job/convert.py` does all of this in one go, including the check and a model card. It is the job behind the page in [`hub/`](../hub/README.md).

## Add a model family

You need the Rust engine for reference, so set up both as in [Development](DEVELOPMENT.md#compare-with-the-rust-engine). Say on the model's issue that you are starting.

**Pick the kind of work**

- *The Rust engine runs the family.* Port it. The result must match the Rust engine bit for bit. Most of these have tested parts here already; each file's header lists what is `NOT PORTED`.
- *The Rust engine does not run it either*, such as Llama, Mistral or Gemma 3. There is no reference to match, so open an issue first. We need to agree on what to compare with.

**Then**

1. Read the family's forward pass on the branch `rust-oracle-v1.9.1`: its part of `src/model.rs`, or its own folder.
2. Add its settings to `config.emerald`, and its tensors to `rt_load_layer` with the shape each use needs. A wrong shape must fail at load, not in the forward pass.
3. Write the forward pass in `runtime_cpu.emerald`, or in a file of its own if it shares little. `runtime_gemma4.emerald` is a complete example: it builds on `runtime_own.emerald`, which has the matrix products such families use, and joins the command through `any_load`. Use `runtime_math` for `exp`, `log`, `tanh`, `pow`, `sin` and `cos`.
4. If its text splitter is new, add it to `pre_regexes` in `tokenizer.emerald`.
5. Add a small synthetic case to `tools/synthetic.py`. If the Rust engine's `score` refuses the family, add it to `tools/reference` too. Compare a real file too if a small one exists.
6. Only when it runs, remove its name from `OWN_ARCHS` or its case from `rt_refusal`.
7. Update the tables in the README, user guide and validation report, and the lists in `hub/engine.js`.

**It is done when** both of these pass on Linux, with and without `--fast-cpu`:

```sh
tools/gate.sh
python3 tools/parity.py --emerald ./emeraldstrata --oracle ../oracle/target/release/rustingstrata --synthetic MODEL.gguf
```

Put the last lines of both in your pull request. If something was not checked, say so there.

By contributing you agree that your work is distributed under this repository's [license](../LICENSE.md).
