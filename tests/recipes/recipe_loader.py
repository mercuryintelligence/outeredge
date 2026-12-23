"""Load a recipe module by path and run its CLI in a subprocess. Stdlib only, no network."""
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # keep bytecode out of the skill folder (it is zipped)

RECIPES = Path(__file__).resolve().parents[2] / "plugins/outeredge/skills/outeredge/templates/recipes"
CONTRACT_KEYS = {"method", "version", "params", "included", "excluded", "result", "warnings"}


def load(name, file="recipe.py"):
    path = RECIPES / name / file
    spec = importlib.util.spec_from_file_location("test_" + name.replace("-", "_") + "_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_args(name, args):
    """Run recipe.py with exactly these arguments, from an empty temp dir."""
    with tempfile.TemporaryDirectory() as tmp:
        argv = [sys.executable, "-B", str(RECIPES / name / "recipe.py")] + list(args)
        return subprocess.run(argv, capture_output=True, text=True, timeout=60, cwd=tmp)


def missing_path():
    """A path that does not exist: inside a fresh temp dir that is removed again."""
    with tempfile.TemporaryDirectory() as tmp:
        return str(Path(tmp) / "absent.json")


def run_cli(name, payload=None, raw=None, extra=()):
    """Write payload (JSON) or raw text to a temp file and run recipe.py --offline --input FILE."""
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "input.json"
        source.write_text(raw if raw is not None else json.dumps(payload), encoding="utf-8")
        argv = [sys.executable, "-B", str(RECIPES / name / "recipe.py"), "--offline", "--input", str(source)]
        proc = subprocess.run(argv + list(extra), capture_output=True, text=True, timeout=60, cwd=tmp)
    return proc
