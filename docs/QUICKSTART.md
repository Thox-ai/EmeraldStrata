# Quick start

From nothing to a model answering on your computer. Allow about 1.5 GB of disk space: 100 MB for the source, 640 MB for the model, and room for the compiler and build.

## 1. Install the compiler

EmeraldStrata is built with Blood 0.0.26, the engine under [Emerald](https://github.com/ttracx/emerald). It needs Linux x86-64 or an Apple silicon Mac, Clang 16 or later, and Git.

```sh
git clone --depth 1 https://github.com/ttracx/emerald
sh emerald/tools/install/install.sh --version 0.0.26
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

The last line prints `blood 0.0.26` and a build number.

## 2. Build EmeraldStrata

```sh
git clone --depth 1 https://github.com/Thox-ai/EmeraldStrata && cd EmeraldStrata
tools/gate.sh build
./emeraldstrata version
```

The first build downloads Blood's `regex` package.

## 3. Get a model

```sh
curl -L -o qwen3-0.6b.gguf https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q8_0.gguf
./emeraldstrata info qwen3-0.6b.gguf
```

The last line of `info` says whether this engine can run the file.

## 4. Ask it something

```sh
./emeraldstrata generate --model qwen3-0.6b.gguf --chat --no-think --prompt "Why is the sky blue?"
```

The answer appears as it is written. The model runs on your computer, and the prompt is not sent anywhere.

## Next

- [User guide](USER_GUIDE.md): every option, which models run, and what the errors mean
- [Validation report](VALIDATION.md): how the output was checked
