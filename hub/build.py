"""Build the page in two steps, because the second one names the commit that holds the first.

    python3 hub/build.py assets COMMIT   dist/page.css and dist/page.js; COMMIT is pushed and holds hub/job
    git commit and push
    python3 hub/build.py page COMMIT     dist/index.html; COMMIT is pushed and holds the two files above

Hugging Face shows a Space in a frame. While the Space is private, a browser that
blocks third-party cookies (every iPhone) cannot load a second file from it. So the
Space holds index.html alone, and the style, script and fonts come from this public
repository through jsDelivr. The page names one commit and the SHA-384 of the style and
the script, so a browser refuses a file that was changed. The conversion script comes
from GitHub and is checked by its SHA-256. esbuild, through npx, shortens the script.
"""
import base64
import hashlib
import json
import pathlib
import re
import subprocess
import sys

HUB = pathlib.Path(__file__).resolve().parent
DIST = HUB / "dist"
CDN = "https://cdn.jsdelivr.net/gh/Thox-ai/EmeraldStrata"
ESBUILD = "esbuild@0.28.2"


def module(name, exports, needs=""):
    """One source file as a function that returns its exports."""
    code = re.sub(r"^import .*?;\n", "", (HUB / f"{name}.js").read_text(), flags=re.M).replace("export ", "")
    return f"const {{ {', '.join(exports)} }} = (() => {{\n{code}\nreturn {{ {', '.join(exports)} }};\n}})();\n"


def assets(ref):
    style = (HUB / "style.css").read_text().replace("{assets}", "../fonts")
    style = re.sub(r"\s*\n\s*", "\n", re.sub(r"/\*.*?\*/", "", style, flags=re.S)).strip()
    job = (HUB / "job" / "convert.py").read_bytes()
    app = re.sub(r"^import .*?;\n", "", (HUB / "app.js").read_text(), flags=re.M)
    app = app.replace("{job}", f"https://raw.githubusercontent.com/Thox-ai/EmeraldStrata/{ref}/hub/job/convert.py").replace("{jobsha}", hashlib.sha256(job).hexdigest())
    logo = f"document.querySelector('.brand').innerHTML = {json.dumps((HUB / 'logo.svg').read_text().strip())};\n"
    script = logo + module("engine", ["archVerdict", "CONVERTS", "familyName", "judge", "PLANNED", "readHeader", "RUNS", "runsIn", "VERSION"]) \
        + module("oauth", ["canSignIn", "finishSignIn", "inFrame", "ownTab", "session", "signIn", "signOut", "wanted", "wantsSignIn"]) + app
    script = subprocess.run(["npx", "--yes", ESBUILD, "--minify", "--target=es2022", "--format=esm"], input=script, capture_output=True, text=True, check=True).stdout
    if "{assets}" in style or "{job" in script:
        sys.exit("a placeholder was left")
    DIST.mkdir(exist_ok=True)
    (DIST / "page.css").write_text(style + "\n")
    (DIST / "page.js").write_text(script)


def page(ref):
    text = (HUB / "index.html").read_text()
    for name in ("page.css", "page.js"):
        digest = base64.b64encode(hashlib.sha384((DIST / name).read_bytes()).digest()).decode()
        text = text.replace("{%s}" % name, f'"{CDN}@{ref}/hub/dist/{name}" integrity="sha384-{digest}" crossorigin="anonymous"')
    if "{page" in text:
        sys.exit("a placeholder was left")
    (DIST / "index.html").write_text(text)
    print(f"index.html {len(text.encode())} bytes, sha256 {hashlib.sha256(text.encode()).hexdigest()}")


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("assets", "page") or not re.fullmatch(r"[0-9a-f]{40}", sys.argv[2]):
        sys.exit(__doc__)
    {"assets": assets, "page": page}[sys.argv[1]](sys.argv[2])


if __name__ == "__main__":
    main()
