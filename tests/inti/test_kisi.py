from __future__ import annotations

from fractions import Fraction

import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from bantu import kebijakan_kecil
from perisai_privasi.inti import kisi
from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.kebijakan import Kebijakan, baca_kebijakan
from perisai_privasi.inti.kisi import anonimkan, evaluasi_simpul, semua_simpul, siapkan_label
from perisai_privasi.inti.risiko import ukur


def test_anonimisasi_contoh_memenuhi_syarat(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    hasil = anonimkan(warga, kebijakan)
    rilis = hasil.rilis
    assert hasil.terpilih.layak
    assert not set(kebijakan.identitas) & set(rilis.columns)
    assert rilis.height == warga.height - hasil.terpilih.tersupresi
    assert hasil.terpilih.tersupresi <= kebijakan.syarat.batas_supresi * warga.height
    risiko = ukur(rilis, kebijakan.kuasi, kebijakan.sensitif, kebijakan.syarat.k)
    assert risiko.memenuhi_k
    assert risiko.sensitif[0].l_minimum >= 3
    akhir = hasil.risiko_akhir
    assert (akhir.jumlah_kelas, akhir.k_minimum, akhir.rekaman_unik) == (
        risiko.jumlah_kelas,
        risiko.k_minimum,
        risiko.rekaman_unik,
    )
    assert akhir.sensitif[0].t_maksimum == pytest.approx(risiko.sensitif[0].t_maksimum)
    assert hasil.risiko_awal.rekaman_unik > hasil.risiko_akhir.rekaman_unik
    assert rilis.equals(rilis.sort(rilis.columns))
    assert len(hasil.simpul) == 5 * 2 * 3 * 4 * 4


def test_simpul_terpilih_optimum(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    hasil = anonimkan(warga, kebijakan)
    layak = [e for e in hasil.simpul if e.layak]
    assert hasil.terpilih.kehilangan == min(e.kehilangan for e in layak)
    assert all(
        (e.kehilangan, e.daya_beda) >= (hasil.terpilih.kehilangan, hasil.terpilih.daya_beda)
        for e in layak
    )


def test_semua_simpul_urut() -> None:
    simpul = semua_simpul((1, 2))
    assert simpul == [(0, 0), (0, 1), (1, 0), (0, 2), (1, 1), (1, 2)]


def test_bobot_menggeser_pilihan() -> None:
    data = pl.DataFrame(
        {
            "a": ["1", "1", "2", "2", "3", "3", "4", "4"],
            "b": ["x", "y", "x", "y", "x", "y", "x", "y"],
        }
    )

    def kb(bobot_a: int) -> Kebijakan:
        return baca_kebijakan(
            {
                "judul": "uji",
                "syarat": {"k": 2},
                "kolom": {
                    "a": {"peran": "kuasi", "hierarki": {"jenis": "tekan"}, "bobot": bobot_a},
                    "b": {"peran": "kuasi", "hierarki": {"jenis": "tekan"}},
                },
            }
        )

    assert anonimkan(data, kb(1)).terpilih.tingkat in {(0, 1), (1, 0)}
    assert anonimkan(data, kb(5)).terpilih.tingkat == (0, 1)
    assert anonimkan(data, kb(5)).terpilih.kehilangan == Fraction(1, 6)


def test_tidak_ada_simpul_layak() -> None:
    kb = kebijakan_kecil(k=3, l=3)
    data = pl.DataFrame(
        {
            "nama": ["a", "b"],
            "umur": ["20", "21"],
            "kelamin": ["L", "L"],
            "desa": ["A.1", "A.1"],
            "sakit": ["x", "x"],
        }
    )
    with pytest.raises(GalatData, match="tidak ada generalisasi yang memenuhi k=3 dan l=3"):
        anonimkan(data, kb)


def test_data_kosong_dan_kisi_terlalu_besar(monkeypatch: pytest.MonkeyPatch) -> None:
    kb = kebijakan_kecil()
    kosong = pl.DataFrame(
        schema=dict.fromkeys(["nama", "umur", "kelamin", "desa", "sakit"], pl.String)
    )
    with pytest.raises(GalatData, match="data kosong"):
        anonimkan(kosong, kb)
    monkeypatch.setattr(kisi, "SIMPUL_MAKS", 3)
    data = pl.DataFrame(
        {"nama": ["a"], "umur": ["1"], "kelamin": ["L"], "desa": ["A.1"], "sakit": ["x"]}
    )
    with pytest.raises(GalatData, match="24 simpul"):
        anonimkan(data, kb)


def test_nilai_hierarki_salah_ditolak() -> None:
    data = pl.DataFrame(
        {"nama": ["a"], "umur": ["dua"], "kelamin": ["L"], "desa": ["A.1"], "sakit": ["x"]}
    )
    with pytest.raises(GalatData, match="kolom 'umur'"):
        anonimkan(data, kebijakan_kecil())


BARIS = st.tuples(
    st.integers(min_value=0, max_value=40).map(str),
    st.sampled_from(["L", "P"]),
    st.sampled_from(["A.1", "A.2", "B.1"]),
    st.sampled_from(["x", "y", "z"]),
)


def _tabel(baris: list[tuple[str, str, str, str]]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "nama": [f"n{i}" for i in range(len(baris))],
            "umur": [b[0] for b in baris],
            "kelamin": [b[1] for b in baris],
            "desa": [b[2] for b in baris],
            "sakit": [b[3] for b in baris],
        }
    )


@given(st.lists(BARIS, min_size=1, max_size=40), st.sampled_from([None, 2]))
def test_kelayakan_monoton_di_kisi(baris: list[tuple[str, str, str, str]], l: int | None) -> None:  # noqa: E741
    kb = kebijakan_kecil(batas_supresi=0.2, **({} if l is None else {"l": l}))
    label = siapkan_label(_tabel(baris), kb)
    tinggi = tuple(kb.hierarki(q).tinggi for q in kb.kuasi)
    nilai = {s: evaluasi_simpul(label, kb, s) for s in semua_simpul(tinggi)}
    for s, e in nilai.items():
        for i in range(len(s)):
            if s[i] < tinggi[i]:
                atas = nilai[(*s[:i], s[i] + 1, *s[i + 1 :])]
                assert atas.tersupresi <= e.tersupresi
                assert not e.layak or atas.layak


@given(st.lists(BARIS, min_size=6, max_size=50))
def test_rilis_selalu_memenuhi_k_dan_l(baris: list[tuple[str, str, str, str]]) -> None:
    kb = kebijakan_kecil(batas_supresi=0.3, l=2)
    data = _tabel(baris)
    try:
        hasil = anonimkan(data, kb)
    except GalatData:
        return
    r = ukur(hasil.rilis, kb.kuasi, kb.sensitif, 2)
    assert r.memenuhi_k
    assert r.sensitif[0].l_minimum >= 2
    assert hasil.rilis.height + hasil.terpilih.tersupresi == data.height
    assert "nama" not in hasil.rilis.columns
