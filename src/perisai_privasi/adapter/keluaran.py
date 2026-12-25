"""Ringkasan hasil sebagai kamus JSON, Markdown, dan teks terminal.

Kamus ringkasan adalah satu-satunya bentuk data yang dipakai laporan JSON,
Markdown, PDF Typst, dan situs, sehingga keempatnya selalu menyatakan angka
yang sama.
"""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from rich.table import Table

from perisai_privasi import __version__
from perisai_privasi.inti.kebijakan import Peran

if TYPE_CHECKING:
    from fractions import Fraction

    from rich.console import Console

    from perisai_privasi.inti.agregat import TabelTerlindungi
    from perisai_privasi.inti.dp import AkuntanPrivasi
    from perisai_privasi.inti.kebijakan import Kebijakan
    from perisai_privasi.inti.kisi import HasilAnonimisasi
    from perisai_privasi.inti.pemindai import Temuan
    from perisai_privasi.inti.risiko import Risiko

Ringkasan = dict[str, Any]

_NAMA_PERAN = {
    Peran.IDENTITAS: "identitas (dibuang)",
    Peran.KUASI: "kuasi (digeneralisasi)",
    Peran.SENSITIF: "sensitif (diperiksa l-diversity)",
    Peran.LAIN: "lain (dirilis apa adanya)",
}


def _bulat(x: float, digit: int) -> Decimal:
    langkah = Decimal(1).scaleb(-digit)
    return Decimal(repr(x)).quantize(langkah, rounding=ROUND_HALF_UP)


def angka(n: int) -> str:
    """Bilangan bulat dengan titik pemisah ribuan, misalnya ``2.000``."""
    return f"{n:,}".replace(",", ".")


def persen(x: float, digit: int = 1) -> str:
    """Persentase dengan koma desimal, dibulatkan setengah ke atas.

    Nol di belakang koma dibuang agar sama dengan laporan Typst:
    ``0.0434`` menjadi ``4,3%``, ``0.2`` menjadi ``20%``.
    """
    teks = f"{_bulat(x * 100, digit):f}"
    if "." in teks:
        teks = teks.rstrip("0").rstrip(".")
    return teks.replace(".", ",") + "%"


def desimal(x: float, digit: int = 3) -> str:
    """Bilangan desimal dengan koma, misalnya ``0,685``."""
    return f"{_bulat(x, digit):f}".replace(".", ",")


def _pecahan(x: Fraction) -> str:
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def generalisasi(kolom: Ringkasan) -> str:
    """Uraian generalisasi satu kolom kuasi, misalnya ``dasawarsa (3 dari 4)``."""
    return f"{kolom['uraian']} ({kolom['tingkat']} dari {kolom['tinggi']})"


def ringkas_risiko(r: Risiko) -> Ringkasan:
    """Kamus ukuran risiko."""
    return {
        "jumlah_rekaman": r.jumlah_rekaman,
        "jumlah_kelas": r.jumlah_kelas,
        "k_minimum": r.k_minimum,
        "rekaman_unik": r.rekaman_unik,
        "rekaman_di_bawah_k": r.rekaman_di_bawah_k,
        "k_acuan": r.k_acuan,
        "risiko_maksimum": round(r.risiko_maksimum, 4),
        "risiko_rata": round(r.risiko_rata, 4),
        "memenuhi_k": r.memenuhi_k,
        "sensitif": [
            {
                "kolom": s.kolom,
                "l_minimum": s.l_minimum,
                "l_entropi": round(s.l_entropi, 3),
                "t_maksimum": round(s.t_maksimum, 4),
                "kelas_homogen": s.kelas_homogen,
            }
            for s in r.sensitif
        ],
    }


def _ringkas_kebijakan(kebijakan: Kebijakan) -> Ringkasan:
    syarat = kebijakan.syarat
    return {
        "judul": kebijakan.judul,
        "syarat": {
            "k": syarat.k,
            "l": syarat.l,
            "batas_supresi": float(syarat.batas_supresi),
        },
    }


def _ringkas_temuan(temuan: tuple[Temuan, ...]) -> list[Ringkasan]:
    return [{"kolom": t.kolom, "keparahan": str(t.keparahan), "pesan": t.pesan} for t in temuan]


def ringkas_pemeriksaan(
    kebijakan: Kebijakan, sumber: str, temuan: tuple[Temuan, ...], risiko: Risiko
) -> Ringkasan:
    """Ringkasan perintah ``perisai periksa``."""
    return {
        "alat": "perisai-privasi-warga",
        "versi": __version__,
        "jenis": "pemeriksaan",
        "sumber": sumber,
        **_ringkas_kebijakan(kebijakan),
        "temuan": _ringkas_temuan(temuan),
        "risiko": ringkas_risiko(risiko),
    }


def ringkas_anonimisasi(
    kebijakan: Kebijakan, sumber: str, temuan: tuple[Temuan, ...], hasil: HasilAnonimisasi
) -> Ringkasan:
    """Ringkasan perintah ``perisai anonimkan``."""
    pilih = dict(zip(hasil.kuasi, hasil.terpilih.tingkat, strict=True))
    tinggi = dict(zip(hasil.kuasi, hasil.tinggi_hierarki, strict=True))
    kolom: list[Ringkasan] = []
    for k in kebijakan.kolom:
        isi: Ringkasan = {"nama": k.nama, "peran": str(k.peran), "keterangan": _NAMA_PERAN[k.peran]}
        if k.peran is Peran.KUASI and k.hierarki is not None:
            isi |= {
                "hierarki": k.hierarki.jenis,
                "tingkat": pilih[k.nama],
                "tinggi": tinggi[k.nama],
                "uraian": k.hierarki.uraian(pilih[k.nama]),
                "bobot": _pecahan(k.bobot),
            }
        kolom.append(isi)
    t = hasil.terpilih
    return {
        "alat": "perisai-privasi-warga",
        "versi": __version__,
        "jenis": "anonimisasi",
        "sumber": sumber,
        **_ringkas_kebijakan(kebijakan),
        "temuan": _ringkas_temuan(temuan),
        "kolom": kolom,
        "terpilih": {
            "tingkat": list(t.tingkat),
            "tersupresi": t.tersupresi,
            "jumlah_kelas": t.jumlah_kelas,
            "kehilangan_informasi": round(float(t.kehilangan), 4),
            "daya_beda": t.daya_beda,
        },
        "kisi": {
            "kuasi": list(hasil.kuasi),
            "tinggi": list(hasil.tinggi_hierarki),
            "jumlah_simpul": len(hasil.simpul),
            "jumlah_layak": sum(1 for e in hasil.simpul if e.layak),
        },
        "risiko_awal": ringkas_risiko(hasil.risiko_awal),
        "risiko_akhir": ringkas_risiko(hasil.risiko_akhir),
        "rekaman_dirilis": hasil.rilis.height,
    }


def ringkas_agregat(
    kebijakan: Kebijakan,
    sumber: str,
    tabel: tuple[TabelTerlindungi, ...],
    akuntan: AkuntanPrivasi,
    *,
    benih: int | None,
) -> Ringkasan:
    """Ringkasan perintah ``perisai agregat``; hanya memuat hitungan berderau."""
    return {
        "alat": "perisai-privasi-warga",
        "versi": __version__,
        "jenis": "agregat",
        "sumber": sumber,
        "judul": kebijakan.judul,
        "untuk_rilis": benih is None,
        "anggaran": {
            "epsilon_total": _pecahan(akuntan.total),
            "epsilon_terpakai": _pecahan(akuntan.terpakai),
        },
        "tabel": [
            {
                "nama": t.nama,
                "kelompok": list(t.kelompok),
                "epsilon": _pecahan(t.epsilon),
                "skala": _pecahan(t.skala),
                "margin_95": t.margin_95,
                "jumlah_sel": len(t.sel),
                "sel": [{"kunci": list(k), "jumlah": n} for k, n in t.sel],
            }
            for t in tabel
        ],
    }


def ke_json(ringkasan: Ringkasan) -> str:
    """JSON berindentasi, UTF-8 tanpa escape."""
    return json.dumps(ringkasan, ensure_ascii=False, indent=2) + "\n"


def _md_sel(teks: object) -> str:
    return str(teks).replace("|", "\\|").replace("\n", " ")


def _md_risiko(judul: str, r: Ringkasan) -> list[str]:
    baris = [
        f"### {judul}",
        "",
        "| Ukuran | Nilai |",
        "| --- | --- |",
        f"| Rekaman | {angka(r['jumlah_rekaman'])} |",
        f"| Kelas kesetaraan | {angka(r['jumlah_kelas'])} |",
        f"| k terkecil | {angka(r['k_minimum'])} |",
        f"| Rekaman unik | {angka(r['rekaman_unik'])} |",
        f"| Rekaman di kelas < k={r['k_acuan']} | {angka(r['rekaman_di_bawah_k'])} |",
        f"| Risiko maksimum | {persen(r['risiko_maksimum'])} |",
        f"| Risiko rata-rata | {persen(r['risiko_rata'])} |",
    ]
    baris.extend(
        f"| `{_md_sel(s['kolom'])}`: l terkecil · t terbesar · kelas homogen | "
        f"{s['l_minimum']} · {desimal(s['t_maksimum'])} · {angka(s['kelas_homogen'])} |"
        for s in r["sensitif"]
    )
    return [*baris, ""]


def ke_markdown(ringkasan: Ringkasan) -> str:
    """Ringkasan sebagai Markdown untuk catatan rilis atau *issue*."""
    baris = [f"# {_md_sel(ringkasan.get('judul', 'Laporan perisai-privasi-warga'))}", ""]
    baris.append(
        f"Sumber: `{_md_sel(ringkasan['sumber'])}` · perisai-privasi-warga {ringkasan['versi']}"
    )
    baris.append("")
    if ringkasan["jenis"] in {"pemeriksaan", "anonimisasi"}:
        s = ringkasan["syarat"]
        l_teks = f", l = {s['l']}" if s["l"] is not None else ""
        baris += [
            f"Syarat: k = {s['k']}{l_teks}, supresi paling banyak {persen(s['batas_supresi'], 0)}.",
            "",
        ]
        if ringkasan["temuan"]:
            baris += ["## Temuan pemindai", ""]
            baris += [
                f"- **{t['keparahan']}** `{_md_sel(t['kolom'])}`: {_md_sel(t['pesan'])}"
                for t in ringkasan["temuan"]
            ]
            baris.append("")
    if ringkasan["jenis"] == "pemeriksaan":
        baris += _md_risiko("Risiko data apa adanya", ringkasan["risiko"])
    elif ringkasan["jenis"] == "anonimisasi":
        t = ringkasan["terpilih"]
        baris += [
            "## Generalisasi terpilih",
            "",
            "| Kolom | Peran | Generalisasi |",
            "| --- | --- | --- |",
        ]
        for k in ringkasan["kolom"]:
            tingkat = generalisasi(k) if "tingkat" in k else "-"
            baris.append(f"| `{_md_sel(k['nama'])}` | {k['keterangan']} | {tingkat} |")
        baris += [
            "",
            f"{angka(ringkasan['kisi']['jumlah_simpul'])} simpul kisi dievaluasi, "
            f"{angka(ringkasan['kisi']['jumlah_layak'])} layak. "
            f"{angka(t['tersupresi'])} rekaman disupresi, "
            f"{angka(ringkasan['rekaman_dirilis'])} dirilis, kehilangan informasi "
            f"{persen(t['kehilangan_informasi'])}.",
            "",
            "## Risiko",
            "",
        ]
        baris += _md_risiko("Sebelum", ringkasan["risiko_awal"])
        baris += _md_risiko("Sesudah", ringkasan["risiko_akhir"])
    else:
        a = ringkasan["anggaran"]
        baris += [f"Anggaran epsilon: {a['epsilon_terpakai']} dari {a['epsilon_total']}.", ""]
        if not ringkasan["untuk_rilis"]:
            baris += ["> Derau dibangkitkan dengan benih tetap. Hasil ini bukan untuk rilis.", ""]
        for tb in ringkasan["tabel"]:
            baris += [
                f"## {_md_sel(tb['nama'])}",
                "",
                f"epsilon {tb['epsilon']}, skala derau {tb['skala']}, "
                f"margin galat 95% ±{tb['margin_95']}.",
                "",
                "| " + " | ".join(_md_sel(k) for k in tb["kelompok"]) + " | jumlah |",
                "| " + " | ".join("---" for _ in tb["kelompok"]) + " | ---: |",
            ]
            baris += [
                "| " + " | ".join(_md_sel(v) for v in sel["kunci"]) + f" | {angka(sel['jumlah'])} |"
                for sel in tb["sel"]
            ]
            baris.append("")
    return "\n".join(baris).rstrip() + "\n"


def cetak_ringkasan(konsol: Console, ringkasan: Ringkasan) -> None:
    """Cetak ringkasan ke terminal dengan Rich."""
    konsol.print(f"[bold]{ringkasan.get('judul', '')}[/bold]", highlight=False)
    for t in ringkasan.get("temuan", []):
        warna = "red" if t["keparahan"] == "galat" else "yellow"
        konsol.print(
            f"  [{warna}]{t['keparahan']}[/{warna}] {t['kolom']}: {t['pesan']}", highlight=False
        )
    if ringkasan["jenis"] == "agregat":
        a = ringkasan["anggaran"]
        konsol.print(f"anggaran epsilon terpakai {a['epsilon_terpakai']} dari {a['epsilon_total']}")
        for tb in ringkasan["tabel"]:
            konsol.print(
                f"  {tb['nama']}: {tb['jumlah_sel']} sel, epsilon {tb['epsilon']}, "
                f"margin galat 95% ±{tb['margin_95']}",
                highlight=False,
            )
        if not ringkasan["untuk_rilis"]:
            konsol.print("[yellow]benih tetap dipakai: hasil ini bukan untuk rilis[/yellow]")
        return
    tabel = Table(show_header=True, header_style="bold", box=None, pad_edge=False)
    tabel.add_column("ukuran")
    pasangan: list[tuple[str, Ringkasan]]
    if ringkasan["jenis"] == "pemeriksaan":
        pasangan = [("data", ringkasan["risiko"])]
    else:
        pasangan = [("sebelum", ringkasan["risiko_awal"]), ("sesudah", ringkasan["risiko_akhir"])]
    for judul, _ in pasangan:
        tabel.add_column(judul, justify="right")
    baris = [
        ("rekaman", "jumlah_rekaman", "n"),
        ("kelas kesetaraan", "jumlah_kelas", "n"),
        ("k terkecil", "k_minimum", "n"),
        ("rekaman unik", "rekaman_unik", "n"),
        ("risiko maksimum", "risiko_maksimum", "%"),
        ("risiko rata-rata", "risiko_rata", "%"),
    ]
    for label, kunci, pola in baris:
        tabel.add_row(
            label,
            *(persen(r[kunci]) if pola == "%" else angka(r[kunci]) for _, r in pasangan),
        )
    for i, s in enumerate(pasangan[0][1]["sensitif"]):
        tabel.add_row(
            f"l terkecil ({s['kolom']})",
            *(str(r["sensitif"][i]["l_minimum"]) for _, r in pasangan),
        )
    konsol.print(tabel)
    if ringkasan["jenis"] == "anonimisasi":
        t = ringkasan["terpilih"]
        tingkat = ", ".join(
            f"{k['nama']} {k['uraian']}" for k in ringkasan["kolom"] if "tingkat" in k
        )
        konsol.print(f"generalisasi: {tingkat}", highlight=False)
        konsol.print(
            f"{angka(ringkasan['kisi']['jumlah_simpul'])} simpul dievaluasi · "
            f"{angka(t['tersupresi'])} rekaman disupresi · "
            f"{angka(ringkasan['rekaman_dirilis'])} dirilis · kehilangan informasi "
            f"{persen(t['kehilangan_informasi'])}",
            highlight=False,
        )
