from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


class ReproductionError(RuntimeError):
    pass


def read_json(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def require(paths):
    missing = [str(p) for p in paths if not Path(p).exists()]
    if missing:
        raise ReproductionError("Missing inputs:\n  " + "\n  ".join(missing))


def environment(build):
    env = os.environ.copy()
    env.update(MPLBACKEND="Agg", MPLCONFIGDIR=str(build / ".matplotlib"),
               PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1")
    env["PYTHONPATH"] = str(ROOT)
    return env


def run(command, build, label, cwd=ROOT, env_extra=None, check=True):
    log = build / "logs" / f"{label}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    with log.open("w") as stream:
        env = environment(build)
        env.update(env_extra or {})
        process = subprocess.run([str(c) for c in command], cwd=cwd,
                                 env=env, stdout=stream,
                                 stderr=subprocess.STDOUT)
    elapsed = time.monotonic() - started
    record = {"command": [str(c) for c in command], "returncode": process.returncode,
              "elapsed_seconds": round(elapsed, 3), "log": str(log)}
    write_json(build / "status" / f"{label}.json", record)
    if process.returncode and check:
        tail = "\n".join(log.read_text(errors="replace").splitlines()[-14:])
        raise ReproductionError(f"Stage {label} failed ({process.returncode}). See {log}\n{tail}")
    state = "passed" if process.returncode == 0 else f"failed ({process.returncode})"
    print(f"{label}: {state} ({elapsed:.1f}s); {log}", flush=True)
    return record
