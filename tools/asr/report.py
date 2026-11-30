# SPDX-License-Identifier: GPL-3.0-or-later
"""CER and WER of the synthesised listening corpus, transcribed by the pinned whisper.cpp (FSD section 9).

    report.py --out report.json [--md report.md] [--langs pt-br,en] [--speeds 140,175,220] [--limit N]
              [--slice K/N] [--auto-langs de,es,fr] [--commit <sha>]

`--slice K/N` keeps the K-th of N contiguous parts of each corpus (after --limit): the release runs each
(language, speed) in N small jobs, and merge.py joins them into the report of a single run.

The corpus is synthesised on the host (R1-equal PCM), written as WAV, transcribed, normalised and compared
with the reference text. The report is deterministic: no date, no path, keys sorted, rows in corpus order
(FR-ASR-04). It names the whisper.cpp tag, the model hash, the component commit and the normalisation
(FR-ASR-03), and every number travels with the caveat of FR-ASR-05.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/listening"))
sys.path.insert(0, str(ROOT / "tools/corpus"))

# A hung child must fail the run, not hold a runner for hours. One clip lasts seconds, so ten minutes is
# generous; the setup compiles whisper.cpp and fetches the model once.
WHISPER_TIMEOUT_S = 600
SETUP_TIMEOUT_S = 3600

CAVEAT = "estimativa por reconhecimento automático; não é medida de inteligibilidade com ouvintes"
NORMALISATION = (
    "Unicode NFC; minúsculas; pontuação removida (exceto dígitos); acentos mantidos; "
    "espaços colapsados; CER sobre os caracteres sem espaços, WER sobre as palavras"
)
SPEEDS = (140, 175, 220)
# eSpeak voice -> Whisper language code (the languages of the image that the model supports)
WHISPER_LANG = {
    "pt-br": "pt", "en": "en", "de": "de", "es": "es", "fr": "fr", "it": "it", "nl": "nl", "pl": "pl",
    "ru": "ru", "tr": "tr", "sv": "sv", "da": "da", "fi": "fi", "cs": "cs", "el": "el", "hu": "hu",
}  # fmt: skip
SHORT_WORD_MAX = 2  # characters: "de", "em", "do", ... the model cannot transcribe them alone (FR-ASR-02)
ACCENT = re.compile(r"[áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ]")


def normalise(text: str) -> str:
    t = unicodedata.normalize("NFC", text).lower()
    t = "".join(c if (c.isalnum() or c.isspace()) else " " for c in t)
    return " ".join(t.split())


def edit_distance(a, b) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def cer_wer(reference: str, hypothesis: str) -> tuple[int, int, int, int]:
    """(char errors, char count, word errors, word count) of the normalised texts."""
    r, h = normalise(reference), normalise(hypothesis)
    rc, hc = r.replace(" ", ""), h.replace(" ", "")
    return edit_distance(rc, hc), len(rc), edit_distance(r.split(), h.split()), len(r.split())


def kind_of(row: list[str]) -> str:
    return {"word": "words", "daily": "daily"}.get(row[1], "sus" if row[1].startswith("sus-") else row[1])


def load_corpus(path: Path) -> list[tuple[str, str, str]]:
    rows = [ln.split("\t") for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln[0] == "#"]
    return [(r[0], kind_of(r), r[2]) for r in rows]


class Whisper:
    """The pinned whisper.cpp CLI: greedy decoding, no temperature fallback, fixed threads."""

    def __init__(self, binary: Path, model: Path, timeout: float = WHISPER_TIMEOUT_S):
        self.binary, self.model, self.timeout = binary, model, timeout

    def transcribe(self, wav: Path, lang: str) -> str:
        try:
            p = subprocess.run(
                ["nice", "-n", "15", "ionice", "-c", "2", "-n", "7", str(self.binary), "-m", str(self.model),
                 "-l", lang, "-t", "2", "-bo", "1", "-bs", "1", "-tp", "0.0", "-nt", "-np", "-f", str(wav)],
                capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL, timeout=self.timeout,
            )  # fmt: skip
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"whisper-cli exceeded {self.timeout:g} s on {wav.name}") from None
        return " ".join(p.stdout.split())


class Progress:
    """`done/total`, elapsed and ETA on stderr, flushed: a long run is never silent (the report is a file)."""

    def __init__(self, total: int, stream=None, clock=time.monotonic):
        self.total, self.done, self.stream, self.clock = total, 0, stream or sys.stderr, clock
        self.start = clock()

    @staticmethod
    def _hms(seconds: float) -> str:
        s = int(seconds)
        return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"

    def note(self, text: str) -> None:
        print(f"[asr] {text}", file=self.stream, flush=True)

    def tick(self, label: str) -> None:
        self.done += 1
        elapsed = self.clock() - self.start
        eta = elapsed / self.done * (self.total - self.done)
        self.note(f"{self.done}/{self.total} {label} elapsed={self._hms(elapsed)} eta={self._hms(eta)}")


def synth(voice: str, speed: int, texts: list[str], directory: Path) -> list[Path]:
    import samples

    out = []
    for n, pcm in enumerate(samples.host_pcm(voice, speed, texts)):
        path = directory / f"{voice}-{speed}-{n:04d}.wav"
        samples.write_wav(path, pcm)
        out.append(path)
    return out


def rate(errors: int, total: int) -> float | None:
    return round(errors / total, 4) if total else None


def summarise(rows: list[dict], keys: tuple[str, ...]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r)
    out = []
    for key in sorted(groups, key=lambda k: tuple(str(x) for x in k)):
        g = groups[key]
        ce, cn = sum(r["char_errors"] for r in g), sum(r["chars"] for r in g)
        we, wn = sum(r["word_errors"] for r in g), sum(r["words"] for r in g)
        cell = dict(zip(keys, key, strict=True))
        cell.update(items=len(g), cer=rate(ce, cn), wer=rate(we, wn))
        if cn == 0:
            cell["reason"] = "reference without characters"
        out.append(cell)
    return out


def evaluate(
    transcriber,
    corpora: dict[str, list[tuple[str, str, str]]],
    speeds,
    work: Path,
    progress: Progress | None = None,
) -> list[dict]:
    rows = []
    progress = progress or Progress(sum(len(i) for i in corpora.values()) * len(speeds))
    progress.note(
        f"{progress.total} transcriptions = "
        + " + ".join(f"{k} {len(v)}" for k, v in corpora.items())
        + f" items x {len(speeds)} speeds"
    )
    for lang, items in corpora.items():
        code = WHISPER_LANG[lang]
        for speed in speeds:
            progress.note(f"synthesising {lang}@{speed} ({len(items)} items)")
            wavs = synth(lang, speed, [t for _i, _k, t in items], work)
            for (item_id, kind, text), wav in zip(items, wavs, strict=True):
                hyp = transcriber.transcribe(wav, code)
                progress.tick(f"{lang}@{speed} {item_id}")
                ce, cn, we, wn = cer_wer(text, hyp)
                rows.append(
                    {"lang": lang, "speed": speed, "kind": kind,
                     "condition": "accent" if ACCENT.search(text) else "plain",
                     "id": item_id, "reference": text, "hypothesis": hyp,
                     "char_errors": ce, "chars": cn, "word_errors": we, "words": wn}
                )  # fmt: skip
    return rows


def word_length(reference: str) -> str:
    return "short" if len(normalise(reference).replace(" ", "")) <= SHORT_WORD_MAX else "long"


def build_report(rows: list[dict], pins: dict[str, str], commit: str, omitted: dict[str, str]) -> dict:
    pt = [r for r in rows if r["lang"] == "pt-br" and r["kind"] != "auto"]
    words = [{**r, "length": word_length(r["reference"])} for r in pt if r["kind"] == "words"]
    return {
        "caveat": CAVEAT,
        "whisper_cpp": pins["WHISPER_TAG"],
        "model": pins["MODEL_NAME"],
        "model_sha256": pins["MODEL_SHA256"],
        "component_commit": commit,
        "normalisation": NORMALISATION,
        "speeds_ppm": sorted({r["speed"] for r in rows}),
        "by_lang_speed_kind": summarise(rows, ("lang", "speed", "kind")),
        "pt_br_by_condition": summarise(pt, ("speed", "condition")),
        "pt_br_words_by_length": summarise(words, ("speed", "length")),
        "languages_omitted": omitted,
        "items": rows,
    }


def markdown(rep: dict) -> str:
    head = ["# ASR estimate (CER/WER)", "", f"> {rep['caveat']}", "",
            f"whisper.cpp `{rep['whisper_cpp']}`, model `{rep['model']}` (sha256 `{rep['model_sha256']}`), "
            f"component `{rep['component_commit']}`.", "", f"Normalisation: {rep['normalisation']}.", "",
            "| language | ppm | corpus | items | CER | WER |", "|---|---|---|---|---|---|"]  # fmt: skip
    for c in rep["by_lang_speed_kind"]:
        head.append(f"| {c['lang']} | {c['speed']} | {c['kind']} | {c['items']} | {c['cer']} | {c['wer']} |")
    head += [
        "",
        "pt-BR by condition:",
        "",
        "| ppm | condition | items | CER | WER |",
        "|---|---|---|---|---|",
    ]
    for c in rep["pt_br_by_condition"]:
        head.append(f"| {c['speed']} | {c['condition']} | {c['items']} | {c['cer']} | {c['wer']} |")
    head += [
        "",
        f"pt-BR words by length (short: up to {SHORT_WORD_MAX} characters):",
        "",
        "| ppm | length | items | CER | WER |",
        "|---|---|---|---|---|",
    ]
    for c in rep["pt_br_words_by_length"]:
        head.append(f"| {c['speed']} | {c['length']} | {c['items']} | {c['cer']} | {c['wer']} |")
    for lang, why in rep["languages_omitted"].items():
        head.append(f"\nomitted: {lang}: {why}")
    return "\n".join(head) + "\n"


def pins() -> dict[str, str]:
    out = {}
    for ln in (ROOT / "tools/asr/pins.env").read_text().splitlines():
        if "=" in ln and not ln.startswith("#"):
            k, v = ln.split("=", 1)
            out[k] = v
    return out


def auto_items() -> list[tuple[str, str, str]]:
    import auto_corpus

    return [(f"A{n:02d}", "auto", t) for n, t in enumerate(auto_corpus.ITEMS, 1)]


def slice_of(items: list, part: tuple[int, int] | None) -> list:
    """The K-th of N contiguous parts (1-based); the parts together are the whole list, in order."""
    if part is None:
        return items
    k, n = part
    return items[(k - 1) * len(items) // n : k * len(items) // n]


def run(
    transcriber, langs, auto_langs, speeds, limit, commit, work: Path, part: tuple[int, int] | None = None
) -> dict:
    corpora = {}
    for lang in langs:
        items = load_corpus(ROOT / f"tests/corpus/listen/{lang}.tsv")
        corpora[lang] = slice_of(items[:limit] if limit else items, part)
    omitted = {}
    for lang in auto_langs:
        if lang in WHISPER_LANG:
            corpora[lang] = slice_of(auto_items(), part)
        else:
            omitted[lang] = "the Whisper model does not support this language"
    return build_report(evaluate(transcriber, corpora, speeds, work), pins(), commit, omitted)


def write(rep: dict, out: Path, md: Path | None) -> None:
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if md:
        md.write_text(markdown(rep), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--langs", default="pt-br,en")
    ap.add_argument("--auto-langs", default="")
    ap.add_argument("--speeds", default=",".join(map(str, SPEEDS)))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--slice", help="K/N: the K-th of N contiguous parts of each corpus")
    ap.add_argument("--commit", default="unknown")
    a = ap.parse_args(argv)
    part = None
    if a.slice:
        k, _, n = a.slice.partition("/")
        if not (k.isdigit() and n.isdigit() and 1 <= int(k) <= int(n)):
            ap.error("--slice is K/N with 1 <= K <= N")
        part = (int(k), int(n))
    try:
        setup = subprocess.run(
            [str(ROOT / "scripts/whisper-setup.sh")],
            capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=SETUP_TIMEOUT_S,
        )  # fmt: skip
    except subprocess.TimeoutExpired:
        sys.exit(f"FATAL: scripts/whisper-setup.sh exceeded {SETUP_TIMEOUT_S} s")
    if setup.returncode:
        sys.exit(setup.stderr)
    binary, model = (Path(x) for x in setup.stdout.split())
    with tempfile.TemporaryDirectory(dir=model.parent) as tmp:
        rep = run(
            Whisper(binary, model), [x for x in a.langs.split(",") if x],
            [x for x in a.auto_langs.split(",") if x],
            [int(s) for s in a.speeds.split(",")], a.limit, a.commit, Path(tmp), part,
        )  # fmt: skip
    if part:
        rep["slice"] = list(part)  # only in a part: the merged report is the single run's
    write(rep, a.out, a.md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
