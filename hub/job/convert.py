"""Convert a Hugging Face model to GGUF, prove it in EmeraldStrata, publish it.

Runs as a Hugging Face Job on the account of the person who started it, in the
python:3.12 image. llama.cpp does the converting, from one pinned commit. Settings come from the environment: SOURCE (model id), REVISION,
QUANT, TARGET (new model id), PRIVATE ("1" or "0"), HF_TOKEN (secret).
Nothing is uploaded unless EmeraldStrata loads the file and generates text.

Copyright (c) 2026 THOX.ai LLC. RustingStrata License 1.0.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request

ENGINE = "0.1.4"
ENGINE_SHA = "fb0e3f013df4c1eb687c4505202093e5e36b2b364009238b8d47fd4d2d725d2a"
LLAMA_TAG = "b13849"
LLAMA_COMMIT = "43f93ee8f1614e5d9b8af3ffa3be8af5c21d8100"
QUANTS = {"Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0"}
MODEL_ID = re.compile(r"[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}")
RUNS = {"Qwen4MoeForConditionalGeneration", "Qwen4MoeForCausalLM", "Qwen4ForConditionalGeneration", "Qwen4ForCausalLM",
        "Qwen4ExpForConditionalGeneration", "Qwen4ExpForCausalLM", "MiniCPM5MoEForCausalLM", "MiniCPM5MoeForCausalLM", "FlintForCausalLM",
        "Qwen3ForCausalLM", "Qwen3MoeForCausalLM", "Qwen3NextForCausalLM", "Qwen3_5ForConditionalGeneration",
        "Qwen3_5ForCausalLM", "Qwen3_5MoeForConditionalGeneration", "Qwen3_5MoeForCausalLM"}


def stop(message):
    print(f"RESULT failed: {message}", flush=True)
    sys.exit(1)


def step(message):
    print(f"STEP {message}", flush=True)


def run(*args, **kw):
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run([str(a) for a in args], check=True, **kw)


def fetch(url, archive, into):
    with urllib.request.urlopen(url, timeout=300) as r, archive.open("wb") as f:
        shutil.copyfileobj(r, f)
    with tarfile.open(archive) as t:
        t.extractall(into, filter="data")


def llama(work, quantizer):
    """The converter, a Python of its own and, if needed, a built llama-quantize."""
    fetch(f"https://github.com/ggml-org/llama.cpp/archive/{LLAMA_COMMIT}.tar.gz", work / "llama.tar.gz", work)
    app = work / f"llama.cpp-{LLAMA_COMMIT}"
    # Its packages pin an older huggingface_hub, which must not replace the one this script is using.
    run(sys.executable, "-m", "venv", work / "venv")
    python = work / "venv" / "bin" / "python"
    run(python, "-m", "pip", "install", "-q", "-r", app / "requirements" / "requirements-convert_hf_to_gguf.txt", "cmake")
    if quantizer:
        jobs = os.cpu_count() or 2
        run(python.with_name("cmake"), "-S", app, "-B", app / "build", "-DCMAKE_BUILD_TYPE=Release", "-DLLAMA_CURL=OFF", "-DLLAMA_OPENSSL=OFF",
            "-DLLAMA_BUILD_SERVER=OFF", "-DLLAMA_BUILD_UI=OFF", "-DBUILD_SHARED_LIBS=OFF", stdout=subprocess.DEVNULL)
        run(python.with_name("cmake"), "--build", app / "build", "--target", "llama-quantize", "-j", jobs, stdout=subprocess.DEVNULL)
    return app, python


def engine(work):
    name = f"emeraldstrata-{ENGINE}-linux-x86_64"
    url = f"https://github.com/Thox-ai/EmeraldStrata/releases/download/v{ENGINE}/{name}.tar.gz"
    archive = work / "engine.tar.gz"
    with urllib.request.urlopen(url, timeout=120) as r:
        archive.write_bytes(r.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ENGINE_SHA:
        stop("the EmeraldStrata download does not match its checksum")
    with tarfile.open(archive) as t:
        t.extractall(work, filter="data")
    return work / name / "emeraldstrata"


def card(src, rev, info, quant, file, size, sha, target, facts, sample):
    data = info.card_data.to_dict() if info.card_data else {}
    head = {k: data[k] for k in ("license", "license_name", "license_link", "language", "pipeline_tag") if data.get(k)}
    head.update(base_model=src, base_model_relation="quantized", library_name="emeraldstrata",
                tags=["gguf", "emeraldstrata", "emerald", "conversational"])
    front = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items())
    title = target.split("/")[1]
    return f"""---
{front}
---

# {title}

[{src}](https://huggingface.co/{src}) in GGUF format, `{quant}`. It was converted with [llama.cpp](https://github.com/ggml-org/llama.cpp) {LLAMA_TAG} from revision `{rev[:12]}`, then loaded and run with [EmeraldStrata](https://github.com/Thox-ai/EmeraldStrata) {ENGINE} before it was published.

## Run it

Install EmeraldStrata from its [releases](https://github.com/Thox-ai/EmeraldStrata/releases), then:

```sh
curl -L -o {file} https://huggingface.co/{target}/resolve/main/{file}
./emeraldstrata generate --model {file} --chat --no-think --fast-cpu -n 400 --prompt "Why is the sky blue?"
```

It is a standard GGUF file, so other GGUF tools can read it too.

## File

| File | Size | SHA-256 |
|---|---|---|
| `{file}` | {size / 1e9:.2f} GB | `{sha}` |

## Check

The run below shows that the file loads and generates. It says nothing about the quality of the answers.

```text
{facts}
```

Prompt: `Why is the sky blue?` First words of the reply:

```text
{sample}
```

## Limits and license

Quantizing makes a model smaller and slightly less accurate. The model's own limits still apply: read the [original card](https://huggingface.co/{src}). The weights keep the original license.

Uses RustingStrata by Vasyl Trefilov.
"""


def main():
    env = os.environ
    src, target, quant = env.get("SOURCE", ""), env.get("TARGET", ""), env.get("QUANT", "Q8_0")
    if not MODEL_ID.fullmatch(src) or not MODEL_ID.fullmatch(target):
        stop("the model names are not valid")
    if quant not in QUANTS:
        stop(f"unknown size {quant}")
    token = env.get("HF_TOKEN") or None
    work = pathlib.Path(env.get("WORK", "/tmp/work"))
    work.mkdir(parents=True, exist_ok=True)

    step("1/5 Checking the model")
    try:
        import huggingface_hub  # noqa: F401
    except ImportError:
        run(sys.executable, "-m", "pip", "install", "-q", "--root-user-action=ignore", "huggingface_hub")
    from huggingface_hub import HfApi, snapshot_download
    api = HfApi(token=token)
    info = api.model_info(src, revision=env.get("REVISION") or None, files_metadata=True)
    if info.gated:
        stop("the model is gated, so its owner decides who may share copies")
    if not (info.card_data and info.card_data.get("license")):
        stop("the model names no license, so it cannot be republished")
    arch = ((info.config or {}).get("architectures") or ["unknown"])[0]
    if arch not in RUNS:
        stop(f"EmeraldStrata does not run {arch} yet")
    need = sum(f.size or 0 for f in info.siblings if f.rfilename.endswith(".safetensors"))
    free = shutil.disk_usage(work).free
    if need * 2.6 > free:
        stop(f"the model needs about {need * 2.6 / 1e9:.0f} GB of disk and this machine has {free / 1e9:.0f} GB")
    if token and api.repo_exists(target):  # An earlier run that stopped can leave it empty.
        if set(api.list_repo_files(target)) - {".gitattributes"}:
            stop(f"{target} already has files; choose another name")
        if api.model_info(target).private != (env.get("PRIVATE", "1") != "0"):
            stop(f"{target} exists with another visibility; choose another name")

    step("2/5 Downloading")
    here = snapshot_download(src, revision=info.sha, local_dir=work / "source", token=token,
                             allow_patterns=["*.safetensors", "*.json", "*.txt", "*.model", "*.jinja"])

    step("3/5 Converting")
    app, python = llama(work, quant != "Q8_0")
    name = re.sub(r"[^\w.-]", "-", src.split("/")[1])
    out = work / f"{name}-{quant}.gguf"
    full = out if quant == "Q8_0" else work / "full.gguf"
    run(python, app / "convert_hf_to_gguf.py", here, "--outfile", full, "--outtype", "q8_0" if quant == "Q8_0" else "auto")
    shutil.rmtree(here)
    if full != out:
        run(app / "build" / "bin" / "llama-quantize", full, out, quant)
        full.unlink()

    step("4/5 Running it in EmeraldStrata")
    binary = engine(work)
    seen = subprocess.run([binary, "info", out], capture_output=True, text=True)
    print(seen.stdout, seen.stderr, flush=True)
    if seen.returncode or "runs here     yes" not in seen.stdout:
        stop("EmeraldStrata does not run the converted file")
    made = subprocess.run([binary, "generate", "--model", out, "--chat", "--no-think", "--fast-cpu", "-n", "60", "--temp", "0",
                           "--prompt", "Why is the sky blue?"], capture_output=True, text=True, errors="replace")
    print(made.stdout, made.stderr, flush=True)
    sample = made.stdout.strip()
    if made.returncode or len(sample) < 20:
        stop("EmeraldStrata loaded the file but wrote no answer")

    step("5/5 Publishing")
    size = out.stat().st_size
    with out.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    (work / "README.md").write_text(card(src, info.sha, info, quant, out.name, size, sha, target, seen.stdout.strip(), sample.replace("```", "'''")))
    if not token:
        print((work / "README.md").read_text())
        print("RESULT dry run: nothing was published", flush=True)
        return
    api.create_repo(target, private=env.get("PRIVATE", "1") != "0", exist_ok=True)
    api.upload_file(path_or_fileobj=out, path_in_repo=out.name, repo_id=target, commit_message=f"{quant}, checked with EmeraldStrata {ENGINE}")
    for f in info.siblings:
        if f.rfilename.upper() in ("LICENSE", "LICENSE.TXT", "LICENSE.MD", "NOTICE"):
            got = api.hf_hub_download(src, f.rfilename, revision=info.sha)
            api.upload_file(path_or_fileobj=got, path_in_repo=f.rfilename, repo_id=target, commit_message="The original license")
    api.upload_file(path_or_fileobj=work / "README.md", path_in_repo="README.md", repo_id=target, commit_message="Model card")
    print(f"RESULT published https://huggingface.co/{target}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        stop(f"a conversion step ended with code {e.returncode}")
    except Exception as e:  # The page shows this line, so every ending needs one.
        stop(f"{type(e).__name__}: {str(e)[:300]}")
