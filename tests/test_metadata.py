from __future__ import annotations

import json
import runpy
import sys
import tomllib
from typing import TYPE_CHECKING

import pytest

from perisai_privasi import __version__
from perisai_privasi.inti.rujukan import RUJUKAN

if TYPE_CHECKING:
    from pathlib import Path


def test_versi_seragam(akar: Path) -> None:
    proyek = tomllib.loads((akar / "pyproject.toml").read_text("utf-8"))
    assert proyek["project"]["version"] == __version__
    cff = (akar / "CITATION.cff").read_text("utf-8")
    assert f"version: {__version__}\n" in cff
    meta = json.loads((akar / "codemeta.json").read_text("utf-8"))
    assert meta["version"] == __version__
    assert meta["license"] == [
        "https://spdx.org/licenses/Apache-2.0",
        "https://spdx.org/licenses/CC-BY-4.0",
    ]


def test_rujukan_doi_seragam_dengan_citation(akar: Path) -> None:
    cff = (akar / "CITATION.cff").read_text("utf-8").lower()
    meta = (akar / "codemeta.json").read_text("utf-8").lower()
    for r in RUJUKAN.values():
        assert r.doi.lower() in cff
        assert r.doi.lower() in meta


def test_python_m(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["perisai", "--versi"])
    with pytest.raises(SystemExit) as keluar:
        runpy.run_module("perisai_privasi", run_name="__main__")
    assert keluar.value.code == 0
    assert __version__ in capsys.readouterr().out
