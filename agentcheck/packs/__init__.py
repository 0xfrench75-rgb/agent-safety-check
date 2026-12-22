"""Ready-made policy and scenario sets that ship with agentcheck.

Each pack is a folder with ``policy.json`` and ``scenarios/``. They are package
data, so ``agentcheck run --pack payments-support`` works after a plain
``pip install``, from any folder.
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PACK = "support-ops"


def available() -> list[str]:
    names = sorted(d.name for d in HERE.iterdir() if (d / "policy.json").is_file())
    return [DEFAULT_PACK] + [n for n in names if n != DEFAULT_PACK]


def paths(name: str = DEFAULT_PACK) -> tuple[Path, Path]:
    """``(policy.json, scenarios/)`` for a pack, or ValueError if there is none."""
    if name not in available():
        raise ValueError(f"unknown pack '{name}'. Available: {', '.join(available())}")
    return HERE / name / "policy.json", HERE / name / "scenarios"
