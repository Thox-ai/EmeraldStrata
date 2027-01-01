"""Convert a Hugging Face model to GGUF, prove that it runs, publish it.

Runs as a Hugging Face Job on the account of the person who started it, in the
python:3.12 image. llama.cpp does the converting, from one pinned commit. Settings come from the environment: SOURCE (model id), REVISION,
QUANT, TARGET (new model id), PRIVATE ("1" or "0"), HF_TOKEN (secret).
Any text model that llama.cpp converts is taken. The new file has to load and write
text before anything is uploaded: in EmeraldStrata if it runs the family, otherwise in llama.cpp.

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

ENGINE = "0.1.7"
ENGINE_SHA = "328a892d260d4dd4a1b852a6f81872a6e2af04cd9b9fa25ff3068e90539dacaf"
LLAMA_TAG = "b13849"
LLAMA_COMMIT = "43f93ee8f1614e5d9b8af3ffa3be8af5c21d8100"
# llama.cpp pins 4.57.6, which cannot read the tokenizers of models published since version 5.
TRANSFORMERS = "5.27.1"
PROMPT = "Name the planets in order from the Sun."
QUANTS = {"Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0"}
# Makers release some models in 4-bit already. llama.cpp keeps those weights as they are; compressing them again would lose accuracy.
NATIVE = {"mxfp4": "MXFP4", "nvfp4": "NVFP4"}
MODEL_ID = re.compile(r"[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}")


def stop(message):
    print(f"RESULT failed: {message}", flush=True)
    sys.exit(1)


def step(message):
    print(f"STEP {message}", flush=True)


def run(*args, **kw):
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run([str(a) for a in args], check=True, **kw)


def cores():
    """The processors this job may use. os.cpu_count() gives the whole host's, which is far more."""
    try:
        quota, period = pathlib.Path("/sys/fs/cgroup/cpu.max").read_text().split()
        return max(1, int(quota) // int(period))
    except (OSError, ValueError):
        return min(len(os.sched_getaffinity(0)), 8)


def native(here):
    """The 4-bit format the maker released, or None for full weights."""
    q = json.loads((pathlib.Path(here) / "config.json").read_text()).get("quantization_config") or {}
    return NATIVE.get(str(q.get("quant_method")).lower()) or NATIVE.get(str(q.get("quant_algo")).lower())


def fetch(url, archive, into):
    with urllib.request.urlopen(url, timeout=300) as r, archive.open("wb") as f:
        shutil.copyfileobj(r, f)
    with tarfile.open(archive) as t:
        t.extractall(into, filter="data")


def llama(work):
    """The converter, and a Python of its own."""
    fetch(f"https://github.com/ggml-org/llama.cpp/archive/{LLAMA_COMMIT}.tar.gz", work / "llama.tar.gz", work)
    app = work / f"llama.cpp-{LLAMA_COMMIT}"
    # Its packages pin an older huggingface_hub, which must not replace the one this script is using.
    run(sys.executable, "-m", "venv", work / "venv")
    python = work / "venv" / "bin" / "python"
    run(python, "-m", "pip", "install", "-q", "-r", app / "requirements" / "requirements-convert_hf_to_gguf.txt", "cmake")
    run(python, "-m", "pip", "install", "-q", f"transformers=={TRANSFORMERS}")
    return app, python


def build(app, python, tool):
    """Build one llama.cpp program and return its path."""
    cmake = python.with_name("cmake")
    if not (app / "build").exists():
        run(cmake, "-S", app, "-B", app / "build", "-DCMAKE_BUILD_TYPE=Release", "-DLLAMA_CURL=OFF", "-DLLAMA_OPENSSL=OFF",
            "-DLLAMA_BUILD_SERVER=OFF", "-DLLAMA_BUILD_UI=OFF", "-DBUILD_SHARED_LIBS=OFF", stdout=subprocess.DEVNULL)
    run(cmake, "--build", app / "build", "--target", tool, "-j", cores(), stdout=subprocess.DEVNULL)
    return app / "build" / "bin" / tool


def quick(seen):
    """The options for a short answer. GLM-5.3 always reasons first, and EmeraldStrata refuses --no-think for it."""
    return ["--fast-cpu"] if "glm5-next" in seen else ["--no-think", "--fast-cpu"]


def try_emerald(work, out):
    """EmeraldStrata's facts and reply, or None if it does not run this file."""
    binary = engine(work)
    seen = subprocess.run([binary, "info", out], capture_output=True, text=True, errors="replace")
    print(seen.stdout, seen.stderr, flush=True)
    if seen.returncode or "runs here     yes" not in seen.stdout:
        return None
    made = subprocess.run([binary, "generate", "--model", out, "--chat", *quick(seen.stdout), "-n", "60", "--temp", "0",
                           "--prompt", PROMPT], capture_output=True, text=True, errors="replace")
    print(made.stdout, made.stderr, flush=True)
    if made.returncode or len(made.stdout.strip()) < 20:
        stop("EmeraldStrata loaded the file but wrote no answer")
    return seen.stdout.strip(), made.stdout.strip()


def try_llama(app, python, out):
    """llama.cpp's reply. The model may think first, so there is room for more words."""
    made = subprocess.run([str(x) for x in (build(app, python, "llama-completion"), "-m", out, "--jinja", "--single-turn", "--no-display-prompt", "--simple-io",
                           "-t", cores(), "-c", "2048", "-n", "120", "--temp", "0", "-p", PROMPT)], capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
    print(made.stdout, made.stderr[-4000:], flush=True)
    sample = made.stdout.replace("> EOF by user", "").strip()
    if made.returncode or len(sample) < 20:
        stop("llama.cpp converted the file but could not run it")
    return sample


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
    """The model page. `facts` is EmeraldStrata's description, or None if llama.cpp ran the test."""
    emerald = facts is not None
    data = info.card_data.to_dict() if info.card_data else {}
    head = {k: data[k] for k in ("license", "license_name", "license_link", "language", "pipeline_tag") if data.get(k)}
    head.update(base_model=src, base_model_relation="quantized", library_name="emeraldstrata" if emerald else "gguf",
                tags=["gguf", "conversational"] + (["emeraldstrata", "emerald"] if emerald else ["llama-cpp"]))
    front = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items())
    llama_link = f"[llama.cpp](https://github.com/ggml-org/llama.cpp) {LLAMA_TAG}"
    get = f"curl -L -o {file} https://huggingface.co/{target}/resolve/main/{file}"
    loss = ("The maker released these weights in 4-bit, and this file keeps them." if quant in NATIVE.values()
            else "Quantizing makes a model smaller and slightly less accurate.")
    if emerald:
        tested = f"loaded and run with [EmeraldStrata](https://github.com/Thox-ai/EmeraldStrata) {ENGINE}"
        how = f"""Install [EmeraldStrata](https://www.thox.ai/emeraldstrata#install), then:

```sh
{get}
./emeraldstrata generate --model {file} --chat {" ".join(quick(facts))} -n 400 --prompt "{PROMPT}"
```

It is a standard GGUF file, so other GGUF tools can read it too."""
        seen, credit = f"```text\n{facts}\n```\n\n", "\nUses RustingStrata by Vasyl Trefilov.\n"
    else:
        tested = "loaded and run with it"
        how = f"""Install {llama_link} or later, then:

```sh
{get}
llama-cli -m {file} --jinja -p "{PROMPT}"
```

Apps built on llama.cpp can read it if their version knows this model family. EmeraldStrata does not run this file yet."""
        seen, credit = "", ""
    return f"""---
{front}
---

# {target.split("/")[1]}

[{src}](https://huggingface.co/{src}) in GGUF format, `{quant}`. It was converted with {llama_link} from revision `{rev[:12]}`, then {tested} before it was published. Text only.

## Run it

{how}

## File

| File | Size | SHA-256 |
|---|---|---|
| `{file}` | {size / 1e9:.2f} GB | `{sha}` |

## Check

The run below shows that the file loads and generates. It says nothing about the quality of the answers.

{seen}Prompt: `{PROMPT}` First words of the reply:

```text
{sample}
```

## Limits and license

{loss} The model's own limits still apply: read the [original card](https://huggingface.co/{src}). The weights keep the original license.
{credit}
Converted on [thox.ai/emeraldstrata](https://www.thox.ai/emeraldstrata).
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
    app, python = llama(work)
    known = subprocess.run([python, "-c", "import sys; sys.path[:0] = ['.', 'gguf-py']; from conversion import TEXT_MODEL_MAP as m; sys.exit(sys.argv[1] not in m)", arch], cwd=app)
    if known.returncode:
        stop(f"llama.cpp {LLAMA_TAG} does not convert {arch} yet")
    kept = native(here)
    if kept:
        print(f"NOTE the maker released this model in {kept}, so the file keeps those weights", flush=True)
        quant = kept
    name = re.sub(r"[^\w.-]", "-", src.split("/")[1])
    out = work / f"{name}-{quant}.gguf"
    full = out if kept or quant == "Q8_0" else work / "full.gguf"
    run(python, app / "convert_hf_to_gguf.py", here, "--outfile", full, "--outtype", "q8_0" if quant == "Q8_0" else "auto")
    shutil.rmtree(here)
    if full != out:
        run(build(app, python, "llama-quantize"), full, out, quant, cores())
        full.unlink()

    step("4/5 Running it")
    facts, sample = try_emerald(work, out) or (None, "")
    if facts is None:
        print("NOTE EmeraldStrata does not run this file yet, so llama.cpp tests it", flush=True)
        sample = try_llama(app, python, out)

    step("5/5 Publishing")
    size = out.stat().st_size
    with out.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    (work / "README.md").write_text(card(src, info.sha, info, quant, out.name, size, sha, target, facts, sample.replace("```", "'''")))
    if not token:
        print((work / "README.md").read_text())
        print("RESULT dry run: nothing was published", flush=True)
        return
    api.create_repo(target, private=env.get("PRIVATE", "1") != "0", exist_ok=True)
    api.upload_file(path_or_fileobj=out, path_in_repo=out.name, repo_id=target, commit_message=f"{quant}, checked with " + (f"EmeraldStrata {ENGINE}" if facts else f"llama.cpp {LLAMA_TAG}"))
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
