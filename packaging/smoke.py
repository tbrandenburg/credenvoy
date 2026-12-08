"""Exercise actual installed entry points and remote Taskfiles with synthetic data."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
VERSION = tomllib.loads((ROOT / "packaging/pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
KEY = "SYNTHETIC-DISTRIBUTION-KEY"


def execute(command, args, cwd, env):
    result = subprocess.run(
        [*map(str, command), *args], cwd=cwd, env=env,
        capture_output=True, text=True, timeout=180,
    )
    assert KEY not in result.stdout + result.stderr
    if result.returncode:
        # All credential inputs are synthetic; still do not emit their values.
        raise RuntimeError(
            f"Distribution smoke command failed ({result.returncode}): "
            + result.stderr[:2000]
        )
    return result.stdout


def exercise(command, root, env):
    assert execute(command, ["--version"], root, env).strip() == "Credenvoy " + VERSION
    matrix = json.loads(execute(command, ["matrix"], root, env))
    assert matrix["agent_count"] == 6 and len(matrix["cells"]) == 288
    args = ["--agents", "pi", "--provider", "groq"]
    execute(command, ["install:plan", *args], root, env)
    destination = Path(env["PI_CODING_AGENT_DIR"])
    assert not destination.exists()
    execute(command, ["install", *args], root, env)
    assert json.loads((destination / "auth.json").read_text(encoding="utf-8"))["groq"]["key"] == KEY


def environment(root):
    # No real profiles or credential inputs are inherited.
    env = {k: v for k, v in os.environ.items() if k in (
        "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "PATHEXT",
        "COMSPEC", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "HOME",
        "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
    )}
    env.update(HOME=str(root), USERPROFILE=str(root), GROQ_API_KEY=KEY,
               PI_CODING_AGENT_DIR=str(root / "native"), PYTHONUTF8="1",
               UV_CACHE_DIR=str(root / "uv-cache"), UV_PYTHON_DOWNLOADS="never",
               PIPX_HOME=str(root / "pipx-home"), PIPX_BIN_DIR=str(root / "pipx-bin"))
    return env


def package_smoke():
    for line in (DIST / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, filename = line.split("  ", 1)
        assert hashlib.sha256((DIST / filename).read_bytes()).hexdigest() == digest
    wheel, = DIST.glob("*.whl")
    commands = [
        [sys.executable, DIST / "credenvoy.py"],
        ["uvx", "--offline", "--python", sys.executable, "--from", wheel, "credenvoy"],
        [sys.executable, "-m", "pipx", "run", "--no-cache", "--python", sys.executable,
         "--pip-args=--no-index", "--spec", wheel, "credenvoy"],
    ]
    for command in commands:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            exercise(command, root, environment(root))


def remote_smoke(url):
    # CI supplies the actual public repository Git URL. Trust only github.com in
    # this synthetic test; --yes prints trust prompts to stdout and breaks JSON.
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary).resolve()
        env = environment(root)
        direct = ["task", "--trusted-hosts", "github.com", "--taskfile", url]
        matrix = json.loads(execute(direct, ["matrix", "PYTHON=" + sys.executable], root, env))
        assert matrix["agent_count"] == 6 and len(matrix["cells"]) == 288
        args = ["AGENTS=pi", "PROVIDER=groq", "PYTHON=" + sys.executable]
        execute(direct, ["install:plan", *args], root, env)
        assert not (root / "native").exists()
        # Exercise the namespace include from a separate caller directory.
        (root / "Taskfile.yml").write_text(
            "version: '3'\nincludes:\n  creds:\n    taskfile: " + json.dumps(url) + "\n",
            encoding="utf-8",
        )
        execute(["task", "--trusted-hosts", "github.com"], ["creds:install", *args], root, env)
        assert json.loads((root / "native/auth.json").read_text(encoding="utf-8"))["groq"]["key"] == KEY


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "remote":
        remote_smoke(sys.argv[2])
    elif len(sys.argv) == 1:
        package_smoke()
    else:
        raise SystemExit("Usage: smoke.py [remote GIT_URL]")
