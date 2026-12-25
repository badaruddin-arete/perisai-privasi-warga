from __future__ import annotations

import random
from fractions import Fraction
from typing import TYPE_CHECKING, Any

import pytest

from perisai_privasi.inti.agregat import hitung_sebenarnya, lindungi
from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.kebijakan import Kebijakan, baca_kebijakan

if TYPE_CHECKING:
    import polars as pl


def test_seluruh_sel_domain_dirilis(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    tabel, akuntan = lindungi(warga, kebijakan, random.Random(5))
    assert [t.nama for t in tabel] == ["bantuan-per-desa", "kondisi-kesehatan-per-desa"]
    assert len(tabel[0].sel) == 8 * 4
    assert len(tabel[1].sel) == 8 * 8
    assert akuntan.terpakai == Fraction(1)
    assert all(n >= 0 for t in tabel for _, n in t.sel)
    assert tabel[0].skala == 2
    assert tabel[0].margin_95 == 6
    df = tabel[0].ke_dataframe()
    assert df.columns == ["kode_wilayah", "jenis_bantuan", "jumlah"]
    assert df.height == 32


def test_derau_tidak_bias_dan_dekat_nilai_sebenarnya(
    warga: pl.DataFrame, kebijakan: Kebijakan
) -> None:
    nyata = hitung_sebenarnya(warga, kebijakan, kebijakan.tabel[0])
    assert sum(nyata.values()) == warga.height
    selisih: list[int] = []
    for benih in range(40):
        tabel, _ = lindungi(warga, kebijakan, random.Random(benih))
        selisih.extend(n - nyata[k] for k, n in tabel[0].sel)
    assert abs(sum(selisih) / len(selisih)) < 0.5
    di_dalam = sum(abs(s) <= 6 for s in selisih) / len(selisih)
    assert di_dalam >= 0.93


def test_sel_kosong_tetap_ada(isi_kebijakan: dict[str, Any], warga: pl.DataFrame) -> None:
    isi_kebijakan["kolom"]["jenis_bantuan"]["domain"].append("Program baru")
    kb = baca_kebijakan(isi_kebijakan)
    nyata = hitung_sebenarnya(warga, kb, kb.tabel[0])
    assert nyata[("99.01.01.2001", "Program baru")] == 0


def test_nilai_di_luar_domain_ditolak(isi_kebijakan: dict[str, Any], warga: pl.DataFrame) -> None:
    isi_kebijakan["kolom"]["jenis_bantuan"]["domain"] = ["Bantuan pangan"]
    kb = baca_kebijakan(isi_kebijakan)
    with pytest.raises(GalatData, match="di luar domain"):
        lindungi(warga, kb, random.Random(0))


def test_tanpa_bagian_privasi_diferensial(
    isi_kebijakan: dict[str, Any], warga: pl.DataFrame
) -> None:
    del isi_kebijakan["privasi_diferensial"]
    with pytest.raises(GalatData, match="privasi_diferensial"):
        lindungi(warga, baca_kebijakan(isi_kebijakan), random.Random(0))
