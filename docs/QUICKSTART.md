# Quick start

From nothing to a model answering on your computer. The model takes 640 MB of disk space.

## 1. Get EmeraldStrata

Download the release. It needs Linux x86-64 with AVX2 and glibc 2.34 or later (Ubuntu 22.04 has it), or an Apple silicon Mac with macOS 15 or later.

```sh
p=linux-x86_64     # on a Mac: p=macos-arm64
curl -LO https://github.com/Thox-ai/EmeraldStrata/releases/download/v0.1.0/emeraldstrata-0.1.0-$p.tar.gz
tar xzf emeraldstrata-0.1.0-$p.tar.gz && cd emeraldstrata-0.1.0-$p
./emeraldstrata version
```

On a Mac, use `curl` as shown. The build is not notarized by Apple, and macOS blocks the copy a browser saves.

You can also [build it yourself](#build-it-yourself).

## 2. Get a model

```sh
curl -L -o qwen3-0.6b.gguf https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q8_0.gguf
./emeraldstrata info qwen3-0.6b.gguf
```

The last line of `info` says whether this engine can run the file.

## 3. Ask it something

```sh
./emeraldstrata generate --model qwen3-0.6b.gguf --chat --no-think --prompt "Why is the sky blue?"
```

The answer appears as it is written. The model runs on your computer, and the prompt is not sent anywhere.

## Build it yourself

EmeraldStrata is built with Blood 0.0.26, the engine under [Emerald](https://github.com/ttracx/emerald). It needs Linux x86-64 or an Apple silicon Mac, Clang 16 or later, and Git.

```sh
git clone --depth 1 https://github.com/ttracx/emerald
sh emerald/tools/install/install.sh --version 0.0.26
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

The last line prints `blood 0.0.26` and a build number.

Then build EmeraldStrata:

```sh
git clone --depth 1 https://github.com/Thox-ai/EmeraldStrata && cd EmeraldStrata
tools/gate.sh build
./emeraldstrata version
```

The first build downloads Blood's `regex` package.

## Next

- [User guide](USER_GUIDE.md): every option, which models run, and what the errors mean
- [Validation report](VALIDATION.md): how the output was checked
