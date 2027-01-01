#!/usr/bin/env python3
"""Compare the Emerald engine with the Rust oracle, bit for bit.

Copyright (c) 2026 THOX.ai LLC. Distributed under the RustingStrata License 1.0.
Uses RustingStrata by Vasyl Trefilov.

    python3 tools/parity.py --emerald ./emeraldstrata --oracle ./rustingstrata MODEL.gguf...
    python3 tools/parity.py --emerald ./emeraldstrata --oracle ./rustingstrata --synthetic
    python3 tools/parity.py --emerald ./emeraldstrata --oracle ./rustingstrata --fast-cpu MODEL.gguf...
    python3 tools/parity.py --emerald ./emeraldstrata --oracle ./rustingstrata --tokens-only MODEL.gguf...

For each model: token ids of a fixed text set must be equal, and so must every
bit of every logit over a prompt and a continuation. --synthetic also writes
small random models (needs the `gguf` and `numpy` packages): architectures that
have no small public file, and one model for each of 20 packed weight types. --tokens-only compares token ids alone, on the
text set and on every Unicode character, so a file without weights will do (see
tools/gguf_header.py). The oracle's `score` does not take gemma4 and deepseek41;
--reference names the program that gives its logits for them, built with
`cargo build --release` in tools/reference. --fast-cpu gives that flag to both engines, whose fast
paths have bits of their own. Exit status: 0 all equal, 1 a difference.
"""
import argparse
import itertools
import json
import math
import pathlib
import struct
import subprocess
import sys
import tempfile

OWN = ("gemma4", "deepseek41", "glm5-next", "muse-glimmer")
TEXTS = [
    "Hello world! It's 2026, and we're testing.",
    "naïve café, Ünïcödé, Ελληνικά, русский текст, עברית, العربية",
    "日本語のテキストと中文文本，还有한국어。",
    "def f(x):\n    return x**2  # square\n\n\n\tif True:\r\n        pass",
    "  leading, trailing and   inner   spaces   ",
    "1234567890 3.14159 1,000,000 ½ ² Ⅷ",
    "emoji 👩‍👩‍👧‍👦 🇫🇷 👍🏽 and combining e\u0301 a\u0308",
    "<|im_start|>user\nhi<|im_end|>\n<|im_start|>assistant\n<think>",
    "'s 't 're 've 'm 'll 'd 'S 'LL isn't I'D",
    "a", " ", "\n", "\n\n \n", "!!!???...", "don\u2019t \u201cquote\u201d \u2014 dash\u2026",
    "\u00a0nbsp\u2003em space\u200bzero width\u3000ideographic",
]


def run(cmd, text=None):
    p = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{p.stderr.strip()}")
    return p.stdout


def tokens(binary, model, text):
    return json.loads(run([binary, "tokenize", "--model", model, "--input", text]).splitlines()[-1])["tokens"]


def compare_tokens(args, model):
    """Returns (ok, one line of detail) for the tokenizer of `model` alone."""
    chars = [chr(c) for c in range(1, 0xE0000) if not 0xD800 <= c < 0xE000]
    # Each character between a letter and two marks that normalization reorders.
    blocks = ["".join(f"a{c}\u0301\u0323b1 " for c in chars[i:i + 50000]) for i in range(0, len(chars), 50000)]
    bad = ids = 0
    for text in TEXTS + ["<|user|>x<|end|> y<|assistant|>", "<eos> a<turn|>b", "<unk><0x41>"] + blocks:
        a, b = (json.loads(run([e, "tokenize", "--model", model, "--input", "-"], text).splitlines()[-1])["tokens"] for e in (args.emerald, args.oracle))
        ids += len(b)
        if a != b:
            bad += 1
            at = next((i for i, (p, q) in enumerate(zip(a, b)) if p != q), min(len(a), len(b)))
            print(f"  tokens differ at {at} of {len(b)}: {text[:60]!r}")
    return bad == 0 and ids > len(chars), f"{len(chars)} characters, {ids} token ids, {bad} texts differ"


def score(binary, model, req, out, extra):
    run([binary, "score", "--model", model, "--input", req, "--full-logits", out, *extra])
    return pathlib.Path(out).read_bytes()


def architecture(emerald, model):
    return next(line.split()[1] for line in run([emerald, "info", model]).splitlines() if line.startswith("architecture"))


def compare(args, model, prompt, cont, texts=True):
    """Returns (ok, one line of detail) for `model`."""
    notes = []
    ok = True
    fast = ["--fast-cpu"] if args.fast_cpu else []
    if texts:
        bad = [t for t in TEXTS if tokens(args.emerald, model, t) != tokens(args.oracle, model, t)]
        ok &= not bad
        notes.append(f"tokenizer {len(TEXTS) - len(bad)}/{len(TEXTS)}")
        for t in bad:
            print(f"  tokens differ: {t!r}\n    emerald {tokens(args.emerald, model, t)}\n    oracle  {tokens(args.oracle, model, t)}")
    own = architecture(args.emerald, model) in OWN
    if own and not args.reference:
        return False, "this family needs --reference (see tools/reference)"
    # The families with a forward pass of their own keep f32 rows and choose their products by matrix.
    for kv in ("f32",) if own else ("f32", "f16"):
        with tempfile.TemporaryDirectory() as d:
            req = pathlib.Path(d, "in.json")
            req.write_text(json.dumps({"prompt": prompt, "continuation": cont}))
            a = score(args.emerald, model, req, f"{d}/emerald.bin", ["--kv", kv, *fast])
            if own:
                run([args.reference, model, req, f"{d}/oracle.bin"])
                b = pathlib.Path(d, "oracle.bin").read_bytes()
            else:
                b = score(args.oracle, model, req, f"{d}/oracle.bin", ["--kv", kv, *fast])
        n = len(b) // 4
        if len(a) != len(b):
            return False, f"{kv}: {len(a)} bytes against {len(b)}"
        if not all(map(math.isfinite, struct.unpack(f"<{n}f", b))):
            return False, f"{kv}: the oracle's logits are not all finite, so equality would show nothing"
        if a == b:
            notes.append(f"kv {kv}: {n} logits, all bits equal")
            continue
        ok = False
        x, y = struct.unpack(f"<{n}f", a), struct.unpack(f"<{n}f", b)
        diff = sum(1 for p, q in zip(x, y) if p != q)
        worst = max(abs(p - q) for p, q in zip(x, y))
        w = n // len(cont)
        same = sum(1 for i in range(len(cont)) if max(range(w), key=lambda j: x[i * w + j]) == max(range(w), key=lambda j: y[i * w + j]))
        notes.append(f"kv {kv}: {diff} of {n} logits differ, worst {worst:.3g}, argmax {same}/{len(cont)}")
    return ok, "; ".join(notes)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--emerald", required=True)
    ap.add_argument("--oracle", required=True)
    ap.add_argument("--reference", help="the program of tools/reference, for the families with a forward pass of their own")
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--tokens-only", action="store_true")
    ap.add_argument("--fast-cpu", action="store_true")
    ap.add_argument("models", nargs="*")
    args = ap.parse_args()
    failed = 0
    for m in args.models:
        if args.tokens_only:
            ok, note = compare_tokens(args, m)
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {pathlib.Path(m).name}: {note}", flush=True)
            continue
        # Long enough for several of the engine's prompt batches, with a partial one.
        ids = tokens(args.oracle, m, "The quick brown fox jumps over the lazy dog. In 1969, people walked on the Moon. " * 4)
        ok, note = compare(args, m, ids[:-6], ids[-6:])
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {pathlib.Path(m).name}: {note}", flush=True)
    if args.synthetic:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        import synthetic
        with tempfile.TemporaryDirectory() as d:
            own = synthetic.write_own(d) if args.reference else []
            for name, path, vocab in itertools.chain(synthetic.write_all(d), synthetic.write_packed(d), own):
                prompt = [(7 * i * i + 3) % vocab for i in range(75)]
                cont = [(11 * i + 5) % vocab for i in range(12)]
                ok, note = compare(args, path, prompt, cont, texts=False)
                failed += not ok
                print(f"{'PASS' if ok else 'FAIL'}  synthetic {name}: {note}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
