from __future__ import annotations

import json
import random
from typing import TYPE_CHECKING

from rich.console import Console

from perisai_privasi.adapter import keluaran
from perisai_privasi.inti.agregat import lindungi
from perisai_privasi.inti.kisi import anonimkan
from perisai_privasi.inti.pemindai import pindai
from perisai_privasi.inti.risiko import ukur

if TYPE_CHECKING:
    import polars as pl

    from perisai_privasi.inti.kebijakan import Kebijakan


def test_format_angka_indonesia() -> None:
    assert keluaran.persen(0.0434) == "4,3%"
    assert keluaran.persen(0.05, 0) == "5%"
    assert keluaran.persen(0.2) == "20%"
    assert keluaran.persen(1.0) == "100%"
    assert keluaran.persen(43 / 2000) == "2,2%"
    assert keluaran.desimal(0.68512) == "0,685"
    assert keluaran.desimal(0.6855) == "0,686"
    assert keluaran.angka(7) == "7"
    assert keluaran.angka(2000) == "2.000"
    assert keluaran.angka(1234567) == "1.234.567"


def test_ringkasan_konsisten_di_semua_format(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    hasil = anonimkan(warga, kebijakan)
    r = keluaran.ringkas_anonimisasi(kebijakan, "a|b.csv", pindai(warga, kebijakan), hasil)
    data = json.loads(keluaran.ke_json(r))
    assert data["terpilih"]["tersupresi"] == hasil.terpilih.tersupresi
    assert data["rekaman_dirilis"] == hasil.rilis.height
    assert [k["nama"] for k in data["kolom"]][:4] == ["nik", "nama", "nomor_hp", "alamat"]
    md = keluaran.ke_markdown(r)
    assert "`a\\|b.csv`" in md
    assert f"{hasil.terpilih.tersupresi} rekaman disupresi" in md
    tanggal = next(k for k in data["kolom"] if k["nama"] == "tanggal_lahir")
    assert keluaran.generalisasi(tanggal) in md
    konsol = Console(record=True, width=120)
    keluaran.cetak_ringkasan(konsol, r)
    assert "kehilangan informasi" in konsol.export_text()


def test_ringkasan_pemeriksaan_dan_agregat(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    temuan = pindai(warga, kebijakan)
    risiko = ukur(warga, kebijakan.kuasi, kebijakan.sensitif, kebijakan.syarat.k)
    r = keluaran.ringkas_pemeriksaan(kebijakan, "x.csv", temuan, risiko)
    assert "Risiko data apa adanya" in keluaran.ke_markdown(r)
    tabel, akuntan = lindungi(warga, kebijakan, random.Random(1))
    a = keluaran.ringkas_agregat(kebijakan, "x.csv", tabel, akuntan, benih=1)
    md = keluaran.ke_markdown(a)
    assert "bukan untuk rilis" in md
    assert a["anggaran"] == {"epsilon_total": "1", "epsilon_terpakai": "1"}
    assert a["tabel"][0]["epsilon"] == "1/2"
    konsol = Console(record=True, width=120)
    keluaran.cetak_ringkasan(konsol, a)
    assert "bukan untuk rilis" in konsol.export_text()
