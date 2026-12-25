from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

import pytest

from perisai_privasi.adapter import keluaran, laporan
from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.kisi import anonimkan
from perisai_privasi.inti.pemindai import pindai

if TYPE_CHECKING:
    import polars as pl

    from perisai_privasi.inti.kebijakan import Kebijakan

HARI = dt.date(2026, 12, 20)


def _ringkasan(warga: pl.DataFrame, kebijakan: Kebijakan) -> keluaran.Ringkasan:
    return keluaran.ringkas_anonimisasi(
        kebijakan, "contoh.csv", pindai(warga, kebijakan), anonimkan(warga, kebijakan)
    )


def test_pdf_deterministik(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    r = _ringkasan(warga, kebijakan)
    pdf = laporan.susun(r, HARI)
    assert pdf.startswith(b"%PDF-")
    assert pdf == laporan.susun(r, HARI)
    assert laporan.susun(r, HARI, "png").startswith(b"\x89PNG")


def test_teks_masukan_tidak_dijalankan_sebagai_typst(
    warga: pl.DataFrame, kebijakan: Kebijakan
) -> None:
    r = _ringkasan(warga, kebijakan)
    r["judul"] = '#panic("bocor") ] #set page(fill: red) $x$ <a> \\'
    r["sumber"] = "`#panic()`"
    r["temuan"] = [{"kolom": "#x", "keparahan": "galat", "pesan": "#panic(1)"}]
    assert laporan.susun(r, HARI).startswith(b"%PDF-")


def test_hanya_untuk_anonimisasi() -> None:
    with pytest.raises(GalatData, match="hanya tersedia"):
        laporan.susun({"jenis": "agregat"}, HARI)


def test_tanggal_indonesia() -> None:
    assert laporan.tanggal_indonesia(dt.date(2026, 8, 17)) == "17 Agustus 2026"
