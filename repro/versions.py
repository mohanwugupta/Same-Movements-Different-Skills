"""Check configured scientific source hashes and detect unexpected source files."""
from pathlib import Path

from .common import ROOT, ReproductionError, read_json, sha256, write_json


def source_versions(build, strict=True):
    selection = read_json(ROOT / "config/source_selection.json")
    records = []
    known = set()
    for role in ["selected", "inactive_alternatives"]:
        for item in selection[role]:
            path = ROOT / item["path"]
            known.add(item["path"])
            digest = sha256(path) if path.is_file() else None
            records.append({"path": item["path"], "role": role,
                            "expected_sha256": item["sha256"], "actual_sha256": digest,
                            "pass": digest == item["sha256"]})
    for directory in ["analysis", "srn"]:
        for path in sorted((ROOT / directory).rglob("*")):
            if path.is_file() and path.suffix.lower() in [".r", ".rmd", ".ipynb", ".py"]:
                relative = path.relative_to(ROOT).as_posix()
                if relative not in known:
                    records.append({"path": relative, "role": "unreviewed_alternative", "pass": False})
    result = {"pass": all(item["pass"] for item in records), "checks": records,
              "selection": "config/source_selection.json",
              "interpretation": "SHA-256 comparison of configured scientific sources, including detection of unexpected analysis source files."}
    write_json(build / "source-versions.json", result)
    if strict and not result["pass"]:
        failed = ", ".join(item["path"] for item in records if not item["pass"])
        raise ReproductionError("Scientific source checksum mismatch or unexpected source file: " + failed +
                                ". Inspect source-versions.json and restore the configured sources before rerunning.")
    return result
