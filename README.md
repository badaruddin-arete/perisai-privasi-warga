# perisai-privasi-warga

[![CI](https://github.com/badaruddin-arete/perisai-privasi-warga/actions/workflows/ci.yml/badge.svg)](https://github.com/badaruddin-arete/perisai-privasi-warga/actions/workflows/ci.yml)
[![Pages](https://github.com/badaruddin-arete/perisai-privasi-warga/actions/workflows/pages.yml/badge.svg)](https://github.com/badaruddin-arete/perisai-privasi-warga/actions/workflows/pages.yml)
[![codecov](https://codecov.io/gh/badaruddin-arete/perisai-privasi-warga/graph/badge.svg)](https://codecov.io/gh/badaruddin-arete/perisai-privasi-warga)
[![Kode: Apache-2.0](https://img.shields.io/badge/kode-Apache--2.0-blue.svg)](LICENSE)
[![Konten: CC BY 4.0](https://img.shields.io/badge/konten-CC%20BY%204.0-lightgrey.svg)](LICENSE-CONTENT)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![Notion: pelacak riset](https://img.shields.io/badge/Notion-pelacak%20riset-000000?logo=notion&logoColor=white)](https://salt-pisces-192.notion.site/43b95901f67181899802d59d90404c64)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25639109.svg)](https://doi.org/10.5281/zenodo.25639109)

Penilai risiko identifikasi ulang dan penganonim data warga. Sebelum daftar penerima bantuan, data posyandu, atau data kelompok rentan dibagikan, `perisai` mengukur seberapa mudah seseorang dikenali kembali, menggeneralisasi data sampai memenuhi k-anonymity dan l-diversity, lalu merilis tabel hitungan dengan privasi diferensial.

> [!IMPORTANT]
> Membuang nama dan NIK tidak membuat data anonim. Pada data contoh, tanggal lahir, jenis kelamin, desa, pekerjaan, dan jumlah anggota keluarga masih membuat **2.000 dari 2.000 rekaman unik**. `perisai` menunjukkan risiko itu dengan angka dan menurunkannya dengan jaminan yang dapat diperiksa. Keputusan untuk merilis tetap milik pengendali data.

![Halaman pertama laporan penilaian risiko untuk data contoh](docs/contoh-laporan.png)

## Ringkasan

`perisai` membaca CSV dan kebijakan rilis TOML, lalu bekerja dalam empat langkah:

1. **Menolak yang tidak dinyatakan.** Setiap kolom wajib berperan `identitas`, `kuasi`, `sensitif`, atau `lain`. Kolom tanpa peran ditolak, dan pemindai membatalkan rilis bila kolom non-identitas berisi pola NIK, nomor seluler, atau alamat surel.
2. **Mengukur risiko.** Ukuran kelas kesetaraan, risiko maksimum dan rata-rata, l-diversity, kelas homogen, dan jarak *t* untuk atribut sensitif.
3. **Memilih generalisasi terbaik.** Seluruh simpul kisi generalisasi dievaluasi dengan Polars. Di antara simpul yang memenuhi `k` dan `l` dengan supresi di bawah batas, simpul dengan kehilangan informasi terkecil dipilih.
4. **Merilis statistik dengan privasi diferensial.** Tabel hitungan diberi derau Laplace diskret yang diambil secara eksak dengan aritmetika rasional, dengan anggaran epsilon yang dicatat dan diperiksa.

Laporan penilaian risiko disusun sebagai PDF melalui Typst. Program berjalan di komputer pengguna dan tidak mengirim data ke jaringan.

| Komponen | Isi |
| --- | --- |
| `src/perisai_privasi/inti` | Inti murni tanpa I/O: kebijakan, hierarki, pemindai, risiko, kisi generalisasi, Laplace diskret, tabel agregat |
| `src/perisai_privasi/adapter` | CLI Typer, pembaca berkas, ringkasan JSON dan Markdown, laporan Typst, situs statis |
| `data/contoh/` | 2.000 rekaman warga sintetis berwilayah rekaan dan kebijakan rilis contoh |
| `tests/` | 138 uji unit dan uji properti Hypothesis |

## Pengguna dan situasi pemakaian

| Pengguna | Situasi |
| --- | --- |
| Petugas data pemerintah desa dan kecamatan | Membagikan daftar penerima bantuan kepada dinas, pendamping program, atau peneliti |
| Pengelola data dinas sosial dan layanan kesehatan dasar | Membuka data tingkat rekaman, misalnya data posyandu, ke portal data atau mitra kerja |
| Organisasi kemanusiaan | Bertukar data penerima manfaat dan kelompok rentan antarlembaga saat tanggap darurat |
| Peneliti dan penyusun statistik daerah | Menerima data yang sudah dinilai risikonya, atau tabel hitungan per desa yang terbit berkala |

Kebijakan rilis ditulis sekali dalam berkas TOML berbahasa Indonesia dan dipakai ulang untuk setiap rilis. Setiap rilis menghasilkan laporan PDF yang dapat diarsipkan bersama keputusan rilisnya.

## Masalah

Data tentang warga sering dibagikan antarlembaga untuk penyaluran bantuan, layanan kesehatan, dan penanggulangan bencana. Kebiasaan yang umum adalah membuang nama dan NIK lalu menganggap sisanya anonim. Sweeney (2002) menunjukkan bahwa atribut biasa seperti tanggal lahir, jenis kelamin, dan kode pos cukup untuk menautkan rekaman semacam itu dengan daftar lain yang memuat nama. Rocher, Hendrickx, dan de Montjoye (2019) memperkirakan 99,98% penduduk Amerika Serikat dapat diidentifikasi ulang dengan 15 atribut demografis, bahkan dari data yang hanya berupa sampel.

Untuk data kesehatan atau kerentanan, kebocoran berarti stigma bagi orang yang datanya seharusnya dilindungi. Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi menggolongkan data dan informasi kesehatan serta data anak sebagai data pribadi yang bersifat spesifik (Pasal 4 ayat (2)), dan memasukkan data pribadi yang dikombinasikan untuk mengidentifikasi seseorang ke dalam data pribadi yang bersifat umum (Pasal 4 ayat (3) huruf f). `perisai-privasi-warga` memberi petugas data cara yang dapat diulang dan diperiksa untuk menilai dan menurunkan risiko itu sebelum data meninggalkan kantor.

## Alur kerja

```mermaid
flowchart LR
    D[("CSV data warga")] --> P{"Pemindai:<br/>kolom dinyatakan?<br/>pola NIK, telepon, surel?"}
    K[("kebijakan.toml<br/>peran kolom, k, l,<br/>anggaran epsilon")] --> P
    P -- ditolak --> X["Rilis dibatalkan"]
    P -- lolos --> L["Kisi generalisasi<br/>seluruh simpul dievaluasi"]
    L --> R["Data rilis<br/>memenuhi k dan l"]
    L --> T["Laporan PDF Typst<br/>risiko sebelum dan sesudah"]
    D --> A["Laplace diskret eksak<br/>per sel domain kebijakan"]
    K --> A
    A --> G["Tabel hitungan berderau<br/>dengan margin galat"]
```

## Mulai cepat

Membutuhkan [uv](https://docs.astral.sh/uv/) dan Python 3.13.

```bash
git clone https://github.com/badaruddin-arete/perisai-privasi-warga.git
cd perisai-privasi-warga
uv sync
uv run perisai anonimkan data/contoh/warga-sintetis.csv --kebijakan data/contoh/kebijakan.toml --keluaran hasil/rilis.csv --laporan hasil/laporan.pdf
```

Keluaran:

```text
Data penerima bantuan sosial Kabupaten Rekaan (sintetis)
ukuran                          sebelum  sesudah
rekaman                           2.000    1.957
kelas kesetaraan                  2.000       85
k terkecil                            1        5
rekaman unik                      2.000        0
risiko maksimum                    100%      20%
risiko rata-rata                   100%     4,3%
l terkecil (kondisi_kesehatan)        1        3
generalisasi: tanggal_lahir disembunyikan, jenis_kelamin nilai asli, kode_wilayah nilai asli, pekerjaan kelompok tingkat 1, jumlah_anggota_keluarga interval selebar 4
480 simpul dievaluasi · 43 rekaman disupresi · 1.957 dirilis · kehilangan informasi 41,3%
data rilis ditulis ke hasil/rilis.csv
```

Hasil contoh lengkap, termasuk gambar kisi generalisasi dan tabel hitungan berderau per desa, terbit di [GitHub Pages](https://badaruddin-arete.github.io/perisai-privasi-warga/).

Perintah lain:

```bash
# Ukur risiko data apa adanya; keluar dengan kode 1 bila belum memenuhi k dan l
uv run perisai periksa data/contoh/warga-sintetis.csv --kebijakan data/contoh/kebijakan.toml

# Tabel hitungan per desa dengan privasi diferensial
uv run perisai agregat data/contoh/warga-sintetis.csv --kebijakan data/contoh/kebijakan.toml --keluaran hasil/agregat.json

# Data latihan berwilayah rekaan
uv run perisai sintetis --jumlah 5000 --benih 1 --keluaran data/kerja/latihan.csv
```

`perisai periksa` cocok dipasang sebagai gerbang sebelum data dibagikan: kode keluar 1 berarti data belum memenuhi syarat atau berisi pengenal langsung, dan kode 2 berarti berkas atau kebijakan tidak sah. Laporan dapat ditulis sebagai `.pdf`, `.json`, atau `.md`.

## Kebijakan rilis

Cuplikan kebijakan contoh:

```toml
judul = "Data penerima bantuan sosial Kabupaten Rekaan (sintetis)"

[syarat]
k = 5                 # setiap rekaman tidak dapat dibedakan dari paling sedikit 4 rekaman lain
l = 3                 # setiap kelas memuat paling sedikit 3 kondisi kesehatan berbeda
batas_supresi = 0.05  # paling banyak 5% rekaman boleh dibuang

[kolom.nik]
peran = "identitas"

[kolom.tanggal_lahir]
peran = "kuasi"
hierarki = { jenis = "tanggal" }      # tanggal -> bulan -> tahun -> dasawarsa -> *

[kolom.kode_wilayah]
peran = "kuasi"
hierarki = { jenis = "segmen", pemisah = ".", simpan = [3] }   # desa -> kecamatan -> *
domain = ["99.01.01.2001", "99.01.01.2002", "99.01.02.2001"]    # wajib untuk pengelompok tabel agregat

[kolom.kondisi_kesehatan]
peran = "sensitif"

[privasi_diferensial]
epsilon_total = "1"   # anggaran seluruh tabel

[[privasi_diferensial.tabel]]
nama = "bantuan-per-desa"
kelompok = ["kode_wilayah", "jenis_bantuan"]
epsilon = "1/2"
```

Kebijakan lengkap ada di [`data/contoh/kebijakan.toml`](data/contoh/kebijakan.toml), dan skema setiap kunci di [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md#skema-kebijakan).

## Arsitektur

Inti (`inti`) adalah fungsi murni: menerima `DataFrame` Polars dan kebijakan, mengembalikan hasil sebagai nilai. Ruff menolak impor Typer, Rich, Typst, atau pembaca berkas dari dalam inti. Keputusan simpul, bobot, dan anggaran epsilon dihitung dengan pecahan rasional sehingga hasilnya sama di setiap sistem operasi. Typst menerima ringkasan sebagai JSON lewat `sys.inputs`, sehingga teks dari data tidak pernah menjadi kode Typst. Alur data, model, dan keputusan rancangan ada di [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md).

### Dokumentasi riset dan catatan desain

| Dokumen | Isi |
| --- | --- |
| [docs/METODOLOGI.md](docs/METODOLOGI.md) | Peran kolom, hierarki, ukuran risiko, kisi dan pemilihan simpul, privasi diferensial, hasil pada data contoh, batas pemakaian |
| [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md) | Alur data, komponen, model data, keputusan rancangan, perintah, skema kebijakan |
| [SECURITY.md](SECURITY.md) | Model ancaman dan perlindungan pada v1.0 |
| [Halaman pelacak Notion](https://salt-pisces-192.notion.site/43b95901f67181899802d59d90404c64) | Konteks masalah, matriks literatur, arsitektur, keamanan, hasil pengujian, dan keterbatasan |

## Landasan ilmiah

| Rujukan | Temuan yang dipakai |
| --- | --- |
| Sweeney (2002), [10.1142/S0218488502001648](https://doi.org/10.1142/S0218488502001648) | Definisi k-anonymity, kuasi-identifikasi, dan serangan penautan |
| Samarati (2001), [10.1109/69.971193](https://doi.org/10.1109/69.971193) | Generalisasi domain penuh, supresi, dan kisi generalisasi minimal |
| Machanavajjhala dkk. (2007), [10.1145/1217299.1217302](https://doi.org/10.1145/1217299.1217302) | Serangan homogenitas dan syarat l nilai sensitif berbeda per kelas |
| Li, Li & Venkatasubramanian (2007), [10.1109/ICDE.2007.367856](https://doi.org/10.1109/ICDE.2007.367856) | Jarak sebaran sensitif kelas terhadap tabel, dilaporkan sebagai ukuran |
| Rocher, Hendrickx & de Montjoye (2019), [10.1038/s41467-019-10933-3](https://doi.org/10.1038/s41467-019-10933-3) | Penghapusan pengenal langsung dan pengambilan sampel tidak mencegah identifikasi ulang |
| Dwork, McSherry, Nissim & Smith (2017), [10.29012/jpc.v7i3.405](https://doi.org/10.29012/jpc.v7i3.405) | Definisi privasi diferensial, sensitivitas, dan komposisi anggaran |
| Ghosh, Roughgarden & Sundararajan (2012), [10.1137/09076828X](https://doi.org/10.1137/09076828X) | Mekanisme geometrik (Laplace diskret) untuk hitungan bilangan bulat |
| Canonne, Kamath & Steinke (2022), [10.29012/jpc.784](https://doi.org/10.29012/jpc.784) | Algoritme sampel eksak tanpa bilangan titik mengambang |

## Pengujian

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest --cov=perisai_privasi
```

| Pemeriksaan | Hasil |
| --- | --- |
| Uji unit dan uji properti | 138 lulus |
| Cakupan keseluruhan | 99% |
| Ruff dan mypy `--strict` | bersih |
| Data contoh, 2.000 rekaman | 2.000 rekaman unik menjadi 0; k terkecil 1 menjadi 5; l terkecil 1 menjadi 3 |

Uji properti Hypothesis memeriksa bahwa setiap hierarki berbentuk pohon, bahwa kelayakan simpul monoton di seluruh pasangan simpul bertetangga, dan bahwa data rilis untuk data acak selalu memenuhi `k` dan `l` tanpa kolom identitas. Sampler Laplace diskret diuji dengan uji khi-kuadrat terhadap fungsi massanya. Laporan PDF dan situs diuji dengan masukan berisi markup Typst dan HTML. CI menjalankan seluruh pemeriksaan di Ubuntu, Windows, dan macOS, dengan gerbang cakupan inti minimal 85%.

## Keamanan dan privasi

Program tidak mengirim data ke jaringan. Data rilis tidak memuat kolom identitas dan diurutkan menurut isinya agar urutan pendaftaran asli tidak terbawa. Sel CSV yang akan dibaca sebagai formula oleh aplikasi spreadsheet dinetralkan. Situs tidak memuat skrip dan memasang CSP `default-src 'none'`. Data warga yang nyata adalah data pribadi; folder kerja `data/kerja/` dan `data/nyata/` sudah diabaikan Git. Model ancaman lengkap ada di [SECURITY.md](SECURITY.md).

Seluruh data di repositori ini sintetis: nama, NIK, kode wilayah, dan kondisi kesehatan dibangkitkan program untuk kabupaten rekaan.

## Batasan Teknis v1.0 & Peta Jalan v1.1

**Batasan v1.0**

- k-anonymity dan l-diversity hanya melindungi terhadap penyerang yang mengetahui kolom berperan `kuasi`. Kolom berperan `lain` dirilis apa adanya.
- Generalisasi bersifat domain penuh: satu tingkat untuk seluruh kolom. Generalisasi lokal per kelompok dapat mempertahankan lebih banyak informasi.
- l-diversity berbeda tidak memperhitungkan kedekatan makna nilai sensitif; jarak *t* dilaporkan tetapi belum menjadi syarat.
- Pemindai mengenali NIK, nomor seluler Indonesia, dan alamat surel; nomor KK, NPWP, dan nomor rekening belum dikenali.
- Masukan hanya CSV UTF-8.

**Peta jalan v1.1**

- Syarat t-closeness opsional dan l-diversity entropi sebagai syarat.
- Penaksiran risiko populasi dari sampel untuk data yang hanya mencakup sebagian warga.
- Buku anggaran epsilon lintas rilis untuk statistik bulanan.
- Pola nomor KK dan NPWP pada pemindai, serta masukan Parquet dan Excel.

## Sitasi

Metadata sitasi tersedia di [CITATION.cff](CITATION.cff) dan [codemeta.json](codemeta.json). Penulis: M. Badaruddin ([ORCID 0009-0003-4546-5522](https://orcid.org/0009-0003-4546-5522)).

DOI Zenodo untuk seluruh versi: [10.5281/zenodo.25639109](https://doi.org/10.5281/zenodo.25639109). DOI arsip versi 1.0.0: [10.5281/zenodo.25639110](https://doi.org/10.5281/zenodo.25639110). Tombol **Cite this repository** di GitHub memakai metadata yang sama.

## Lisensi

Repositori ini memakai lisensi ganda.

| Bagian | Lisensi | Berkas |
| --- | --- | --- |
| Kode sumber (`src/`, termasuk templat Typst), `tests/`, konfigurasi proyek, alur kerja `.github/`, metadata sitasi | Apache-2.0 | [LICENSE](LICENSE), [NOTICE](NOTICE) |
| Dokumentasi (`README.md`, `docs/`), data sintetis dan kebijakan contoh (`data/`), diagram, dan materi non-kode lainnya | CC BY 4.0 | [LICENSE-CONTENT](LICENSE-CONTENT) |
| Dependensi pihak ketiga (Polars, Typst, Typer, Rich, dan lainnya) | Lisensi masing-masing | Tidak didistribusikan ulang di repositori ini |

Copyright 2026 M. Badaruddin.
