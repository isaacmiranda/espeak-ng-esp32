# SPDX-License-Identifier: GPL-3.0-or-later
"""FR-ASR-01..04, 06 on the host with a stand-in transcriber (no model needed): the report has the four
dimensions, names its inputs, is identical in two runs, and states the caveat; the setup refuses a model
with another hash. The real whisper.cpp run is the release job's."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/asr"))
import merge  # noqa: E402
import report  # noqa: E402


class Echo:
    """Hears the text of the item exactly, except that it drops every accent: a known, countable error."""

    def __init__(self, texts):
        self.by_wav, self.texts = {}, texts

    def transcribe(self, wav, lang):
        n = int(wav.stem.rsplit("-", 1)[1])
        text = self.texts[(wav.stem.rsplit("-", 2)[0], n)]
        import unicodedata

        return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


@pytest.fixture(scope="module")
def work():
    base = Path.home() / ".cache/espk/tmp"
    base.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(dir=base))
    yield d
    shutil.rmtree(d, ignore_errors=True)


def make(work, speeds=(140, 175, 220)):
    corp = {
        "pt-br": report.load_corpus(ROOT / "tests/corpus/listen/pt-br.tsv"),
        "en": report.load_corpus(ROOT / "tests/corpus/listen/en.tsv"),
    }
    corp = {
        k: [v[0], *v[200:203], *v[-3:]] if k == "pt-br" else v[:4] for k, v in corp.items()
    }  # words, sus, daily
    texts = {(lang, i): t for lang, items in corp.items() for i, (_a, _b, t) in enumerate(items)}
    out = work / "w"
    out.mkdir(exist_ok=True)
    rows = report.evaluate(Echo(texts), corp, speeds, out)
    return report.build_report(
        rows, report.pins(), "abc1234", {"xx": "the Whisper model does not support this language"}
    )


def test_metrics_normalise_and_count_errors():
    assert report.normalise("  Olá,  MUNDO! 14:30 ") == "olá mundo 14 30"
    assert report.cer_wer("casa", "casa") == (0, 4, 0, 1)
    assert report.cer_wer("a casa", "a caza") == (1, 5, 1, 2)
    assert report.cer_wer("ação", "acao")[0] == 2


def test_the_report_has_the_four_dimensions_and_names_its_inputs(work):
    rep = make(work)
    assert {"lang", "speed", "kind", "items", "cer", "wer"} <= set(rep["by_lang_speed_kind"][0])
    langs = {c["lang"] for c in rep["by_lang_speed_kind"]}
    assert langs == {"pt-br", "en"} and rep["speeds_ppm"] == [140, 175, 220]
    assert {c["kind"] for c in rep["by_lang_speed_kind"] if c["lang"] == "pt-br"} == {"words", "sus", "daily"}
    assert {c["condition"] for c in rep["pt_br_by_condition"]} == {"accent", "plain"}
    for k in ("whisper_cpp", "model", "model_sha256", "component_commit", "normalisation", "caveat"):
        assert rep[k], k
    assert re.fullmatch(r"[0-9a-f]{64}", rep["model_sha256"]) and rep["whisper_cpp"].startswith("v")
    assert all(c["cer"] is not None or c.get("reason") for c in rep["by_lang_speed_kind"])
    en = [c for c in rep["by_lang_speed_kind"] if c["lang"] == "en"]
    assert all(c["cer"] == 0 for c in en), "the stand-in hears English (no accents) exactly"
    accent = next(c for c in rep["pt_br_by_condition"] if c["condition"] == "accent")
    plain = next(c for c in rep["pt_br_by_condition"] if c["condition"] == "plain")
    assert accent["cer"] > 0 and plain["cer"] == 0, "accent errors show up only in the accented condition"


def test_two_runs_give_the_same_report_and_the_caveat_travels_with_the_numbers(work):
    a, b = make(work), make(work)
    ja = json.dumps(a, sort_keys=True, ensure_ascii=False)
    assert ja == json.dumps(b, sort_keys=True, ensure_ascii=False)
    md = report.markdown(a)
    assert report.CAVEAT in md and "inteligib" not in md.lower().replace("medida de inteligibilidade", "")
    assert a["caveat"] == report.CAVEAT


def test_a_language_the_model_does_not_support_is_listed_as_omitted(work):
    rep = make(work)
    assert rep["languages_omitted"] == {"xx": "the Whisper model does not support this language"}
    got = report.run(Echo({}), [], ["xx"], (175,), None, "c", work)
    assert "xx" in got["languages_omitted"]


def test_the_setup_refuses_a_model_with_another_hash(tmp_path):
    cache = tmp_path / "cache"
    pins = report.pins()
    src = cache / "whisper" / f"whisper.cpp-{pins['WHISPER_TAG']}"
    (src / "build/bin").mkdir(parents=True)
    exe = src / "build/bin/whisper-cli"
    exe.write_text("#!/bin/sh\n")
    exe.chmod(0o755)
    (cache / "whisper" / pins["MODEL_NAME"]).write_bytes(b"not the model")
    env = {"PATH": "/usr/bin:/bin", "ESPK_CACHE": str(cache)}
    p = subprocess.run([str(ROOT / "scripts/whisper-setup.sh")], env=env,
                       capture_output=True, text=True)  # fmt: skip
    assert p.returncode == 1 and "FATAL: sha256 of the model" in p.stderr
    assert not (cache / "whisper" / pins["MODEL_NAME"]).exists()


def test_whisper_runs_with_no_stdin_and_a_timeout_and_a_hang_fails_the_run(monkeypatch, tmp_path):
    """A silent hang must not hold a CI runner: the child gets DEVNULL and a deadline."""
    seen = {}

    def fake_run(argv, **kw):
        seen.update(kw)
        raise subprocess.TimeoutExpired(argv, kw["timeout"])

    monkeypatch.setattr(report.subprocess, "run", fake_run)
    w = report.Whisper(Path("whisper-cli"), Path("model.bin"), timeout=7)
    with pytest.raises(RuntimeError, match=r"exceeded 7 s on clip.wav"):
        w.transcribe(tmp_path / "clip.wav", "pt")
    assert seen["stdin"] is subprocess.DEVNULL and seen["timeout"] == 7
    assert report.Whisper(Path("a"), Path("b")).timeout == report.WHISPER_TIMEOUT_S


def test_progress_goes_to_stderr_with_count_elapsed_and_eta_and_does_not_change_the_report(work, capsys):
    clock = iter([0.0, 10.0, 20.0, 30.0, 40.0, 50.0])
    prog = report.Progress(4, clock=lambda: next(clock))
    prog.tick("pt-br@175 W001")
    prog.tick("pt-br@175 W002")
    err = capsys.readouterr().err
    assert "[asr] 1/4 pt-br@175 W001 elapsed=00:00:10 eta=00:00:30" in err
    assert "[asr] 2/4 pt-br@175 W002 elapsed=00:00:20 eta=00:00:20" in err
    with_progress = json.dumps(make(work), sort_keys=True, ensure_ascii=False)
    out = capsys.readouterr()
    assert out.out == "" and "transcriptions =" in out.err and "synthesising" in out.err
    assert with_progress == json.dumps(make(work), sort_keys=True, ensure_ascii=False)


def parts_of(work, commit="abc1234", n=3):
    """The report split as the release does it: one part per (language, speed, slice K/N)."""
    corp = {
        "pt-br": report.load_corpus(ROOT / "tests/corpus/listen/pt-br.tsv"),
        "en": report.load_corpus(ROOT / "tests/corpus/listen/en.tsv"),
    }
    corp = {k: [v[0], *v[200:203], *v[-3:]] if k == "pt-br" else v[:4] for k, v in corp.items()}
    out = work / "p"
    out.mkdir(exist_ok=True)
    parts = []
    for lang in corp:
        for speed in (140, 175, 220):
            for k in range(1, n + 1):
                items = report.slice_of(corp[lang], (k, n))
                texts = {(lang, i): t for i, (_a, _b, t) in enumerate(items)}
                part = report.build_report(
                    report.evaluate(Echo(texts), {lang: items}, (speed,), out), report.pins(), commit, {}
                )
                part["slice"] = [k, n]
                parts.append(part)
    return parts


def test_the_merged_report_is_the_one_a_single_run_writes(work):
    """FR-ASR-04 survives the split: parts in any order merge to the single run's report, byte for byte."""
    parts = parts_of(work)
    single = report.build_report(
        make(work)["items"], report.pins(), "abc1234", {}
    )  # the same corpus in one run
    merged = merge.merge(list(reversed(parts)), ["pt-br", "en"], [140, 175, 220])
    dump = lambda r: json.dumps(r, sort_keys=True, ensure_ascii=False, indent=1)  # noqa: E731
    assert dump(merged) == dump(single)
    assert merged["by_lang_speed_kind"] == single["by_lang_speed_kind"]


def test_the_merge_refuses_parts_that_disagree_or_do_not_cover_the_grid(work):
    parts = parts_of(work)
    langs, speeds = ["pt-br", "en"], [140, 175, 220]
    cell = lambda p: (p["items"][0]["lang"], p["items"][0]["speed"])  # noqa: E731
    with pytest.raises(ValueError, match="missing or unexpected"):
        merge.merge([p for p in parts if cell(p) != ("en", 220)], langs, speeds)
    with pytest.raises(ValueError, match="exactly once"):
        merge.merge(parts[:-1], langs, speeds)
    with pytest.raises(ValueError, match="exactly once"):
        merge.merge([*parts, parts[0]], langs, speeds)
    with pytest.raises(ValueError, match="exactly once"):
        merge.merge([p for p in parts if p is not parts[1]], langs, speeds)
    other = json.loads(json.dumps(parts[1]))
    other["component_commit"] = "other"
    with pytest.raises(ValueError, match="disagree on component_commit"):
        merge.merge([parts[0], other, *parts[2:]], langs, speeds)


def test_slices_are_contiguous_and_together_the_whole_corpus():
    items = list(range(280))
    for n in (1, 3, 4, 7):
        got = [x for k in range(1, n + 1) for x in report.slice_of(items, (k, n))]
        assert got == items
    assert report.slice_of(items, None) == items
    assert report.slice_of([1, 2, 3, 4, 5], (4, 4)) == [4, 5]


def test_the_report_separates_short_pt_br_words_from_long_ones(work):
    """FR-ASR-02: 'de' and 'em' (up to 2 characters) are a cell of their own, not read as the voice's."""
    assert report.word_length("de") == "short" and report.word_length("Em") == "short"
    assert report.word_length("casa") == "long"
    rep = make(work)
    cells = {(c["speed"], c["length"]): c for c in rep["pt_br_words_by_length"]}
    assert set(cells) <= {(s, ln) for s in (140, 175, 220) for ln in ("short", "long")}
    words = [r for r in rep["items"] if r["lang"] == "pt-br" and r["kind"] == "words"]
    assert sum(c["items"] for c in cells.values()) == len(words)
    assert "pt-BR words by length" in report.markdown(rep)
