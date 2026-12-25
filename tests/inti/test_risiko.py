from __future__ import annotations

import math

import polars as pl
import pytest

from perisai_privasi.inti.risiko import ukur

TABEL = pl.DataFrame(
    {
        "umur": ["20", "20", "20", "30", "30", "40"],
        "desa": ["A", "A", "A", "B", "B", "B"],
        "sakit": ["x", "y", "x", "z", "z", "x"],
    }
)


def test_ukuran_kelas_dan_risiko() -> None:
    r = ukur(TABEL, ["umur", "desa"], ["sakit"], k_acuan=2)
    assert r.jumlah_rekaman == 6
    assert r.jumlah_kelas == 3
    assert r.k_minimum == 1
    assert r.rekaman_unik == 1
    assert r.rekaman_di_bawah_k == 1
    assert r.risiko_maksimum == 1.0
    assert r.risiko_rata == pytest.approx(0.5)
    assert not r.memenuhi_k
    s = r.sensitif[0]
    assert s.l_minimum == 1
    assert s.kelas_homogen == 2
    assert s.l_entropi == pytest.approx(1.0)
    # Sebaran global: x 1/2, y 1/6, z 1/3. Kelas (30, B) hanya z: TV = (1/2 + 1/6 + 2/3) / 2.
    assert s.t_maksimum == pytest.approx((0.5 + 1 / 6 + 2 / 3) / 2)


def test_l_entropi_kelas_seimbang() -> None:
    df = pl.DataFrame({"q": ["a"] * 4, "s": ["x", "y", "z", "w"]})
    s = ukur(df, ["q"], ["s"]).sensitif[0]
    assert s.l_entropi == pytest.approx(4.0)
    assert s.t_maksimum == pytest.approx(0.0)
    assert math.isclose(ukur(df, ["q"], ["s"]).risiko_maksimum, 0.25)


def test_nilai_kosong_adalah_satu_nilai() -> None:
    df = pl.DataFrame({"q": [None, None, "a"]}, schema={"q": pl.String})
    r = ukur(df, ["q"], k_acuan=2)
    assert r.jumlah_kelas == 2
    assert r.k_minimum == 1


def test_tabel_kosong() -> None:
    r = ukur(TABEL.clear(), ["umur"], ["sakit"], k_acuan=3)
    assert r.jumlah_rekaman == 0
    assert not r.memenuhi_k
    assert r.sensitif == ()
