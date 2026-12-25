# Kebijakan Keamanan

## Versi yang didukung

| Versi | Dukungan perbaikan keamanan |
| --- | --- |
| 1.0.x | Ya |
| < 1.0 | Tidak |

## Sifat data

`perisai-privasi-warga` membaca berkas CSV dan kebijakan TOML di komputer pengguna, lalu menulis data rilis, tabel agregat, dan laporan ke berkas yang ditunjuk. Program tidak mengirim data ke jaringan, tidak menyimpan kredensial, dan tidak membutuhkan akun.

Data di `data/contoh/` dibangkitkan program. Kode wilayah memakai kode provinsi rekaan `99` dengan kabupaten dan desa yang dikarang, NIK sintetis berawalan wilayah rekaan itu, dan nomor telepon berawalan `0800`. Data warga yang nyata adalah data pribadi. Data seperti itu tidak boleh dimasukkan ke repositori ini, ke *issue*, atau ke laporan keamanan. Folder `data/kerja/` dan `data/nyata/` serta berkas `.xlsx` sudah masuk `.gitignore` sebagai tempat kerja lokal.

## Model ancaman

| Ancaman | Dampak | Perlindungan pada v1.0 | Rencana |
| --- | --- | --- | --- |
| Penautan data rilis dengan sumber lain melalui kuasi-identifikasi (tanggal lahir, jenis kelamin, desa) | Seseorang teridentifikasi ulang meski nama dan NIK sudah dibuang | Generalisasi dan supresi sampai setiap kelas berisi paling sedikit `k` rekaman. Seluruh kisi dievaluasi sehingga syarat selalu terpenuhi pada data rilis. Uji properti Hypothesis memeriksa syarat ini pada data acak | Penaksiran keunikan populasi dari sampel |
| Serangan homogenitas: semua anggota satu kelas memiliki kondisi kesehatan yang sama | Atribut sensitif seseorang tersimpulkan tanpa perlu mengenali rekamannya | Syarat l-diversity berbeda pada kolom sensitif; jarak *t* dan jumlah kelas homogen dilaporkan | Syarat t-closeness opsional |
| Kebijakan salah menyatakan kolom NIK, nomor telepon, atau surel sebagai `lain` | Pengenal langsung terunggah utuh | Pemindai menolak rilis bila 50% atau lebih nilai suatu kolom menyerupai NIK 16 digit, nomor seluler Indonesia, atau alamat surel. Kolom yang tidak dinyatakan di kebijakan ditolak | Pola nomor KK dan NPWP |
| Urutan baris rilis mengikuti urutan pendaftaran atau NIK | Baris rilis dapat dicocokkan dengan daftar lain menurut posisinya | Data rilis diurutkan menurut isinya | Tidak ada |
| Derau privasi diferensial berbasis titik mengambang | Bit terendah hasil membocorkan nilai sebenarnya | Laplace diskret diambil secara eksak dengan aritmetika bilangan bulat dan pecahan rasional (Canonne, Kamath, dan Steinke, 2022). Rilis memakai `secrets.SystemRandom` | Tidak ada |
| Daftar kategori tabel agregat diambil dari data | Keberadaan kategori langka di satu desa terbuka | Domain setiap kolom pengelompok wajib dinyatakan di kebijakan; nilai di luar domain ditolak; seluruh sel dirilis termasuk sel nol | Tidak ada |
| Tabel agregat dirilis berulang kali dari data yang sama | Derau dapat dirata-ratakan sampai nilai sebenarnya terbuka | Anggaran `epsilon_total` wajib ada; jumlah epsilon tabel diperiksa saat kebijakan dibaca dan saat derau diambil | Buku anggaran lintas rilis |
| Sel teks diawali `=`, `+`, `@`, atau `-` dibuka di aplikasi spreadsheet | Formula berjalan saat CSV dibuka (*CSV injection*) | Sel seperti itu diberi awalan tanda kutip tunggal; bilangan negatif tidak diubah | Tidak ada |
| Teks data atau kebijakan disisipi markup | Skrip berjalan di situs (XSS) atau perintah Typst berjalan di laporan | Situs meng-*escape* seluruh teks, tidak memuat skrip, dan memasang CSP `default-src 'none'`. Laporan PDF menerima data sebagai JSON melalui `sys.inputs`, tidak disambung ke kode Typst. Kedua jalur diuji dengan masukan berbahaya | Tidak ada |
| Berkas masukan sangat besar | Memori dan waktu proses habis | CSV di atas 200 MB dan kebijakan di atas 1 MB ditolak sebelum dibaca; kisi di atas 50.000 simpul ditolak | Pemrosesan bertahap |

## Batasan Teknis v1.0 & Peta Jalan v1.1

1. k-anonymity dan l-diversity melindungi terhadap penyerang yang hanya mengetahui kolom yang dinyatakan sebagai kuasi-identifikasi. Kolom berperan `lain` dirilis apa adanya.
2. Rilis tingkat rekaman yang berulang dari data yang sama dengan generalisasi berbeda dapat digabungkan untuk mempersempit kelas. Untuk statistik yang diperbarui berkala, gunakan `perisai agregat`.
3. Benih `--benih` pada `perisai agregat` membuat derau dapat ditebak. Benih hanya untuk demonstrasi; hasilnya ditandai `"untuk_rilis": false`.
4. Laporan PDF dan data rilis menilai data yang diberikan operator. Keduanya tidak menggantikan penilaian dampak pelindungan data pribadi oleh pengendali data.

## Pemeliharaan dependensi

Dependabot (`.github/dependabot.yml`) memeriksa dependensi `uv` dan GitHub Actions setiap pekan. Seluruh *action* di alur kerja dipasang pada *commit* SHA. `uv.lock` mengunci versi dependensi yang diuji di CI.

## Di luar cakupan

Keamanan sistem operasi pengguna, kebenaran isi data yang diberikan operator, dan keputusan untuk merilis data berdasarkan laporan.

## Melaporkan celah keamanan

Mohon jangan membuka *issue* publik untuk celah keamanan. Laporkan secara privat melalui **Security → Report a vulnerability** (GitHub Private Vulnerability Reporting) pada repositori ini. Sertakan:

1. Versi atau *commit* yang diuji.
2. Langkah reproduksi dengan data sintetis, bukan data warga yang nyata.
3. Dampak yang diperkirakan.

Penyusun akan mengonfirmasi penerimaan laporan dan membahas jadwal perbaikan melalui kanal yang sama.
