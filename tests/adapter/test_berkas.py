from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
import pytest

from perisai_privasi.adapter import berkas
from perisai_privasi.inti.galat import GalatData, GalatKebijakan

if TYPE_CHECKING:
    from pathlib import Path


def test_csv_dibaca_sebagai_teks_dengan_bom_dan_crlf(tmp_path: Path) -> None:
    jalur = tmp_path / "a.csv"
    jalur.write_bytes("\ufeffnik,umur\r\n0012,07\r\n,9\r\n".encode())
    df = berkas.baca_csv(jalur)
    assert df.columns == ["nik", "umur"]
    assert df.schema == {"nik": pl.String, "umur": pl.String}
    assert df.get_column("nik").to_list() == ["0012", None]


def test_csv_bukan_utf8_tidak_ada_dan_terlalu_besar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    jalur = tmp_path / "a.csv"
    jalur.write_bytes(b"nama\nJos\xe9\n")
    with pytest.raises(GalatData, match=r"bukan UTF-8 \(bita ke-8\)"):
        berkas.baca_csv(jalur)
    with pytest.raises(GalatData, match="tidak ditemukan"):
        berkas.baca_csv(tmp_path / "hilang.csv")
    monkeypatch.setattr(berkas, "BATAS_DATA", 4)
    with pytest.raises(GalatData, match="batasnya 4 bita"):
        berkas.baca_csv(jalur)


def test_csv_rusak(tmp_path: Path) -> None:
    jalur = tmp_path / "a.csv"
    jalur.write_text('a,b\n"1,2\n', encoding="utf-8")
    with pytest.raises(GalatData, match="tidak dapat dibaca sebagai CSV"):
        berkas.baca_csv(jalur)


def test_kebijakan_toml_rusak(tmp_path: Path) -> None:
    jalur = tmp_path / "k.toml"
    jalur.write_text("judul = \n", encoding="utf-8")
    with pytest.raises(GalatKebijakan, match="TOML tidak sah"):
        berkas.baca_kebijakan_berkas(jalur)


def test_penjaga_formula_spreadsheet(tmp_path: Path) -> None:
    df = pl.DataFrame(
        {
            "teks": ["=1+1", "+62", "@SUM(A1)", "-", "-x", "-5", "\tA", "aman", None],
            "angka": [1, 2, 3, 4, 5, 6, 7, 8, 9],
        }
    )
    aman = berkas.aman_spreadsheet(df)
    assert aman.get_column("teks").to_list() == [
        "'=1+1",
        "'+62",
        "'@SUM(A1)",
        "'-",
        "'-x",
        "-5",
        "'\tA",
        "aman",
        None,
    ]
    assert aman.get_column("angka").to_list() == list(range(1, 10))
    tujuan = tmp_path / "sub" / "o.csv"
    berkas.tulis_csv(df, tujuan)
    assert tujuan.read_text("utf-8").splitlines()[1] == "'=1+1,1"
    assert berkas.aman_spreadsheet(pl.DataFrame({"n": [1]})).equals(pl.DataFrame({"n": [1]}))
