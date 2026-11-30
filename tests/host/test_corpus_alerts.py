# SPDX-License-Identifier: GPL-3.0-or-later
"""Short pt-BR alerts, the first practical use of the component (a proposal, not a requirement).

The list is static (size, ids, short, accented, no clinical vocabulary), and the host build of the component
says what R1 says on it, say by say (FR-REF-02), with a sane duration. The board speaks it when it is back.
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ref"))
import r1  # noqa: E402
import r3host  # noqa: E402

PATH = ROOT / "tests/corpus/alerts/pt-br.tsv"
RATE_HZ = 22050  # the engine's sample rate for these voices (espk_sample_rate())


def load():
    with open(PATH, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.reader(fh, delimiter="\t") if r and not r[0].startswith("#")]
    assert all(len(r) == 4 and r[2] == "-" for r in rows), "id, category, pair (-), text"
    return [dict(id=r[0], category=r[1], text=r[3]) for r in rows]


def test_the_alerts_are_short_distinct_and_accented():
    items = load()
    assert 25 <= len(items) <= 40
    assert len({i["id"] for i in items}) == len(items)
    assert len({i["text"] for i in items}) == len(items)
    assert all(len(i["text"]) <= 60 for i in items), "an alert is a short phrase"
    assert sum(any(c in "áàâãéêíóôõúç" for c in i["text"].lower()) for i in items) >= 15
    categories = {
        "battery",
        "connection",
        "temperature",
        "time",
        "number",
        "door",
        "system",
        "confirm",
        "error",
    }
    assert categories <= {i["category"] for i in items}
    banned = ("remédio", "medicamento", "fármaco", "dose", "comprimido")
    assert not [i["id"] for i in items if any(b in i["text"].lower() for b in banned)], (
        "no clinical vocabulary"
    )


def test_the_host_build_says_what_r1_says_on_the_alerts_with_a_sane_duration():
    items = load()
    script = "init en\nvoice pt-br\nrate 175\n" + "".join(f"say {i['text']}\n" for i in items)
    mine, ref = r3host.run(script), r1.run(script)
    assert len(mine) == len(ref) == len(items)
    pairs = enumerate(zip(mine, ref, strict=True))
    diffs = [items[k]["id"] for k, (a, b) in pairs if a["sha256"] != b["sha256"]]
    assert not diffs, f"differ from R1: {diffs}"
    for item, rec in zip(items, mine, strict=True):
        seconds = rec["samples"] / RATE_HZ
        assert 0.3 <= seconds <= 6.0, f"{item['id']} lasts {seconds:.2f} s: {item['text']}"
