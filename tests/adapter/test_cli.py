from __future__ import annotations

import json
import shutil
from typing import TYPE_CHECKING

import pytest
from typer.testing import CliRunner

from perisai_privasi import __version__
from perisai_privasi.adapter.cli import aplikasi

if TYPE_CHECKING:
    from pathlib import Path

PELARI = CliRunner()


@pytest.fixture
def contoh(tmp_path: Path, akar: Path) -> tuple[Path, Path]:
    data = tmp_path / "warga.csv"
    hasil = PELARI.invoke(
        aplikasi, ["sintetis", "-o", str(data), "--jumlah", "600", "--benih", "5"]
    )
    assert hasil.exit_code == 0, hasil.output
    kebijakan = tmp_path / "kebijakan.toml"
    shutil.copyfile(akar / "data/contoh/kebijakan.toml", kebijakan)
    return data, kebijakan


def test_versi() -> None:
    hasil = PELARI.invoke(aplikasi, ["--versi"])
    assert hasil.exit_code == 0
    assert __version__ in hasil.output


def test_periksa_keluar_1_bila_belum_memenuhi(contoh: tuple[Path, Path], tmp_path: Path) -> None:
    data, kb = contoh
    hasil = PELARI.invoke(aplikasi, ["periksa", str(data), "-k", str(kb)])
    assert hasil.exit_code == 1
    assert "rekaman unik" in hasil.output
    hasil = PELARI.invoke(aplikasi, ["periksa", str(data), "-k", str(kb), "-f", "json"])
    assert json.loads(hasil.output)["risiko"]["k_minimum"] == 1
    md = tmp_path / "periksa.md"
    hasil = PELARI.invoke(
        aplikasi, ["periksa", str(data), "-k", str(kb), "-f", "markdown", "-o", str(md)]
    )
    assert "Risiko data apa adanya" in md.read_text("utf-8")
    teks = tmp_path / "periksa-teks.md"
    PELARI.invoke(aplikasi, ["periksa", str(data), "-k", str(kb), "-o", str(teks)])
    assert teks.exists()


def test_periksa_lulus_pada_data_rilis(contoh: tuple[Path, Path], tmp_path: Path) -> None:
    data, kb = contoh
    rilis = tmp_path / "rilis.csv"
    assert (
        PELARI.invoke(aplikasi, ["anonimkan", str(data), "-k", str(kb), "-o", str(rilis)]).exit_code
        == 0
    )
    # Data rilis tidak memuat kolom identitas, jadi kebijakan khusus rilis dipakai.
    isi = kb.read_text("utf-8")
    for kolom in ("nik", "nama", "nomor_hp", "alamat"):
        isi = isi.replace(f'[kolom.{kolom}]\nperan = "identitas"\n', "")
    isi = isi.replace('hierarki = { jenis = "tanggal" }', 'hierarki = { jenis = "tekan" }')
    kb_rilis = tmp_path / "kebijakan-rilis.toml"
    kb_rilis.write_text(isi, encoding="utf-8")
    hasil = PELARI.invoke(aplikasi, ["periksa", str(rilis), "-k", str(kb_rilis)])
    assert hasil.exit_code == 0, hasil.output


@pytest.mark.parametrize("akhiran", [".pdf", ".json", ".md"])
def test_anonimkan_dengan_laporan(contoh: tuple[Path, Path], tmp_path: Path, akhiran: str) -> None:
    data, kb = contoh
    rilis, lap = tmp_path / "rilis.csv", tmp_path / f"laporan{akhiran}"
    hasil = PELARI.invoke(
        aplikasi,
        [
            "anonimkan",
            str(data),
            "-k",
            str(kb),
            "-o",
            str(rilis),
            "-l",
            str(lap),
            "--tanggal",
            "2026-12-20",
        ],
    )
    assert hasil.exit_code == 0, hasil.output
    assert "nik" not in rilis.read_text("utf-8").splitlines()[0]
    assert lap.stat().st_size > 0


def test_anonimkan_galat_masukan(contoh: tuple[Path, Path], tmp_path: Path) -> None:
    data, kb = contoh
    o = str(tmp_path / "r.csv")
    assert (
        PELARI.invoke(
            aplikasi, ["anonimkan", str(data), "-k", str(kb), "-o", o, "--tanggal", "20-12-2026"]
        ).exit_code
        == 2
    )
    assert (
        PELARI.invoke(
            aplikasi,
            ["anonimkan", str(data), "-k", str(kb), "-o", o, "-l", str(tmp_path / "x.docx")],
        ).exit_code
        == 2
    )
    assert (
        PELARI.invoke(
            aplikasi, ["anonimkan", str(tmp_path / "hilang.csv"), "-k", str(kb), "-o", o]
        ).exit_code
        == 2
    )


def test_anonimkan_dibatalkan_bila_nik_tidak_dinyatakan_identitas(
    contoh: tuple[Path, Path], tmp_path: Path
) -> None:
    data, kb = contoh
    kb.write_text(
        kb.read_text("utf-8").replace(
            '[kolom.nik]\nperan = "identitas"', '[kolom.nik]\nperan = "lain"'
        ),
        encoding="utf-8",
    )
    rilis = tmp_path / "r.csv"
    hasil = PELARI.invoke(aplikasi, ["anonimkan", str(data), "-k", str(kb), "-o", str(rilis)])
    assert hasil.exit_code == 2
    assert "pengenal langsung" in hasil.output
    assert not rilis.exists()


@pytest.mark.parametrize("format_", ["json", "markdown"])
def test_agregat(contoh: tuple[Path, Path], tmp_path: Path, format_: str) -> None:
    data, kb = contoh
    o = tmp_path / "agr.out"
    hasil = PELARI.invoke(
        aplikasi, ["agregat", str(data), "-k", str(kb), "-o", str(o), "-f", format_, "--benih", "4"]
    )
    assert hasil.exit_code == 0, hasil.output
    assert "bukan untuk rilis" in hasil.output
    assert "bantuan-per-desa" in o.read_text("utf-8")


def test_agregat_tanpa_benih_untuk_rilis(contoh: tuple[Path, Path], tmp_path: Path) -> None:
    data, kb = contoh
    o = tmp_path / "agr.json"
    assert (
        PELARI.invoke(aplikasi, ["agregat", str(data), "-k", str(kb), "-o", str(o)]).exit_code == 0
    )
    assert json.loads(o.read_text("utf-8"))["untuk_rilis"] is True
    kb.write_text(
        kb.read_text("utf-8").replace('epsilon_total = "1"', 'epsilon_total = "1/2"'),
        encoding="utf-8",
    )
    hasil = PELARI.invoke(aplikasi, ["agregat", str(data), "-k", str(kb), "-o", str(o)])
    assert hasil.exit_code == 2
    assert "melebihi epsilon_total" in hasil.output


def test_situs(contoh: tuple[Path, Path], tmp_path: Path) -> None:
    data, kb = contoh
    folder = tmp_path / "situs"
    hasil = PELARI.invoke(aplikasi, ["situs", str(data), "-k", str(kb), "-o", str(folder)])
    assert hasil.exit_code == 0, hasil.output
    nama = {p.name for p in folder.iterdir()}
    assert nama == {
        "index.html",
        "gaya.css",
        "laporan-contoh.pdf",
        "rilis-contoh.csv",
        "agregat-contoh.json",
        "kebijakan.toml",
        ".nojekyll",
    }
    assert (
        PELARI.invoke(
            aplikasi, ["situs", str(data), "-k", str(kb), "-o", str(folder), "--tanggal", "kemarin"]
        ).exit_code
        == 2
    )
