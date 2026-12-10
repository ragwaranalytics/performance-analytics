"""Build and verify the distribution, never the editable checkout."""

import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOTS = (ROOT / "src" / "ragwar_analytics", ROOT / "performance_engine")


def source_files() -> dict[str, Path]:
    files = {}
    for package in PACKAGE_ROOTS:
        if not (package / "__init__.py").is_file():
            raise RuntimeError(f"Missing source package: {package}")
        for source in package.rglob("*.py"):
            files[source.relative_to(package.parent).as_posix()] = source
    return files


def verify_members(expected: set[str], actual: set[str]) -> None:
    missing = expected - actual
    if missing:
        raise RuntimeError(f"Missing distribution files: {sorted(missing)}")


def verify_negative_paths(expected: set[str]) -> None:
    """Prove that omitted packages and provenance source files cannot pass."""
    for omitted in (
        {name for name in expected if name.startswith("performance_engine/")},
        {"performance_engine/normalization.py"},
    ):
        if not omitted or not omitted <= expected:
            raise RuntimeError("Negative fixture must remove real required files")
        try:
            verify_members(expected, expected - omitted)
        except RuntimeError:
            continue
        raise RuntimeError("Missing package or source file was not rejected")


def main() -> None:
    files = source_files()
    expected = set(files)
    verify_negative_paths(expected)
    with tempfile.TemporaryDirectory(prefix="ragwar-dist-") as temp:
        work = Path(temp)
        dist = work / "dist"
        # Default build creates the wheel from the sdist, testing both layouts.
        subprocess.run(
            [sys.executable, "-m", "build", "--outdir", str(dist)],
            cwd=ROOT,
            check=True,
        )
        (wheel,) = dist.glob("*.whl")
        (sdist,) = dist.glob("*.tar.gz")
        with tarfile.open(sdist, "r:gz") as archive:
            members = {name.partition("/")[2] for name in archive.getnames()}
            verify_members(
                {source.relative_to(ROOT).as_posix() for source in files.values()},
                members,
            )
        with zipfile.ZipFile(wheel) as archive:
            verify_members(expected, set(archive.namelist()))
            for name, source in files.items():
                if archive.read(name) != source.read_bytes():
                    raise RuntimeError(f"Wheel source differs from checkout: {name}")

        env = work / "venv"
        venv.EnvBuilder(with_pip=True).create(env)
        python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        subprocess.run(
            [str(python), "-I", "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)],
            cwd=work,
            check=True,
        )
        # -I ignores PYTHONPATH and the current directory; the venv is not editable.
        hashes = {
            name: hashlib.sha256(source.read_bytes()).hexdigest()
            for name, source in files.items()
        }
        smoke = """
import hashlib
import importlib
import json
import sys
from datetime import date
from pathlib import Path

for name, expected_hash in json.loads(sys.argv[1]).items():
    module_name = name.removesuffix(".py").replace("/", ".").removesuffix(".__init__")
    module = importlib.import_module(module_name)
    path = Path(module.__file__).resolve()
    if not path.is_relative_to(Path(sys.prefix).resolve()):
        raise RuntimeError(f"Import escaped installed environment: {module_name}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
        raise RuntimeError(f"Installed source mismatch: {module_name}")

from ragwar_analytics.performance.returns import simple_return
from performance_engine.standards import assess_reference

if simple_return(100, 125) != 0.25:
    raise RuntimeError("Installed analytics return smoke test failed")
result = assess_reference(
    "ILPA-PT",
    profile="private_markets",
    domain="performance",
    period_start=date(2025, 1, 1),
    period_end=date(2025, 12, 31),
)
if result["release_status"] != "HOLD_PENDING_INDEPENDENT_VALIDATION":
    raise RuntimeError("Installed standards assessment lost release hold")
if result["implementation_sha256"] != json.loads(sys.argv[1])["performance_engine/standards.py"]:
    raise RuntimeError("Installed provenance source hash mismatch")
"""
        subprocess.run(
            [str(python), "-I", "-c", smoke, json.dumps(hashes)],
            cwd=work,
            check=True,
        )
    print("Distribution check PASS: sdist, wheel, isolated imports and negative probes")


if __name__ == "__main__":
    main()
