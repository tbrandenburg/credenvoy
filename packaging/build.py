"""Build the portable engine and Python distributions from the four Taskfiles.

Requires Task, Python and uv only for building. No runtime package dependencies.
Run from a clean checkout: python packaging/build.py
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def run(*args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, **kwargs)


def main():
    if DIST.exists():
        raise SystemExit("dist already exists; remove previous build artifacts first")
    version = tomllib.loads(
        (ROOT / "packaging/pyproject.toml").read_text(encoding="utf-8")
    )["project"]["version"]
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "v" + version):
        raise SystemExit("Release tag must match the package version")
    with tempfile.TemporaryDirectory() as temporary:
        stage = Path(temporary)
        engine = stage / "_credenvoy_cli.py"
        env = {**os.environ, "AGENTCFG_EXPORT": str(engine)}
        run("task", "export", "PYTHON=" + sys.executable, cwd=ROOT, env=env)
        result = run(sys.executable, engine, "--version", capture_output=True, text=True)
        if result.stdout.strip() != "Credenvoy " + version:
            raise SystemExit("Runtime and package versions differ")
        shutil.copyfile(ROOT / "packaging/pyproject.toml", stage / "pyproject.toml")
        for filename in ("README.md", "LICENSE", "NOTICE"):
            shutil.copyfile(ROOT / filename, stage / filename)
        DIST.mkdir()
        run("uv", "build", "--out-dir", DIST, stage, cwd=ROOT)
        wheel, = DIST.glob("*.whl")
        sdist, = DIST.glob("*.tar.gz")
        with zipfile.ZipFile(wheel) as archive:
            metadata, = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
            parsed = BytesParser().parsebytes(archive.read(metadata))
            assert parsed["Name"] == "credenvoy" and parsed["Version"] == version
            assert not parsed.get_all("Requires-Dist")
            assert archive.read("_credenvoy_cli.py") == engine.read_bytes()
        shutil.copyfile(engine, DIST / "credenvoy.py")
        run("git", "archive", "--format=zip", "--prefix=credenvoy/",
            "--output=" + str(DIST / "credenvoy-source.zip"), "HEAD", cwd=ROOT)
        names = [wheel, sdist, DIST / "credenvoy.py", DIST / "credenvoy-source.zip"]
        (DIST / "SHA256SUMS").write_text(
            "".join(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n"
                    for p in sorted(names)),
            encoding="ascii", newline="\n",
        )
        print("Built Credenvoy " + version + " with no runtime dependencies.")


if __name__ == "__main__":
    main()
