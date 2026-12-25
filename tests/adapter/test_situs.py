from __future__ import annotations

import random
from typing import TYPE_CHECKING

from perisai_privasi.adapter import keluaran, situs
from perisai_privasi.inti.agregat import lindungi
from perisai_privasi.inti.kisi import anonimkan
from perisai_privasi.inti.pemindai import pindai

if TYPE_CHECKING:
    import polars as pl

    from perisai_privasi.inti.kebijakan import Kebijakan


def test_halaman_aman_dan_lengkap(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    hasil = anonimkan(warga, kebijakan)
    anonim = keluaran.ringkas_anonimisasi(kebijakan, "x.csv", pindai(warga, kebijakan), hasil)
    anonim["kolom"][0]["nama"] = "<script>alert(1)</script>"
    tabel, akuntan = lindungi(warga, kebijakan, random.Random(1))
    agr = keluaran.ringkas_agregat(kebijakan, "x.csv", tabel, akuntan, benih=1)
    agr["tabel"][1]["kelompok"].append("ekstra")
    for sel in agr["tabel"][1]["sel"]:
        sel["kunci"].append("<b>")
    html = situs.susun_halaman(anonim, agr, hasil.simpul, hasil.rilis)
    assert "<script" not in html
    assert "&lt;script&gt;" in html
    assert "&lt;b&gt;" in html
    assert situs.CSP in html
    assert 'style="' not in html
    assert html.count("<circle") == len(hasil.simpul)
    assert "http://" not in html.replace("http://www.w3.org/2000/svg", "")
    assert "<script" not in html.lower()
    assert "Generalisasi terpilih" in html
    assert f"diambil merata dari {keluaran.angka(hasil.rilis.height)}" in html


def test_cuplikan_merata_dan_tabel_kecil(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    rilis = anonimkan(warga, kebijakan).rilis
    html = situs._cuplikan(rilis, baris=4)
    assert html.count("<tr>") == 5
    assert "4 baris diambil merata" in html
    kecil = situs._cuplikan(rilis.head(2), baris=8)
    assert "2 baris diambil merata dari 2 rekaman" in kecil
