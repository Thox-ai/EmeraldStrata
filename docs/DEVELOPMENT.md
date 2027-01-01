# Development

## How it fits together

```mermaid
flowchart TB
    subgraph runs["Runs today"]
        CLI["cli<br/>info, tokenize, score, generate"] --> RT["runtime_cpu<br/>load, forward pass, KV cache"]
        CLI --> BPE["runtime_bpe<br/>text to tokens"]
        CLI --> SMP["sampling, ops.Sampler<br/>choose the next token"]
        CLI --> CHT["chat<br/>prompt templates"]
        RT --> W["config, weights, gguf<br/>read the file"]
        RT --> Q["quant<br/>38 formats to f32"]
        RT --> OPS["ops, model_cpu_kv, model_swa"]
        OPS --> M["runtime_math<br/>glibc-exact exp, log, sin, cos"]
        BPE --> TOK["tokenizer<br/>patterns, byte map, stop tokens"]
    end
    subgraph parts["Ported and tested in parts, not wired in"]
        SRV["serve, mcp, grammar, sandbox"]
        FAM["twelve model families"]
        MOE["cpu_moe, expert_cache, memory"]
        GPU["gpu_arena, backend, cuda, vulkan, hip tables"]
    end
```

- `emerald/src/runtime_*.emerald` and `cli.emerald` are the engine. They hold what needs files, threads or a whole model.
- Every other file ports one Rust module. Its header names the source, says what is complete and lists what is `NOT PORTED`.
- All files share the namespace `emeraldstrata`, so names carry a prefix (`rt_`, `bpe_`, `cli_`, `srv_`). `priv` limits a name to its file.
- The Rust engine is on the frozen branch `rust-oracle-v1.9.1`. Never commit there.

## Set up

Install Blood as in the [quick start](QUICKSTART.md), then:

```sh
tools/gate.sh                  # check, then all tests
tools/gate.sh build ./emeraldstrata
tools/package.sh               # a release archive for this machine, in dist/
```

A Mac archive for the public is signed and notarized: set `SIGN_ID` and `NOTARY_PROFILE`, as `tools/package.sh` describes.

Source files end in `.emerald`, but the compiler reads `.blood`. `gate.sh` renames them in a temporary copy, so do not run `blood` in this folder. To use another compiler command, set `BLOOD`.

## Compare with the Rust engine

```sh
git worktree add ../oracle origin/rust-oracle-v1.9.1
(cd ../oracle && cargo build --release)     # Rust 1.95 or later
pip install gguf numpy                      # only for --synthetic
python3 tools/parity.py --emerald ./emeraldstrata \
    --oracle ../oracle/target/release/rustingstrata --synthetic MODEL.gguf
```

The Rust `score` command does not take Gemma 4, DeepSeek, GLM and Muse Glimmer. For those, build the small program that asks the Rust engine directly, and name it. `--synthetic` then covers them too. Build it in that folder: its `.cargo/config.toml` turns on your processor's vector instructions, and without them the Rust engine rounds some last bits differently.

```sh
(cd tools/reference && cargo build --release)
python3 tools/parity.py --emerald ./emeraldstrata \
    --oracle ../oracle/target/release/rustingstrata \
    --reference tools/reference/target/release/reference --synthetic MODEL.gguf
```

For a tokenizer alone, a model's metadata is enough, and only that much is downloaded:

```sh
python3 tools/gguf_header.py https://huggingface.co/OWNER/REPO/resolve/main/MODEL.gguf header.gguf
python3 tools/parity.py --emerald ./emeraldstrata \
    --oracle ../oracle/target/release/rustingstrata --tokens-only header.gguf
```

Run this on Linux with glibc: that is where the exact bits were recorded. In a shallow clone, first run `git fetch origin rust-oracle-v1.9.1:refs/remotes/origin/rust-oracle-v1.9.1`.

A change to anything under "Runs today" needs `tools/gate.sh` and `parity.py`, both passing.

**When a logit differs:** check for a changed order of operations first. Sums must run in index order, and `a * b * c` must group as in Rust. Then check for a math function that is not in `runtime_math`. A difference that is larger with `--kv f16` is usually the same difference, magnified by rounding.

## Add an architecture

The full walk-through is in [Add a model](ADD_A_MODEL.md). In short:

1. Read its part of `src/model.rs`, or its own folder, on the oracle branch.
2. Add its tensors to `rt_load_layer` with the shape each use needs. A wrong shape must fail at load, not in the forward pass.
3. Remove its case from `rt_refusal`, or its name from `OWN_ARCHS`, only when it runs.
4. Add a case to `tools/synthetic.py`, and compare a real file too if a small one exists.
5. Update the tables in the README, user guide and validation report.

## Conventions

- Port real logic. Never invent a constant, default or message: take it from the Rust source.
- Refuse what is not ported, with a reason.
- Tests sit beside the code or in `runtime_tests.emerald`, and expected values come from the oracle.
- Commits start with `emerald:`, `docs:` or `repo:` and go straight to `main`. Checks run locally; there is no GitHub Actions workflow.
- Every ported file keeps its credit to Vasyl Trefilov. `LICENSE.md` stays word for word.
- Update [.agents/HANDOFF.md](../.agents/HANDOFF.md) in the same push.

## Generated files

`spv_data_*.emerald` and `vulkan_spv_index.emerald` hold upstream's compiled shaders as tables. `emerald/tools/gen_spv_data.py` writes them. Do not edit them by hand.

## Known limits

The [validation report](VALIDATION.md#limits) lists them.
