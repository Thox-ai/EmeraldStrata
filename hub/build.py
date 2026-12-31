"""Fold the page into one file, dist/index.html.

Run: python3 hub/build.py COMMIT   (a pushed commit that holds hub/fonts and hub/job)

Hugging Face shows a Space in a frame. While the Space is private, a browser that
blocks third-party cookies (every iPhone) cannot load a second file from it, so the
styles and the script have to be inside the page. The three fonts come from
this public repository through jsDelivr, and the conversion script from GitHub.
esbuild, through npx, shortens the script so that the page fits in one upload.
"""
import hashlib
import pathlib
import re
import subprocess
import sys

HUB = pathlib.Path(__file__).resolve().parent
LIMIT = 64 * 1024
ESBUILD = "esbuild@0.28.2"


def module(name, exports, needs=""):
    """One source file as a function that returns its exports."""
    code = re.sub(r"^import .*?;\n", "", (HUB / f"{name}.js").read_text(), flags=re.M).replace("export ", "")
    return f"const {{ {', '.join(exports)} }} = (() => {{\n{code}\nreturn {{ {', '.join(exports)} }};\n}})();\n"


def main():
    ref = sys.argv[1]
    if not re.fullmatch(r"[0-9a-f]{40}", ref):
        sys.exit("give the full commit id")
    style = (HUB / "style.css").read_text().replace("{assets}", f"https://cdn.jsdelivr.net/gh/Thox-ai/EmeraldStrata@{ref}/hub/fonts")
    style = re.sub(r"\s*\n\s*", "\n", re.sub(r"/\*.*?\*/", "", style, flags=re.S)).strip()
    job = (HUB / "job" / "convert.py").read_bytes()
    app = re.sub(r"^import .*?;\n", "", (HUB / "app.js").read_text(), flags=re.M)
    app = app.replace("{job}", f"https://raw.githubusercontent.com/Thox-ai/EmeraldStrata/{ref}/hub/job/convert.py").replace("{jobsha}", hashlib.sha256(job).hexdigest())
    script = module("engine", ["archVerdict", "CONVERTS", "familyName", "judge", "PLANNED", "readHeader", "RUNS", "runsIn", "VERSION"]) \
        + module("oauth", ["canSignIn", "finishSignIn", "inFrame", "ownTab", "session", "signIn", "signOut", "wanted", "wantsSignIn"]) + app
    script = "\n".join(x.strip() for x in script.split("\n") if x.strip() and not re.match(r"\s*//", x))
    script = subprocess.run(["npx", "--yes", ESBUILD, "--minify", "--charset=utf8", "--target=es2022", "--format=esm"], input=script, capture_output=True, text=True, check=True).stdout.strip()
    if "</script" in script:
        sys.exit("the script would end the page early")
    page = (HUB / "index.html").read_text().replace("<!--{logo}-->", (HUB / "logo.svg").read_text().strip()).replace("/*{style}*/", style).replace("/*{script}*/", script)
    if "{assets}" in page or "{job" in page:
        sys.exit("a placeholder was left")
    out = HUB / "dist" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page)
    size = len(page.encode())
    print(f"{out} {size} bytes, sha256 {hashlib.sha256(page.encode()).hexdigest()}")
    if size > LIMIT:
        sys.exit(f"over the {LIMIT}-byte limit for one upload")


if __name__ == "__main__":
    main()
