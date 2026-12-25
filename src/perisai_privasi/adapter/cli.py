"""Antarmuka baris perintah ``perisai``.

Kode keluar: 0 berhasil, 1 data belum memenuhi syarat (``periksa``), 2 masukan
atau kebijakan tidak sah.
"""

from __future__ import annotations

import datetime as dt
import random
import secrets
import shutil
import sys
from enum import StrEnum
from pathlib import Path
from typing import Annotated, NoReturn

import typer
from rich.console import Console

from perisai_privasi import __version__
from perisai_privasi.adapter import berkas, keluaran, laporan, situs
from perisai_privasi.adapter.gaya import GAYA
from perisai_privasi.inti.agregat import lindungi
from perisai_privasi.inti.galat import GalatPerisai
from perisai_privasi.inti.kisi import anonimkan
from perisai_privasi.inti.pemindai import ada_galat, pindai
from perisai_privasi.inti.risiko import ukur
from perisai_privasi.inti.sintetis import buat_warga

aplikasi = typer.Typer(
    name="perisai",
    help="Penilai risiko identifikasi ulang dan penganonim data warga.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode=None,
    pretty_exceptions_enable=False,
)
konsol = Console(highlight=False, soft_wrap=True)
konsol_galat = Console(stderr=True, highlight=False, soft_wrap=True)


class Format(StrEnum):
    """Format ringkasan."""

    TEKS = "teks"
    JSON = "json"
    MARKDOWN = "markdown"


def _gagal(e: GalatPerisai) -> NoReturn:
    konsol_galat.print(f"[red]galat:[/red] {e}")
    raise typer.Exit(2)


def _versi(nilai: bool) -> None:
    if nilai:
        konsol.print(f"perisai-privasi-warga {__version__}")
        raise typer.Exit


@aplikasi.callback()
def utama(
    versi: Annotated[
        bool,
        typer.Option(
            "--versi", callback=_versi, is_eager=True, help="Tampilkan versi lalu keluar."
        ),
    ] = False,
) -> None:
    """Penilai risiko identifikasi ulang dan penganonim data warga."""


OpsiKebijakan = Annotated[
    Path, typer.Option("--kebijakan", "-k", help="Berkas kebijakan rilis TOML.")
]


def _keluarkan(ringkasan: keluaran.Ringkasan, bentuk: Format, tujuan: Path | None) -> None:
    if bentuk is Format.TEKS:
        if tujuan is not None:
            berkas.tulis_teks(keluaran.ke_markdown(ringkasan), tujuan)
        keluaran.cetak_ringkasan(konsol, ringkasan)
        return
    teks = keluaran.ke_json(ringkasan) if bentuk is Format.JSON else keluaran.ke_markdown(ringkasan)
    if tujuan is None:
        sys.stdout.write(teks)
    else:
        berkas.tulis_teks(teks, tujuan)


@aplikasi.command()
def periksa(
    data: Annotated[Path, typer.Argument(help="Berkas CSV UTF-8.")],
    kebijakan: OpsiKebijakan,
    format_: Annotated[
        Format, typer.Option("--format", "-f", help="Format ringkasan.")
    ] = Format.TEKS,
    keluaran_: Annotated[
        Path | None, typer.Option("--keluaran", "-o", help="Tulis ringkasan ke berkas.")
    ] = None,
) -> None:
    """Ukur risiko data apa adanya terhadap syarat kebijakan.

    Keluar dengan kode 1 bila data belum memenuhi k atau l, atau bila pemindai
    menemukan pengenal langsung di kolom non-identitas.
    """
    try:
        kb = berkas.baca_kebijakan_berkas(kebijakan)
        df = berkas.baca_csv(data)
        temuan = pindai(df, kb)
        risiko = ukur(df, kb.kuasi, kb.sensitif, kb.syarat.k)
    except GalatPerisai as e:
        _gagal(e)
    ringkasan = keluaran.ringkas_pemeriksaan(kb, data.as_posix(), temuan, risiko)
    _keluarkan(ringkasan, format_, keluaran_)
    l_ok = kb.syarat.l is None or all(s.l_minimum >= kb.syarat.l for s in risiko.sensitif)
    if ada_galat(temuan) or not risiko.memenuhi_k or not l_ok:
        raise typer.Exit(1)


@aplikasi.command(name="anonimkan")
def perintah_anonimkan(
    data: Annotated[Path, typer.Argument(help="Berkas CSV UTF-8.")],
    kebijakan: OpsiKebijakan,
    keluaran_: Annotated[Path, typer.Option("--keluaran", "-o", help="Berkas CSV data rilis.")],
    laporan_: Annotated[
        Path | None,
        typer.Option(
            "--laporan",
            "-l",
            help="Laporan penilaian risiko: .pdf (Typst), .json, atau .md.",
        ),
    ] = None,
    tanggal: Annotated[
        str | None,
        typer.Option(help="Tanggal laporan YYYY-MM-DD; bawaan hari ini."),
    ] = None,
) -> None:
    """Generalisasi dan supresi sampai data memenuhi k dan l, lalu tulis data rilis."""
    try:
        hari = dt.date.fromisoformat(tanggal) if tanggal else dt.datetime.now(dt.UTC).date()
    except ValueError:
        konsol_galat.print("[red]galat:[/red] --tanggal harus berbentuk YYYY-MM-DD")
        raise typer.Exit(2) from None
    try:
        kb = berkas.baca_kebijakan_berkas(kebijakan)
        df = berkas.baca_csv(data)
        temuan = pindai(df, kb)
        if ada_galat(temuan):
            for t in temuan:
                konsol_galat.print(f"[red]{t.keparahan}[/red] {t.kolom}: {t.pesan}")
            konsol_galat.print(
                "[red]galat:[/red] rilis dibatalkan karena pengenal langsung terdeteksi"
            )
            raise typer.Exit(2)
        hasil = anonimkan(df, kb)
        ringkasan = keluaran.ringkas_anonimisasi(kb, data.as_posix(), temuan, hasil)
        berkas.tulis_csv(hasil.rilis, keluaran_)
        if laporan_ is not None:
            akhiran = laporan_.suffix.lower()
            if akhiran == ".pdf":
                berkas.tulis_bita(laporan.susun(ringkasan, hari), laporan_)
            elif akhiran == ".json":
                berkas.tulis_teks(keluaran.ke_json(ringkasan), laporan_)
            elif akhiran in {".md", ".markdown"}:
                berkas.tulis_teks(keluaran.ke_markdown(ringkasan), laporan_)
            else:
                konsol_galat.print(
                    "[red]galat:[/red] --laporan harus berakhiran .pdf, .json, atau .md"
                )
                raise typer.Exit(2)
    except GalatPerisai as e:
        _gagal(e)
    keluaran.cetak_ringkasan(konsol, ringkasan)
    konsol.print(f"data rilis ditulis ke {keluaran_}")


def _acak(benih: int | None) -> random.Random:
    if benih is None:
        return secrets.SystemRandom()
    return random.Random(benih)  # noqa: S311 - benih tetap hanya untuk demonstrasi yang dapat diulang


@aplikasi.command()
def agregat(
    data: Annotated[Path, typer.Argument(help="Berkas CSV UTF-8.")],
    kebijakan: OpsiKebijakan,
    keluaran_: Annotated[
        Path, typer.Option("--keluaran", "-o", help="Berkas JSON tabel berderau.")
    ],
    benih: Annotated[
        int | None,
        typer.Option(
            help="Benih derau untuk demonstrasi yang dapat diulang. Jangan dipakai untuk rilis."
        ),
    ] = None,
    format_: Annotated[
        Format, typer.Option("--format", "-f", help="Format berkas keluaran.")
    ] = Format.JSON,
) -> None:
    """Rilis tabel hitungan kebijakan dengan privasi diferensial (Laplace diskret)."""
    try:
        kb = berkas.baca_kebijakan_berkas(kebijakan)
        df = berkas.baca_csv(data)
        tabel, akuntan = lindungi(df, kb, _acak(benih))
    except GalatPerisai as e:
        _gagal(e)
    ringkasan = keluaran.ringkas_agregat(kb, data.as_posix(), tabel, akuntan, benih=benih)
    teks = (
        keluaran.ke_markdown(ringkasan)
        if format_ is Format.MARKDOWN
        else keluaran.ke_json(ringkasan)
    )
    berkas.tulis_teks(teks, keluaran_)
    keluaran.cetak_ringkasan(konsol, ringkasan)


@aplikasi.command()
def sintetis(
    keluaran_: Annotated[Path, typer.Option("--keluaran", "-o", help="Berkas CSV tujuan.")],
    jumlah: Annotated[int, typer.Option(min=1, max=1_000_000, help="Jumlah rekaman.")] = 2000,
    benih: Annotated[int, typer.Option(help="Benih pembangkit.")] = 7,
) -> None:
    """Bangkitkan data warga sintetis berwilayah rekaan untuk latihan."""
    df = buat_warga(jumlah, random.Random(benih))  # noqa: S311 - data rekaan yang harus dapat diulang
    berkas.tulis_csv(df, keluaran_)
    konsol.print(f"{df.height} rekaman sintetis ditulis ke {keluaran_}")


@aplikasi.command(name="situs")
def perintah_situs(
    data: Annotated[Path, typer.Argument(help="Berkas CSV contoh.")],
    kebijakan: OpsiKebijakan,
    keluaran_: Annotated[Path, typer.Option("--keluaran", "-o", help="Folder situs.")] = Path(
        "_situs"
    ),
    tanggal: Annotated[str, typer.Option(help="Tanggal laporan YYYY-MM-DD.")] = "2026-12-20",
    benih: Annotated[int, typer.Option(help="Benih derau tabel contoh.")] = 2026,
) -> None:
    """Susun situs GitHub Pages dari data contoh."""
    try:
        kb = berkas.baca_kebijakan_berkas(kebijakan)
        df = berkas.baca_csv(data)
        temuan = pindai(df, kb)
        hasil = anonimkan(df, kb)
        anonim = keluaran.ringkas_anonimisasi(kb, data.as_posix(), temuan, hasil)
        tabel, akuntan = lindungi(df, kb, random.Random(benih))  # noqa: S311 - situs harus dapat dibangun ulang
        agr = keluaran.ringkas_agregat(kb, data.as_posix(), tabel, akuntan, benih=benih)
        hari = dt.date.fromisoformat(tanggal)
    except (GalatPerisai, ValueError) as e:
        konsol_galat.print(f"[red]galat:[/red] {e}")
        raise typer.Exit(2) from None
    keluaran_.mkdir(parents=True, exist_ok=True)
    berkas.tulis_teks(
        situs.susun_halaman(anonim, agr, hasil.simpul, hasil.rilis), keluaran_ / "index.html"
    )
    berkas.tulis_teks(GAYA.lstrip(), keluaran_ / "gaya.css")
    berkas.tulis_bita(laporan.susun(anonim, hari), keluaran_ / "laporan-contoh.pdf")
    berkas.tulis_csv(hasil.rilis, keluaran_ / "rilis-contoh.csv")
    berkas.tulis_teks(keluaran.ke_json(agr), keluaran_ / "agregat-contoh.json")
    shutil.copyfile(kebijakan, keluaran_ / "kebijakan.toml")
    berkas.tulis_teks("", keluaran_ / ".nojekyll")
    konsol.print(f"situs ditulis ke {keluaran_}")
