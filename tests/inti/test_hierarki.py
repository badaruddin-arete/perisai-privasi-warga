from __future__ import annotations

import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.hierarki import (
    KOSONG,
    PUNCAK,
    Hierarki,
    HierarkiInterval,
    HierarkiKategori,
    HierarkiSegmen,
    HierarkiTanggal,
    HierarkiTekan,
    nilai_hierarki,
)

INTERVAL = HierarkiInterval(lebar=(5, 10, 20))
TANGGAL = HierarkiTanggal()
SEGMEN = HierarkiSegmen(simpan=(3, 2))
KATEGORI = HierarkiKategori(
    tingkat=(
        {"Petani": "Pertanian", "Nelayan": "Pertanian", "Guru": "Jasa"},
        {"Pertanian": "Bekerja", "Jasa": "Bekerja"},
    )
)


def test_interval_berjangkar_pada_minimum() -> None:
    assert nilai_hierarki(INTERVAL, ["37", "40", "0"], 1) == ["35-39", "40-44", "0-4"]
    assert nilai_hierarki(INTERVAL, ["37"], 2) == ["30-39"]
    assert nilai_hierarki(INTERVAL, ["37"], 3) == ["20-39"]
    assert nilai_hierarki(INTERVAL, ["37"], 4) == [PUNCAK]
    berjangkar = HierarkiInterval(lebar=(2, 4), minimum=1)
    assert nilai_hierarki(berjangkar, ["1", "2", "3", "5", "9"], 2) == [
        "1-4",
        "1-4",
        "1-4",
        "5-8",
        "9-12",
    ]


def test_tanggal_bertingkat() -> None:
    assert [nilai_hierarki(TANGGAL, ["1987-04-21"], h)[0] for h in range(5)] == [
        "1987-04-21",
        "1987-04",
        "1987",
        "1980-1989",
        PUNCAK,
    ]


def test_segmen_kode_wilayah() -> None:
    assert [nilai_hierarki(SEGMEN, ["99.01.03.2004"], h)[0] for h in range(4)] == [
        "99.01.03.2004",
        "99.01.03",
        "99.01",
        PUNCAK,
    ]


def test_kategori_dan_tekan() -> None:
    assert nilai_hierarki(KATEGORI, ["Nelayan", "Guru"], 1) == ["Pertanian", "Jasa"]
    assert nilai_hierarki(KATEGORI, ["Nelayan", "Guru"], 2) == ["Bekerja", "Bekerja"]
    assert nilai_hierarki(HierarkiTekan(), ["L", "P"], 0) == ["L", "P"]
    assert nilai_hierarki(HierarkiTekan(), ["L", "P"], 1) == [PUNCAK, PUNCAK]


@pytest.mark.parametrize("hierarki", [INTERVAL, TANGGAL, SEGMEN, KATEGORI, HierarkiTekan()])
def test_nilai_kosong_menjadi_label_kosong(hierarki: Hierarki) -> None:
    df = pl.DataFrame({"x": [None]}, schema={"x": pl.String})
    for h in range(hierarki.tinggi):
        assert df.select(hierarki.ekspresi("x", h)).item() == KOSONG
    assert df.select(hierarki.ekspresi("x", hierarki.tinggi)).item() == PUNCAK


@pytest.mark.parametrize(
    ("hierarki", "nilai", "salah"),
    [
        (INTERVAL, ["12", "abc", "-3", "4.5"], ["abc", "-3", "4.5"]),
        (
            TANGGAL,
            ["2001-02-30", "2001-1-2", "kemarin", "2001-02-03"],
            ["2001-02-30", "2001-1-2", "kemarin"],
        ),
        (SEGMEN, ["99.01", "99.01.02.2001", "99..02.2001"], ["99.01", "99..02.2001"]),
        (KATEGORI, ["Petani", "Pilot"], ["Pilot"]),
    ],
)
def test_validasi_menunjuk_contoh_nilai_salah(
    hierarki: Hierarki, nilai: list[str], salah: list[str]
) -> None:
    assert hierarki.masalah(pl.Series(nilai)) == salah
    with pytest.raises(GalatData, match="tidak sesuai hierarki"):
        hierarki.validasi("x", pl.Series(nilai))


def test_tingkat_di_luar_rentang() -> None:
    with pytest.raises(ValueError, match="di luar rentang"):
        INTERVAL.ekspresi("x", 5)


def _pohon(hierarki: Hierarki, nilai: list[str]) -> None:
    """Label tingkat h+1 harus fungsi dari label tingkat h."""
    df = pl.DataFrame({"x": nilai}, schema={"x": pl.String})
    label = df.select([hierarki.ekspresi("x", h).alias(str(h)) for h in range(hierarki.tinggi + 1)])
    for h in range(hierarki.tinggi):
        induk = label.group_by(str(h)).agg(pl.col(str(h + 1)).n_unique().alias("n"))
        assert induk.get_column("n").max() == 1


@given(st.lists(st.integers(min_value=0, max_value=120).map(str), min_size=1, max_size=60))
def test_sifat_pohon_interval(nilai: list[str]) -> None:
    _pohon(INTERVAL, nilai)


@given(
    st.lists(
        st.dates().map(lambda d: d.isoformat()).filter(lambda s: len(s) == 10),
        min_size=1,
        max_size=60,
    )
)
def test_sifat_pohon_tanggal(nilai: list[str]) -> None:
    _pohon(TANGGAL, nilai)


@given(
    st.lists(
        st.tuples(*(st.sampled_from(["01", "02", "11"]) for _ in range(4))).map(".".join),
        min_size=1,
        max_size=60,
    )
)
def test_sifat_pohon_segmen(nilai: list[str]) -> None:
    _pohon(SEGMEN, nilai)


def test_uraian_tingkat_tanpa_nilai_data() -> None:
    assert [TANGGAL.uraian(i) for i in range(5)] == [
        "nilai asli",
        "bulan dan tahun",
        "tahun",
        "dasawarsa",
        "disembunyikan",
    ]
    assert INTERVAL.uraian(2) == "interval selebar 10"
    assert SEGMEN.uraian(1) == "3 segmen awal"
    assert KATEGORI.uraian(1) == "kelompok tingkat 1"
    assert HierarkiTekan().uraian(1) == "disembunyikan"
    with pytest.raises(ValueError, match="di luar rentang"):
        TANGGAL.uraian(5)


class _HierarkiPolos(HierarkiTekan):
    """Hierarki tiga tingkat tanpa nama tingkat sendiri."""

    @property
    def tinggi(self) -> int:
        return 2


def test_uraian_bawaan() -> None:
    assert _HierarkiPolos().uraian(1) == "tingkat 1"
