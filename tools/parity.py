#!/usr/bin/env python3
"""Compare the Emerald engine with the Rust oracle, bit for bit.

Copyright (c) 2026 THOX.ai LLC. Distributed under the RustingStrata License 1.0.
Uses RustingStrata by Vasyl Trefilov.

    python3 tools/parity.py --emerald ./emeraldstrata --oracle ./rustingstrata MODEL.gguf...
    python3 tools/parity.py --emerald ./emeraldstrata --oracle ./rustingstrata --synthetic

For each model: token ids of a fixed text set must be equal, and so must every
bit of every logit over a prompt and a continuation. --synthetic also writes
small random models (needs the `gguf` and `numpy` packages) for architectures
that have no small public file. Exit status: 0 all equal, 1 a difference.
"""
import argparse
import json
import pathlib
import struct
import subprocess
import sys
import tempfile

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


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{p.stderr.strip()}")
    return p.stdout


def tokens(binary, model, text):
    return json.loads(run([binary, "tokenize", "--model", model, "--input", text]).splitlines()[-1])["tokens"]


def score(binary, model, req, out, extra):
    run([binary, "score", "--model", model, "--input", req, "--full-logits", out, *extra])
    data = pathlib.Path(out).read_bytes()
    return data


def compare(args, model, prompt, cont, texts=True):
    """Returns (ok, one line of detail) for `model`."""
    notes = []
    ok = True
    if texts:
        bad = [t for t in TEXTS if tokens(args.emerald, model, t) != tokens(args.oracle, model, t)]
        ok &= not bad
        notes.append(f"tokenizer {len(TEXTS) - len(bad)}/{len(TEXTS)}")
        for t in bad:
            print(f"  tokens differ: {t!r}\n    emerald {tokens(args.emerald, model, t)}\n    oracle  {tokens(args.oracle, model, t)}")
    for kv in ("f32", "f16"):
        with tempfile.TemporaryDirectory() as d:
            req = pathlib.Path(d, "in.json")
            req.write_text(json.dumps({"prompt": prompt, "continuation": cont}))
            a = score(args.emerald, model, req, f"{d}/emerald.bin", ["--kv", kv])
            b = score(args.oracle, model, req, f"{d}/oracle.bin", ["--kv", kv])
        n = len(b) // 4
        if len(a) != len(b):
            return False, f"{kv}: {len(a)} bytes against {len(b)}"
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
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("models", nargs="*")
    args = ap.parse_args()
    failed = 0
    for m in args.models:
        ids = tokens(args.oracle, m, "The quick brown fox jumps over the lazy dog. In 1969, people walked on the Moon")
        ok, note = compare(args, m, ids[:-6], ids[-6:])
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {pathlib.Path(m).name}: {note}", flush=True)
    if args.synthetic:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        import synthetic
        with tempfile.TemporaryDirectory() as d:
            for name, path, vocab in synthetic.write_all(d):
                prompt = [(7 * i + 3) % vocab for i in range(12)]
                cont = [(11 * i + 5) % vocab for i in range(12)]
                ok, note = compare(args, path, prompt, cont, texts=False)
                failed += not ok
                print(f"{'PASS' if ok else 'FAIL'}  synthetic {name}: {note}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
