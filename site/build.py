#!/usr/bin/env python3
"""Build the landing page into site/dist. Copyright (c) 2026 THOX.ai LLC.

    python3 site/build.py            build and check
    python3 site/build.py publish    also push site/dist to the gh-pages branch

The version comes from emerald/package.emerald and the comparison figures from
docs/VALIDATION.md, so the page cannot disagree with either. A figure that is
missing or a difference that is not 0 stops the build.
"""
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DIST = SITE / "dist"
REPO = "https://github.com/Thox-ai/EmeraldStrata"
W, H, CUT, TABLE = 440, 540, 104, 74  # the gem: size, corner cut, inner facet


def stop(message: str) -> None:
    sys.exit(f"site: {message}")


def version() -> str:
    text = (ROOT / "emerald/package.emerald").read_text()
    found = re.search(r'version\s*[:=(]?\s*"?(\d+\.\d+\.\d+)', text)
    return found.group(1) if found else stop("no version in package.emerald")


def models() -> tuple[list[tuple[str, int]], int]:
    """Every compared model with its logit count, from the validation report."""
    text = (ROOT / "docs/VALIDATION.md").read_text()
    table = text.split("| Model | Formats in the file |", 1)[1].split("\n\n", 1)[0]
    out: list[tuple[str, int]] = []
    for line in table.splitlines()[2:]:
        name, _, _, count, differ = (c.strip() for c in line.strip("|").split("|"))
        if differ != "0":
            stop(f"the report has a difference for {name}")
        total = int(count.replace(",", ""))
        many = re.match(r"(\d+) synthetic", name)
        if many:
            n = int(many.group(1))
            out += [("Small test model, one per packed format", total // n)] * n
        elif name.startswith("Synthetic"):
            out.append((f"Small test model, {re.search('`(.+?)`', name).group(1)}", total))
        else:
            out.append((re.sub(r" \(.*", "", name), total))
    total = sum(n for _, n in out)
    if f"{total:,} compared, all bits equal" not in text:
        stop(f"the rows add up to {total:,}, but the report's summary says otherwise")
    return out, total


def gem(layers: list[tuple[str, int]], total: int) -> str:
    """Two half gems of layers. Real models are to scale; small ones are thin lines."""
    real = [m for m in layers if not m[0].startswith("Small")]
    small = [m for m in layers if m[0].startswith("Small")]
    thin = 5
    scale = (H - thin * len(small)) / sum(n for _, n in real)
    order, each = [], len(small) / len(real)
    for i, m in enumerate(real):  # spread the thin layers between the thick ones
        order += small[round(i * each):round((i + 1) * each)] + [m]
    c, mid = CUT, W / 2
    octagon = f"M{c} 0H{W-c}L{W} {c}V{H-c}L{W-c} {H}H{c}L0 {H-c}V{c}Z"
    t = TABLE
    k = c - t * 0.42  # inner corner cut, so the facet edges meet the outer corners
    inner = (f"M{t+k} {t}H{W-t-k}L{W-t} {t+k}V{H-t-k}L{W-t-k} {H-t}H{t+k}L{t} {H-t-k}V{t+k}Z")
    out = [f'<defs><clipPath id="cut"><path d="{octagon}"/></clipPath></defs><g clip-path="url(#cut)">']
    y, thick = 0.0, 0
    for i, (name, n) in enumerate(order):
        h = thin if name.startswith("Small") else n * scale
        if name.startswith("Small"):
            tone = 1 + i % 4
        else:
            thick += 1
            tone = (2, 3, 2, 3, 4)[(thick - 1) % 5]
        label = html.escape(f"{name}: {n:,} scores compared, 0 bits differ", quote=True)
        out.append(f'<g data-m="{label}"><path class="r{tone}" d="M0 {y:.1f}h{mid-3}v{h+.4:.1f}h-{mid-3}z"/>'
                   f'<path class="e{tone}" d="M{mid+3} {y:.1f}h{mid-3}v{h+.4:.1f}h-{mid-3}z"/></g>')
        y += h
    # Light from the upper left, laid over the layers.
    facets = [
        (f"M{c} 0H{W-c}L{W-t-k} {t}H{t+k}Z", "#fff", .26),
        (f"M0 {c}L{c} 0L{t+k} {t}L{t} {t+k}Z", "#fff", .34),
        (f"M0 {c}L{t} {t+k}V{H-t-k}L0 {H-c}Z", "#fff", .12),
        (f"M{W-c} 0L{W} {c}L{W-t} {t+k}L{W-t-k} {t}Z", "#fff", .08),
        (f"M{W} {c}V{H-c}L{W-t} {H-t-k}V{t+k}Z", "#000", .16),
        (f"M0 {H-c}L{t} {H-t-k}L{t+k} {H-t}L{c} {H}Z", "#000", .24),
        (f"M{c} {H}L{t+k} {H-t}H{W-t-k}L{W-c} {H}Z", "#000", .34),
        (f"M{W-c} {H}L{W-t-k} {H-t}L{W-t} {H-t-k}L{W} {H-c}Z", "#000", .44),
    ]
    out.append('<g pointer-events="none">')
    out += [f'<path d="{d}" fill="{f}" opacity="{o}"/>' for d, f, o in facets]
    out.append(f'<path d="{inner}" fill="none" stroke="#fff" stroke-opacity=".3"/></g></g>')
    return "".join(out)


def rows(layers: list[tuple[str, int]]) -> str:
    small = [n for name, n in layers if name.startswith("Small")]
    data = [m for m in layers if not m[0].startswith("Small")]
    data.append((f"{len(small)} small test models", sum(small)))
    return "".join(f'<tr><th scope="row">{html.escape(a)}</th><td>{n:,}</td><td>0</td></tr>' for a, n in data)


def build() -> str:
    v, (layers, total) = version(), models()
    values = {
        "version": v, "release": f"{REPO}/releases/download/v{v}", "blob": f"{REPO}/blob/main",
        "models": str(len(layers)), "total": f"{total:,}", "gem": gem(layers, total),
        "rows": rows(layers), "logo": (ROOT / "hub/logo.svg").read_text().strip(),
    }
    page = re.sub(r"\{(\w+)\}", lambda m: values[m.group(1)], (SITE / "template.html").read_text())
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    (DIST / "index.html").write_text(page)
    for name in ("style.css", "site.js", "icon.svg", "og.png", ".nojekyll"):
        shutil.copy(SITE / name, DIST / name)
    shutil.copytree(SITE / "fonts", DIST / "fonts")
    check(page)
    print(f"site: built {v}, {len(layers)} models, {total:,} scores")
    return v


def check(page: str) -> None:
    """Every local file, anchor and repository path the page names must exist."""
    ids = set(re.findall(r'\bid="([^"]+)"', page))
    for link in re.findall(r'(?:href|src)="([^"]+)"', page):
        if link.startswith("#"):
            ok = link[1:] in ids
        elif link.startswith(f"{REPO}/blob/main/"):
            ok = (ROOT / link.split("/blob/main/")[1].split("#")[0]).exists()
        else:
            ok = link.startswith("https://") or (DIST / link).exists()
        if not ok:
            stop(f"broken link {link}")


def publish(v: str) -> None:
    """Commit site/dist as the whole of gh-pages, on top of what is there."""
    def git(*args: str, cwd: Path = ROOT) -> str:
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
    if git("status", "--porcelain", "--", "site", "docs/VALIDATION.md", "emerald/package.emerald"):
        stop("commit your changes first, so the published page has a source")
    source = git("rev-parse", "--short", "HEAD")
    exists = git("ls-remote", "origin", "refs/heads/gh-pages")
    parent = []
    if exists:
        git("fetch", "--depth=1", "origin", "refs/heads/gh-pages")
        parent = ["-p", git("rev-parse", "FETCH_HEAD")]
    with tempfile.TemporaryDirectory() as tmp:
        index = str(Path(tmp) / "index")
        def staged(*args: str) -> str:
            import os
            return subprocess.run(["git", f"--work-tree={DIST}", *args], cwd=DIST, check=True, capture_output=True,
                                  text=True, env={**os.environ, "GIT_INDEX_FILE": index, "GIT_DIR": git("rev-parse", "--absolute-git-dir")}).stdout.strip()
        staged("add", "-A", "-f", ".")
        tree = staged("write-tree")
    commit = git("commit-tree", tree, *parent, "-m", f"site: {v}, from {source}")
    git("push", "origin", f"{commit}:refs/heads/gh-pages")
    print(f"site: published {commit[:8]} from {source}")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["publish"]):
        stop("usage: python3 site/build.py [publish]")
    built = build()
    if sys.argv[1:]:
        publish(built)
