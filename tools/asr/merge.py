# SPDX-License-Identifier: GPL-3.0-or-later
"""Joins the partial ASR reports of the parallel jobs into the one report of the release (FSD FR-ASR-01..04).

    merge.py --out report.json [--md report.md] [--langs pt-br,en] [--speeds 140,175,220] part.json ...

Each part is a report.py run for one language and one speed. The merged report is the one a single run over
the same corpus would have written (same rows in the same order, same summaries): that is what keeps FR-ASR-04
(deterministic) true when the work is split. Parts that disagree on whisper.cpp, model, commit, normalisation
or caveat are refused, and so is a missing or repeated (language, speed) pair.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report

SAME = ("caveat", "whisper_cpp", "model", "model_sha256", "component_commit", "normalisation")


def merge(parts: list[dict], langs: list[str], speeds: list[int]) -> dict:
    for key in SAME:
        values = {p[key] for p in parts}
        if len(values) != 1:
            raise ValueError(f"the parts disagree on {key}: {sorted(map(str, values))}")
    seen = [(r["lang"], r["speed"]) for p in parts for r in p["items"]]
    cells = sorted(set(seen))
    wanted = [(lang, s) for lang in langs for s in speeds]
    if cells != sorted(wanted):
        raise ValueError(
            f"missing or unexpected (language, speed) pairs: have {cells}, want {sorted(wanted)}"
        )
    for cell in wanted:
        owners = [i for i, p in enumerate(parts) if any((r["lang"], r["speed"]) == cell for r in p["items"])]
        if len(owners) != 1:
            raise ValueError(f"{cell} is in {len(owners)} parts, expected one")
    # the order of a single run: language, then speed, then the corpus order inside the part
    rows = [r for p in parts for r in p["items"]]
    rows.sort(key=lambda r: (langs.index(r["lang"]), speeds.index(r["speed"])))
    omitted: dict[str, str] = {}
    for p in parts:
        omitted.update(p["languages_omitted"])
    first = parts[0]
    pins = {
        "WHISPER_TAG": first["whisper_cpp"],
        "MODEL_NAME": first["model"],
        "MODEL_SHA256": first["model_sha256"],
    }
    return report.build_report(rows, pins, first["component_commit"], omitted)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("parts", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--langs", default="pt-br,en")
    ap.add_argument("--speeds", default=",".join(map(str, report.SPEEDS)))
    a = ap.parse_args(argv)
    parts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(a.parts)]
    try:
        rep = merge(parts, [x for x in a.langs.split(",") if x], [int(s) for s in a.speeds.split(",")])
    except ValueError as e:
        sys.exit(f"FATAL: {e}")
    report.write(rep, a.out, a.md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
