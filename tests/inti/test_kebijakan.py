from __future__ import annotations

import copy
from fractions import Fraction
from typing import Any

import pytest

from perisai_privasi.inti.galat import GalatKebijakan
from perisai_privasi.inti.kebijakan import Kebijakan, Peran, baca_kebijakan


def test_contoh_sah(kebijakan: Kebijakan) -> None:
    assert kebijakan.identitas == ("nik", "nama", "nomor_hp", "alamat")
    assert kebijakan.kuasi == (
        "tanggal_lahir",
        "jenis_kelamin",
        "kode_wilayah",
        "pekerjaan",
        "jumlah_anggota_keluarga",
    )
    assert kebijakan.sensitif == ("kondisi_kesehatan",)
    assert kebijakan.nama_berperan(Peran.LAIN) == ("jenis_bantuan",)
    assert kebijakan.syarat.k == 5
    assert kebijakan.syarat.l == 3
    assert kebijakan.syarat.batas_supresi == Fraction(1, 20)
    assert kebijakan.epsilon_total == 1
    assert [t.epsilon for t in kebijakan.tabel] == [Fraction(1, 2), Fraction(1, 2)]
    assert kebijakan.hierarki("pekerjaan").tinggi == 3
    with pytest.raises(KeyError):
        kebijakan.cari("tidak-ada")


def _ubah(isi: dict[str, Any], jalur: str, nilai: Any) -> dict[str, Any]:
    baru = copy.deepcopy(isi)
    bagian = jalur.split(".")
    tempat: Any = baru
    for b in bagian[:-1]:
        tempat = tempat[int(b)] if isinstance(tempat, list) else tempat[b]
    kunci: Any = int(bagian[-1]) if isinstance(tempat, list) else bagian[-1]
    if nilai is _HAPUS:
        del tempat[kunci]
    else:
        tempat[kunci] = nilai
    return baru


_HAPUS = object()


@pytest.mark.parametrize(
    ("jalur", "nilai", "lokasi", "pesan"),
    [
        ("asing", 1, "(akar)", "kunci tidak dikenal"),
        ("judul", "  ", "judul", "tidak kosong"),
        ("syarat", _HAPUS, "syarat", "wajib ada"),
        ("syarat", [], "syarat", "tabel TOML"),
        ("syarat.k", _HAPUS, "syarat.k", "wajib ada"),
        ("syarat.k", 1, "syarat.k", "di antara 2"),
        ("syarat.k", True, "syarat.k", "bilangan bulat"),
        ("syarat.l", 6, "syarat.l", "di antara 2 dan 5"),
        ("syarat.batas_supresi", 0.6, "syarat.batas_supresi", "0 dan 0.5"),
        ("syarat.batas_supresi", "lima", "syarat.batas_supresi", "bilangan"),
        ("syarat.batas_supresi", True, "syarat.batas_supresi", "bilangan"),
        ("kolom", {}, "kolom", "paling sedikit satu kolom"),
        ("kolom.nik.peran", "rahasia", "kolom.nik.peran", "tidak dikenal"),
        ("kolom.nik.hierarki", {"jenis": "tekan"}, "kolom.nik.hierarki", "hanya boleh"),
        ("kolom.nik.domain", ["a"], "kolom.nik.domain", "identitas"),
        ("kolom.nik.bobot", 2, "kolom.nik.bobot", "hanya boleh"),
        ("kolom.jenis_kelamin.bobot", 0, "kolom.jenis_kelamin.bobot", "lebih dari 0"),
        ("kolom.jenis_kelamin.hierarki", _HAPUS, "kolom.jenis_kelamin.hierarki", "wajib ada"),
        (
            "kolom.jenis_kelamin.hierarki",
            {"jenis": "acak"},
            "kolom.jenis_kelamin.hierarki.jenis",
            "tidak dikenal",
        ),
        (
            "kolom.jenis_kelamin.hierarki",
            {"jenis": "tekan", "x": 1},
            "kolom.jenis_kelamin.hierarki",
            "kunci tidak dikenal",
        ),
        (
            "kolom.jumlah_anggota_keluarga.hierarki.lebar",
            [2, 3],
            "kolom.jumlah_anggota_keluarga.hierarki.lebar",
            "habis dibagi",
        ),
        (
            "kolom.jumlah_anggota_keluarga.hierarki.lebar",
            [],
            "kolom.jumlah_anggota_keluarga.hierarki.lebar",
            "tidak kosong",
        ),
        (
            "kolom.jumlah_anggota_keluarga.hierarki.lebar",
            [0],
            "kolom.jumlah_anggota_keluarga.hierarki.lebar[0]",
            "di antara 1",
        ),
        (
            "kolom.kode_wilayah.hierarki.simpan",
            [2, 3],
            "kolom.kode_wilayah.hierarki.simpan",
            "menurun",
        ),
        ("kolom.kode_wilayah.domain", ["a", "a"], "kolom.kode_wilayah.domain", "ganda"),
        ("kolom.kode_wilayah.domain", [1], "kolom.kode_wilayah.domain[0]", "teks"),
        (
            "kolom.pekerjaan.hierarki.tingkat",
            [],
            "kolom.pekerjaan.hierarki.tingkat",
            "tidak kosong",
        ),
        (
            "kolom.pekerjaan.hierarki.tingkat.1",
            {},
            "kolom.pekerjaan.hierarki.tingkat[1]",
            "tidak boleh kosong",
        ),
        (
            "kolom.pekerjaan.hierarki.tingkat.1",
            {"Pertanian dan perikanan": "Bekerja"},
            "kolom.pekerjaan.hierarki.tingkat[1]",
            "belum dipetakan",
        ),
        ("kolom.kondisi_kesehatan.keterangan", 3, "kolom.kondisi_kesehatan.keterangan", "teks"),
        (
            "privasi_diferensial.epsilon_total",
            _HAPUS,
            "privasi_diferensial.epsilon_total",
            "wajib ada",
        ),
        (
            "privasi_diferensial.epsilon_total",
            "11",
            "privasi_diferensial.epsilon_total",
            "paling besar 10",
        ),
        (
            "privasi_diferensial.epsilon_total",
            "1/0",
            "privasi_diferensial.epsilon_total",
            "bilangan",
        ),
        ("privasi_diferensial.tabel", [], "privasi_diferensial.tabel", "paling sedikit satu"),
        (
            "privasi_diferensial.tabel.0.epsilon",
            "-1",
            "privasi_diferensial.tabel[0].epsilon",
            "lebih dari 0",
        ),
        (
            "privasi_diferensial.tabel.0.epsilon",
            "0.75",
            "privasi_diferensial.tabel",
            "melebihi epsilon_total",
        ),
        (
            "privasi_diferensial.tabel.1.nama",
            "bantuan-per-desa",
            "privasi_diferensial.tabel[1].nama",
            "sudah dipakai",
        ),
        (
            "privasi_diferensial.tabel.0.kelompok",
            ["hilang"],
            "privasi_diferensial.tabel[0].kelompok",
            "tidak dinyatakan",
        ),
        (
            "privasi_diferensial.tabel.0.kelompok",
            ["pekerjaan"],
            "kolom.pekerjaan.domain",
            "membocorkan",
        ),
        ("privasi_diferensial.tabel.0.x", 1, "privasi_diferensial.tabel[0]", "kunci tidak dikenal"),
    ],
)
def test_kebijakan_tidak_sah(
    isi_kebijakan: dict[str, Any], jalur: str, nilai: Any, lokasi: str, pesan: str
) -> None:
    with pytest.raises(GalatKebijakan, match=pesan) as galat:
        baca_kebijakan(_ubah(isi_kebijakan, jalur, nilai))
    assert galat.value.lokasi == lokasi


def test_tanpa_kuasi_dan_l_tanpa_sensitif() -> None:
    with pytest.raises(GalatKebijakan, match="berperan kuasi"):
        baca_kebijakan({"judul": "a", "syarat": {"k": 2}, "kolom": {"x": {"peran": "lain"}}})
    with pytest.raises(GalatKebijakan, match="kolom sensitif"):
        baca_kebijakan(
            {
                "judul": "a",
                "syarat": {"k": 2, "l": 2},
                "kolom": {"x": {"peran": "kuasi", "hierarki": {"jenis": "tekan"}}},
            }
        )


@pytest.mark.parametrize(
    ("teks", "nilai"),
    [("1/2", Fraction(1, 2)), (0.1, Fraction(1, 10)), (1, Fraction(1)), (" 0.25 ", Fraction(1, 4))],
)
def test_epsilon_dibaca_sebagai_pecahan_eksak(
    isi_kebijakan: dict[str, Any], teks: Any, nilai: Fraction
) -> None:
    isi = _ubah(
        isi_kebijakan,
        "privasi_diferensial.tabel",
        [{"nama": "a", "kelompok": ["kode_wilayah"], "epsilon": teks}],
    )
    assert baca_kebijakan(isi).tabel[0].epsilon == nilai


def test_tabel_terlalu_besar(isi_kebijakan: dict[str, Any]) -> None:
    isi = _ubah(isi_kebijakan, "kolom.jenis_bantuan.domain", [f"b{i}" for i in range(20_000)])
    isi = _ubah(
        isi,
        "privasi_diferensial.tabel",
        [{"nama": "a", "kelompok": ["kode_wilayah", "jenis_bantuan"], "epsilon": 1}],
    )
    with pytest.raises(GalatKebijakan, match="160000 sel"):
        baca_kebijakan(isi)


def test_bobot_dan_tanpa_privasi_diferensial(isi_kebijakan: dict[str, Any]) -> None:
    isi = _ubah(isi_kebijakan, "kolom.tanggal_lahir.bobot", "3/2")
    del isi["privasi_diferensial"]
    kb = baca_kebijakan(isi)
    assert kb.cari("tanggal_lahir").bobot == Fraction(3, 2)
    assert kb.tabel == ()
    assert kb.epsilon_total is None
