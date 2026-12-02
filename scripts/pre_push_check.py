"""Fast pre-push CI parity check (catches stdlib-only CI/fast and circular-import bugs in < 5 s).

Why this exists:
  GitHub Actions runs `CI / fast` in bare system Python (no .venv, no numpy/scipy/build123d),
  then runs `CI / cad` inside `.venv` where scripts import `powerplants.firewall_forward`,
  `scripts.check_io320_plumbing`, `engines.*`, etc. in different orders.

Running this script before every `git push` (and via `.git/hooks/pre-push`) catches BOTH
classes of CI failure locally in < 5 seconds:
  1. Bare system Python `ci_checks.py --fast` (exact `CI / fast` environment parity).
  2. `.venv` `ci_checks.py --fast` (runs all CAD/mesh-dependent unit tests too).
  3. Order-sensitive circular-import smoke test across every critical entry module.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV_PY = ROOT / ".venv" / "bin" / "python"

# Import orders that mirror GitHub Actions CI/cad entry scripts
IMPORT_ORDERS: tuple[tuple[str, ...], ...] = (
    ("powerplants.firewall_forward", "engines.lycoming_o320_d2j.engine", "scripts.check_io320_plumbing"),
    ("engines.lycoming_o320_d2j.engine", "powerplants.firewall_forward"),
    ("engines.lycoming_o320_d2j.assemblies.standalone_engine", "scripts.check_o320_full_assembly"),
    ("engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory", "engines.lycoming_o320_d2j.subassemblies.accessory_housing"),
)


def _run(label: str, cmd: list[str]) -> bool:
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[FAIL] {label}")
        if res.stdout.strip():
            print(res.stdout.strip())
        if res.stderr.strip():
            print(res.stderr.strip())
        return False
    print(f"[PASS] {label}")
    return True


def main() -> int:
    ok = True

    # 1. Exact CI / fast parity: bare system Python (zero .venv packages)
    sys_py = shutil.which("python3") or sys.executable
    ok &= _run(f"Bare stdlib CI/fast ({sys_py})", [sys_py, "scripts/ci_checks.py", "--fast"])

    # 2. .venv CI / fast (runs numpy/scipy/CAD unit tests too)
    if VENV_PY.exists():
        ok &= _run("Venv CI/fast", [str(VENV_PY), "scripts/ci_checks.py", "--fast"])

        # 3. Circular-import smoke test across all CI/cad entry orders
        for order in IMPORT_ORDERS:
            code = "import importlib; " + "; ".join(f"importlib.import_module({m!r})" for m in order)
            ok &= _run(f"Import order {' -> '.join(order)}", [str(VENV_PY), "-c", code])

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
