"""Situs statis GitHub Pages untuk data contoh.

Seluruh teks dari data dan kebijakan melewati ``html.escape``. Halaman tidak
memuat skrip maupun sumber daya luar dan memasang CSP ketat melalui tag
``meta``.
"""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING, Any

from perisai_privasi import __version__
from perisai_privasi.adapter.keluaran import angka, desimal, generalisasi, persen
from perisai_privasi.inti.rujukan import RUJUKAN

if TYPE_CHECKING:
    from collections.abc import Callable

    import polars as pl

    from perisai_privasi.adapter.keluaran import Ringkasan
    from perisai_privasi.inti.kisi import EvaluasiSimpul

CSP = "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"


def _e(teks: object) -> str:
    return escape(str(teks), quote=True)


def svg_kisi(
    simpul: tuple[EvaluasiSimpul, ...], terpilih: tuple[int, ...], kuasi: tuple[str, ...]
) -> str:
    """Gambar kisi generalisasi: satu titik per simpul, baris per jumlah tingkat."""
    per_tinggi: dict[int, list[EvaluasiSimpul]] = {}
    for e in simpul:
        per_tinggi.setdefault(e.tinggi, []).append(e)
    jarak, tepi = 13, 28
    lebar_maks = max(len(v) for v in per_tinggi.values())
    tinggi_maks = max(per_tinggi)
    w = lebar_maks * jarak + 2 * tepi
    h = (tinggi_maks + 1) * 26 + 2 * tepi
    bagian = [
        f'<svg class="kisi" viewBox="0 0 {w} {h}" role="img" '
        f'aria-labelledby="kisi-judul kisi-desk" xmlns="http://www.w3.org/2000/svg">',
        '<title id="kisi-judul">Kisi generalisasi</title>',
        f'<desc id="kisi-desk">{len(simpul)} simpul, {sum(e.layak for e in simpul)} layak. '
        f"Simpul terpilih {_e(terpilih)} untuk kolom {_e(', '.join(kuasi))}.</desc>",
    ]
    bagian.append(
        f'<text x="6" y="{tepi - 10}" font-size="10" fill="#5b6770" '
        'font-family="sans-serif">jumlah tingkat</text>'
    )
    for t, daftar in sorted(per_tinggi.items()):
        y = h - tepi - t * 26
        x0 = (w - (len(daftar) - 1) * jarak) / 2
        bagian.append(
            f'<text x="6" y="{y + 4}" font-size="10" fill="#5b6770" font-family="sans-serif">{t}</text>'
        )
        for i, e in enumerate(daftar):
            x = x0 + i * jarak
            pilih = e.tingkat == terpilih
            warna = "#b7791f" if pilih else ("#1f7a6d" if e.layak else "#c4ccd2")
            r = 7 if pilih else 4.2
            judul = (
                f"{e.tingkat}: {'layak' if e.layak else 'tidak layak'}, {e.tersupresi} disupresi"
            )
            bagian.append(
                f'<circle cx="{x:.1f}" cy="{y}" r="{r}" fill="{warna}"><title>{_e(judul)}</title></circle>'
            )
    bagian.append("</svg>")
    return "".join(bagian)


def _tabel_risiko(r: Ringkasan) -> str:
    awal, akhir = r["risiko_awal"], r["risiko_akhir"]
    baris: list[tuple[str, str, Callable[[Any], str]]] = [
        ("Rekaman", "jumlah_rekaman", angka),
        ("Kelas kesetaraan", "jumlah_kelas", angka),
        ("k terkecil", "k_minimum", angka),
        ("Rekaman unik", "rekaman_unik", angka),
        ("Risiko maksimum", "risiko_maksimum", persen),
        ("Risiko rata-rata", "risiko_rata", persen),
    ]
    isi = "".join(
        f'<tr><td>{label}</td><td class="angka">{f(awal[k])}</td><td class="angka">{f(akhir[k])}</td></tr>'
        for label, k, f in baris
    )
    for i, s in enumerate(awal["sensitif"]):
        a2 = akhir["sensitif"][i]
        isi += (
            f"<tr><td>l terkecil: <code>{_e(s['kolom'])}</code></td>"
            f'<td class="angka">{s["l_minimum"]}</td><td class="angka">{a2["l_minimum"]}</td></tr>'
            f"<tr><td>Kelas homogen: <code>{_e(s['kolom'])}</code></td>"
            f'<td class="angka">{angka(s["kelas_homogen"])}</td>'
            f'<td class="angka">{angka(a2["kelas_homogen"])}</td></tr>'
            f"<tr><td>Jarak t terbesar: <code>{_e(s['kolom'])}</code></td>"
            f'<td class="angka">{desimal(s["t_maksimum"])}</td>'
            f'<td class="angka">{desimal(a2["t_maksimum"])}</td></tr>'
        )
    return (
        '<div class="tabel"><table><caption>Ukuran risiko terhadap seluruh kolom kuasi-identifikasi'
        '</caption><thead><tr><th>Ukuran</th><th class="angka">Sebelum</th>'
        f'<th class="angka">Sesudah</th></tr></thead><tbody>{isi}</tbody></table></div>'
    )


def _tabel_kolom(r: Ringkasan) -> str:
    isi = "".join(
        f"<tr><td><code>{_e(k['nama'])}</code></td><td>{_e(k['keterangan'])}</td>"
        f"<td>{_e(generalisasi(k)) if 'tingkat' in k else '–'}</td></tr>"
        for k in r["kolom"]
    )
    return (
        '<div class="tabel"><table><thead><tr><th>Kolom</th><th>Peran</th>'
        "<th>Generalisasi terpilih</th></tr>"
        f"</thead><tbody>{isi}</tbody></table></div>"
    )


def _cuplikan(rilis: pl.DataFrame, baris: int = 8) -> str:
    """Baris contoh yang diambil merata dari data rilis yang sudah terurut."""
    n = min(baris, rilis.height)
    indeks = sorted({i * rilis.height // n for i in range(n)}) if n else []
    kepala = "".join(f"<th>{_e(c)}</th>" for c in rilis.columns)
    isi = "".join(
        "<tr>" + "".join(f"<td>{_e(v)}</td>" for v in rilis.row(i)) + "</tr>" for i in indeks
    )
    return (
        f'<div class="tabel"><table><caption>{len(indeks)} baris diambil merata dari '
        f"{angka(rilis.height)} rekaman rilis</caption><thead><tr>{kepala}</tr></thead>"
        f"<tbody>{isi}</tbody></table></div>"
    )


def _tabel_agregat(tb: Ringkasan) -> str:
    kelompok = tb["kelompok"]
    if len(kelompok) == 2:
        baris_kunci = list(dict.fromkeys(s["kunci"][0] for s in tb["sel"]))
        kolom_kunci = list(dict.fromkeys(s["kunci"][1] for s in tb["sel"]))
        nilai = {tuple(s["kunci"]): s["jumlah"] for s in tb["sel"]}
        kepala = "".join(f'<th class="angka">{_e(k)}</th>' for k in kolom_kunci)
        isi = "".join(
            f"<tr><td><code>{_e(b)}</code></td>"
            + "".join(f'<td class="angka">{angka(nilai[(b, k)])}</td>' for k in kolom_kunci)
            + "</tr>"
            for b in baris_kunci
        )
        kepala = f"<th>{_e(kelompok[0])}</th>{kepala}"
    else:
        kepala = "".join(f"<th>{_e(k)}</th>" for k in kelompok) + '<th class="angka">jumlah</th>'
        isi = "".join(
            "<tr>"
            + "".join(f"<td>{_e(v)}</td>" for v in s["kunci"])
            + f'<td class="angka">{angka(s["jumlah"])}</td></tr>'
            for s in tb["sel"]
        )
    return (
        f'<h3>{_e(tb["nama"])}</h3><div class="tabel"><table><caption>epsilon {_e(tb["epsilon"])} · '
        f"skala derau {_e(tb['skala'])} · 95% hitungan berada dalam ±{tb['margin_95']} dari nilai "
        f"sebenarnya</caption><thead><tr>{kepala}</tr></thead><tbody>{isi}</tbody></table></div>"
    )


def susun_halaman(
    anonim: Ringkasan,
    agregat: Ringkasan,
    simpul: tuple[EvaluasiSimpul, ...],
    rilis: pl.DataFrame,
) -> str:
    """Halaman ``index.html`` lengkap."""
    t = anonim["terpilih"]
    awal, akhir = anonim["risiko_awal"], anonim["risiko_akhir"]
    syarat = anonim["syarat"]
    rujukan = "".join(
        f"<li>{_e(r.kutipan)}. <em>{_e(r.judul)}</em>. {_e(r.terbitan)}. "
        f'<a href="{_e(r.tautan)}">doi:{_e(r.doi)}</a></li>'
        for r in RUJUKAN.values()
    )
    agregat_html = "".join(_tabel_agregat(tb) for tb in agregat["tabel"])
    return f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="no-referrer">
<title>perisai-privasi-warga: penilaian risiko dan anonimisasi data warga</title>
<meta name="description" content="Penilai risiko identifikasi ulang dan penganonim data warga berbasis k-anonymity, l-diversity, dan privasi diferensial.">
<link rel="stylesheet" href="gaya.css">
</head>
<body>
<a class="lewati" href="#utama">Lewati ke isi</a>
<header class="kepala"><div class="isi kepala-isi">
<div>
<p class="label">perisai-privasi-warga {_e(__version__)}</p>
<h1>Penilaian risiko identifikasi ulang dan anonimisasi data warga</h1>
<p class="lead">Alat baris perintah untuk petugas data pemerintah desa, dinas sosial, dan layanan kesehatan dasar yang perlu membagikan data warga. Halaman ini memperlihatkan hasilnya pada {angka(awal["jumlah_rekaman"])} rekaman sintetis dari kabupaten rekaan; seluruh nama, NIK, kode wilayah, dan kondisi kesehatan di dalamnya dibangkitkan program.</p>
</div>
<dl class="keputusan" aria-label="Syarat rilis contoh">
<div><dt>Syarat k</dt><dd>{syarat["k"]}</dd></div>
<div><dt>Syarat l</dt><dd>{syarat["l"] or "–"}</dd></div>
<div><dt>Supresi maksimum</dt><dd>{persen(syarat["batas_supresi"], 0)}</dd></div>
<div><dt>Anggaran epsilon</dt><dd>{_e(agregat["anggaran"]["epsilon_total"])}</dd></div>
<div class="status"><dt>Hasil</dt><dd>{"Memenuhi syarat" if akhir["memenuhi_k"] else "Belum memenuhi syarat"}</dd></div>
</dl>
</div></header>
<main id="utama"><div class="isi">
<section aria-labelledby="h-ringkas">
<h2 id="h-ringkas">Ringkasan</h2>
<p>Dengan nama, NIK, nomor telepon, dan alamat sudah dibuang, kombinasi tanggal lahir, jenis kelamin, desa, pekerjaan, dan jumlah anggota keluarga masih membuat <strong>{angka(awal["rekaman_unik"])} dari {angka(awal["jumlah_rekaman"])} rekaman unik</strong>. Setelah generalisasi dan supresi, setiap rekaman berada dalam kelompok paling sedikit {akhir["k_minimum"]} orang dengan paling sedikit {syarat["l"] or "-"} kondisi kesehatan berbeda.</p>
<div class="kartu">
<div><span>Risiko maksimum</span><strong>{persen(awal["risiko_maksimum"])} → {persen(akhir["risiko_maksimum"])}</strong></div>
<div><span>Rekaman unik</span><strong>{angka(awal["rekaman_unik"])} → {angka(akhir["rekaman_unik"])}</strong></div>
<div><span>Rekaman disupresi</span><strong>{angka(t["tersupresi"])} ({persen(t["tersupresi"] / awal["jumlah_rekaman"])})</strong></div>
<div><span>Kehilangan informasi</span><strong>{persen(t["kehilangan_informasi"])}</strong></div>
</div>
{_tabel_risiko(anonim)}
</section>
<section aria-labelledby="h-kolom">
<h2 id="h-kolom">Perlakuan setiap kolom</h2>
<p>Angka dalam kurung adalah tingkat terpilih dari tingkat tertinggi hierarki kolom itu. Tingkat tertinggi berarti nilai disembunyikan seluruhnya (<code>*</code>).</p>
{_tabel_kolom(anonim)}
</section>
<section aria-labelledby="h-kisi">
<h2 id="h-kisi">Kisi generalisasi</h2>
<figure>
{svg_kisi(simpul, tuple(t["tingkat"]), tuple(anonim["kisi"]["kuasi"]))}
<div class="legenda"><span><i class="l-layak"></i>layak</span><span><i class="l-tidak"></i>tidak layak</span><span><i class="l-pilih"></i>terpilih</span></div>
<figcaption>Setiap titik adalah satu kombinasi tingkat generalisasi; baris menunjukkan jumlah tingkat, dari nilai asli di bawah sampai semua kolom disembunyikan di atas. Seluruh {angka(anonim["kisi"]["jumlah_simpul"])} simpul dievaluasi; {angka(anonim["kisi"]["jumlah_layak"])} memenuhi syarat dengan supresi paling banyak {persen(syarat["batas_supresi"], 0)}. Titik jingga adalah simpul layak dengan kehilangan informasi terkecil.</figcaption>
</figure>
</section>
<section aria-labelledby="h-rilis">
<h2 id="h-rilis">Cuplikan data rilis</h2>
<p>Baris diurutkan menurut isinya sehingga urutan pendaftaran asli tidak ikut terbawa.</p>
{_cuplikan(rilis)}
</section>
<section aria-labelledby="h-dp">
<h2 id="h-dp">Tabel hitungan dengan privasi diferensial</h2>
<p>Hitungan per desa dirilis dengan derau Laplace diskret yang diambil secara eksak. Anggaran epsilon terpakai {_e(agregat["anggaran"]["epsilon_terpakai"])} dari {_e(agregat["anggaran"]["epsilon_total"])}. Seluruh sel domain ditampilkan, termasuk sel yang sebenarnya kosong.</p>
<p class="catatan">Tabel di halaman ini dibangkitkan dengan benih tetap agar situs dapat dibangun ulang dengan hasil yang sama. Rilis sungguhan dijalankan tanpa <code>--benih</code> sehingga derau diambil dari sumber acak sistem operasi.</p>
{agregat_html}
</section>
<section aria-labelledby="h-unduh">
<h2 id="h-unduh">Berkas contoh</h2>
<ul class="unduh">
<li><a href="laporan-contoh.pdf">laporan-contoh.pdf<span>Laporan penilaian risiko, Typst</span></a></li>
<li><a href="rilis-contoh.csv">rilis-contoh.csv<span>Data rilis hasil anonimisasi</span></a></li>
<li><a href="agregat-contoh.json">agregat-contoh.json<span>Tabel hitungan berderau</span></a></li>
<li><a href="kebijakan.toml">kebijakan.toml<span>Kebijakan rilis contoh</span></a></li>
</ul>
</section>
<section aria-labelledby="h-rujuk">
<h2 id="h-rujuk">Rujukan</h2>
<ol class="rujukan">{rujukan}</ol>
</section>
</div></main>
<footer><div class="isi">Kode Apache-2.0 · dokumentasi dan data sintetis CC BY 4.0 · <a href="https://github.com/badaruddin-arete/perisai-privasi-warga">github.com/badaruddin-arete/perisai-privasi-warga</a></div></footer>
</body>
</html>
"""
