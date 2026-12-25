# Arsitektur

`perisai-privasi-warga` dibagi menjadi dua lapisan. Inti (`src/perisai_privasi/inti`) adalah fungsi murni: menerima `polars.DataFrame` dan kebijakan, mengembalikan hasil sebagai nilai. Inti tidak membaca berkas, tidak mencetak ke terminal, dan tidak memakai sumber acak global. Adaptor (`src/perisai_privasi/adapter`) membaca CSV dan TOML, menjalankan CLI Typer, menyusun laporan Typst, dan menulis situs. Batas itu dijaga Ruff: inti tidak boleh mengimpor Typer, Rich, Typst, `polars.read_csv`, atau modul adaptor.

## Alur data

```mermaid
flowchart LR
    subgraph Adaptor
        B["berkas.py<br/>UTF-8, BOM, batas ukuran,<br/>semua kolom sebagai teks"]
        C["cli.py<br/>periksa · anonimkan ·<br/>agregat · sintetis · situs"]
        O["keluaran.py<br/>JSON, Markdown, terminal"]
        T["laporan.py + laporan.typ<br/>PDF dan PNG Typst"]
        W["situs.py<br/>GitHub Pages"]
    end
    subgraph Inti["Inti murni"]
        K[("kebijakan.py<br/>TOML tervalidasi,<br/>fail-closed")]
        P["pemindai.py<br/>NIK, telepon, surel"]
        H["hierarki.py<br/>ekspresi Polars"]
        L["kisi.py<br/>seluruh simpul,<br/>supresi, optimum"]
        R["risiko.py<br/>k, l, t, risiko"]
        A["agregat.py + dp.py<br/>Laplace diskret eksak,<br/>anggaran epsilon"]
    end
    C --> B --> P
    K --> P --> L
    H --> L --> R
    K --> A
    B --> A
    L --> O
    A --> O
    O --> T
    O --> W
```

## Komponen

| Modul | Tanggung jawab |
| --- | --- |
| `inti/kebijakan.py` | Validasi kamus TOML menjadi dataclass beku. Kunci tak dikenal, peran tak dikenal, hierarki tidak bersarang, domain ganda, dan epsilon yang melebihi anggaran ditolak dengan lokasi kunci yang tepat |
| `inti/hierarki.py` | Lima jenis hierarki sebagai ekspresi Polars. Generalisasi satu kolom untuk seluruh rekaman dihitung dalam satu operasi vektor |
| `inti/pemindai.py` | Pencocokan kolom data dengan kebijakan, deteksi pola pengenal langsung, peringatan nama kolom dan kolom hampir unik |
| `inti/risiko.py` | Ukuran kelas, risiko model jaksa, l berbeda, l entropi, jarak variasi total, kelas homogen |
| `inti/kisi.py` | Label semua tingkat dihitung sekali, setiap simpul dievaluasi dengan satu `group_by`, simpul optimum dipilih, data rilis disusun |
| `inti/dp.py` | Uji Bernoulli rasional, Bernoulli `exp(−γ)`, Laplace diskret eksak, margin galat, akuntan anggaran |
| `inti/agregat.py` | Hitungan per sel domain kebijakan, derau, pascaproses nonnegatif |
| `inti/sintetis.py` | Data warga rekaan berwilayah `99` untuk contoh dan pengujian |
| `adapter/laporan.py` | Kompilasi templat Typst dengan data JSON lewat `sys.inputs`, fon bawaan paket, cap waktu tetap |
| `adapter/situs.py` | Halaman statis dengan gambar kisi SVG, tanpa skrip, dengan CSP ketat |

## Model data

```mermaid
classDiagram
    direction LR
    class Kebijakan {
        judul: str
        syarat: Syarat
        kolom: tuple~Kolom~
        tabel: tuple~TabelAgregat~
        epsilon_total: Fraction | None
    }
    class Syarat {
        k: int
        l: int | None
        batas_supresi: Fraction
    }
    class Kolom {
        nama: str
        peran: Peran
        hierarki: Hierarki | None
        domain: tuple~str~ | None
        bobot: Fraction
    }
    class Hierarki {
        <<abstract>>
        tinggi: int
        ekspresi(kolom, tingkat) Expr
        uraian(tingkat) str
    }
    class EvaluasiSimpul {
        tingkat: tuple~int~
        layak: bool
        tersupresi: int
        kehilangan: Fraction
        daya_beda: int
    }
    class HasilAnonimisasi {
        rilis: DataFrame
        terpilih: EvaluasiSimpul
        risiko_awal: Risiko
        risiko_akhir: Risiko
    }
    class TabelTerlindungi {
        epsilon: Fraction
        skala: Fraction
        margin_95: int
        sel: tuple
    }
    Kebijakan *-- Syarat
    Kebijakan *-- Kolom
    Kolom o-- Hierarki
    HasilAnonimisasi *-- EvaluasiSimpul
```

## Keputusan rancangan

**Seluruh kisi dievaluasi.** Algoritme seperti Flash atau OLA memangkas kisi agar cepat pada data besar dengan banyak kolom kuasi. Data warga tingkat desa biasanya memiliki tiga sampai enam kolom kuasi dan kisi berukuran ratusan simpul. Evaluasi menyeluruh dengan Polars selesai dalam hitungan detik dan menghilangkan seluruh pertanyaan tentang optimalitas. Batas 50.000 simpul mencegah kebijakan yang tidak masuk akal berjalan tanpa akhir.

**Label dihitung sekali.** `siapkan_label` menghitung label setiap kolom kuasi untuk setiap tingkat dalam satu `select`. Evaluasi simpul kemudian hanya berupa `group_by` pada kolom label yang sudah ada.

**Pecahan rasional di jalur keputusan.** Batas supresi, bobot, kehilangan informasi, epsilon, dan skala derau disimpan sebagai `Fraction`. Keputusan simpul dan anggaran tidak bergantung pada pembulatan titik mengambang, dan sampel derau dapat diambil secara eksak.

**Sumber acak sebagai parameter.** Fungsi privasi diferensial menerima objek dengan metode `randrange`. CLI memberikan `secrets.SystemRandom` untuk rilis dan `random.Random(benih)` hanya bila `--benih` diberikan; hasil berbenih ditandai bukan untuk rilis.

**Semua kolom dibaca sebagai teks.** NIK, kode wilayah, dan nomor telepon kehilangan nol di depan bila ditebak sebagai angka. Hierarki interval mengubah teks menjadi bilangan bulat sendiri dan menolak nilai yang tidak sah dengan contohnya.

**Data terpisah dari templat.** Templat `laporan.typ` statis dan membaca `sys.inputs.data` dengan `json()`. Tidak ada teks masukan yang disambung ke sumber Typst, sehingga judul atau nama kolom berisi `#` atau `]` tetap tercetak sebagai teks. Fon sistem diabaikan dan cap waktu ditetapkan dari tanggal laporan, sehingga PDF yang sama dihasilkan di Windows, macOS, dan Linux.

**Satu ringkasan untuk semua format.** `keluaran.py` menyusun satu kamus ringkasan yang dipakai JSON, Markdown, terminal, PDF, dan situs.

## Perintah

| Perintah | Masukan | Keluaran | Kode keluar |
| --- | --- | --- | --- |
| `perisai periksa` | CSV, kebijakan | Ringkasan risiko data apa adanya | 0 memenuhi, 1 belum memenuhi atau ada pengenal langsung, 2 masukan tidak sah |
| `perisai anonimkan` | CSV, kebijakan | CSV rilis, laporan `.pdf`, `.json`, atau `.md` | 0 berhasil, 2 masukan tidak sah atau tidak ada simpul layak |
| `perisai agregat` | CSV, kebijakan | JSON atau Markdown tabel berderau | 0 berhasil, 2 masukan tidak sah atau anggaran terlampaui |
| `perisai sintetis` | jumlah, benih | CSV warga rekaan | 0 |
| `perisai situs` | CSV, kebijakan | Folder situs statis | 0 berhasil, 2 masukan tidak sah |

## Skema kebijakan

```toml
judul = "Teks bebas"

[syarat]
k = 5                 # 2 sampai 1000
l = 3                 # opsional, 2 sampai k, butuh paling sedikit satu kolom sensitif
batas_supresi = 0.05  # 0 sampai 0.5

[kolom.<nama>]
peran = "identitas" | "kuasi" | "sensitif" | "lain"
hierarki = { jenis = "tanggal" }                         # wajib untuk kuasi
hierarki = { jenis = "interval", lebar = [5, 10], minimum = 0 }
hierarki = { jenis = "segmen", pemisah = ".", simpan = [3, 2] }
hierarki = { jenis = "tekan" }
bobot = 2             # opsional, hanya kuasi
domain = ["..."]      # wajib bila kolom dipakai sebagai pengelompok tabel agregat
keterangan = "..."    # opsional

[[kolom.<nama>.hierarki.tingkat]]   # untuk jenis = "kategori", satu tabel per tingkat
"Nilai asli" = "Kelompok"

[privasi_diferensial]
epsilon_total = "1"   # pecahan atau desimal, paling besar 10

[[privasi_diferensial.tabel]]
nama = "bantuan-per-desa"
kelompok = ["kode_wilayah", "jenis_bantuan"]
epsilon = "1/2"
```
