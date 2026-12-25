# Metodologi

Dokumen ini menjelaskan model ancaman, ukuran risiko, algoritme anonimisasi, dan mekanisme privasi diferensial yang dipakai `perisai-privasi-warga`, beserta hasilnya pada data contoh.

## Masalah

Data tentang warga sering dibagikan antarlembaga atau dibuka ke publik: daftar penerima bantuan, data posyandu, data kelompok rentan untuk penanggulangan bencana. Praktik yang lazim adalah membuang nama dan NIK, lalu menganggap sisanya anonim. Sweeney (2002) menunjukkan bahwa kombinasi atribut biasa seperti tanggal lahir, jenis kelamin, dan kode pos cukup untuk menautkan rekaman "anonim" dengan daftar lain yang memuat nama. Rocher, Hendrickx, dan de Montjoye (2019) memperkirakan bahwa 99,98% penduduk Amerika Serikat dapat diidentifikasi ulang dengan 15 atribut demografis, bahkan dari himpunan data yang hanya berupa sampel.

Data contoh repositori ini memperlihatkan hal yang sama dalam skala desa. Setelah nama, NIK, nomor telepon, dan alamat dibuang, kelima kolom yang tersisa (tanggal lahir, jenis kelamin, kode desa, pekerjaan, jumlah anggota keluarga) masih membuat **2.000 dari 2.000 rekaman unik**.

Di Indonesia, Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi menggolongkan data dan informasi kesehatan serta data anak sebagai data pribadi yang bersifat spesifik (Pasal 4 ayat (2)). Pasal 4 ayat (3) huruf f memasukkan data pribadi yang dikombinasikan untuk mengidentifikasi seseorang ke dalam data pribadi yang bersifat umum, yang sejalan dengan perlakuan kolom kuasi di bawah ini.

## Peran kolom

Kebijakan rilis menyatakan peran setiap kolom. Kolom yang tidak dinyatakan ditolak, sehingga kolom baru di data tidak pernah ikut terunggah tanpa keputusan.

| Peran | Perlakuan | Contoh |
| --- | --- | --- |
| `identitas` | Dibuang | NIK, nama, nomor telepon, alamat |
| `kuasi` | Digeneralisasi menurut hierarki | Tanggal lahir, jenis kelamin, kode wilayah, pekerjaan |
| `sensitif` | Dirilis, tetapi setiap kelas wajib memuat paling sedikit `l` nilai berbeda | Kondisi kesehatan, status disabilitas |
| `lain` | Dirilis apa adanya | Jenis bantuan |

Sebelum anonimisasi, pemindai memeriksa isi kolom non-identitas. Bila 50% atau lebih nilai suatu kolom menyerupai NIK 16 digit, nomor seluler Indonesia, atau alamat surel, rilis dibatalkan.

## Hierarki generalisasi

Setiap kolom kuasi memiliki hierarki dari nilai asli (tingkat 0) sampai `*` (tingkat puncak). Hierarki berbentuk pohon: label pada tingkat `h + 1` hanya bergantung pada label pada tingkat `h`. Sifat ini diuji dengan Hypothesis untuk setiap jenis hierarki.

| Jenis | Tingkat | Contoh |
| --- | --- | --- |
| `tanggal` | tanggal, bulan, tahun, dasawarsa, `*` | `1987-04-21` → `1987-04` → `1987` → `1980-1989` → `*` |
| `interval` | interval bersarang, `*` | lebar `[5, 10]`: `37` → `35-39` → `30-39` → `*` |
| `segmen` | potongan kode bertingkat, `*` | `99.01.03.2004` → `99.01.03` → `*` |
| `kategori` | pemetaan bertingkat, `*` | `Nelayan` → `Pertanian dan perikanan` → `Bekerja` → `*` |
| `tekan` | nilai asli atau `*` | `L` → `*` |

## Kelas kesetaraan dan ukuran risiko

Kelas kesetaraan adalah kumpulan rekaman yang nilai kolom kuasinya sama. Penyerang yang mengetahui seluruh kolom kuasi seseorang dapat mempersempit tebakannya ke satu kelas, tetapi tidak lebih jauh.

| Ukuran | Rumus | Makna |
| --- | --- | --- |
| k terkecil | `min |E|` | Ukuran kelas terkecil. Tabel memenuhi k-anonymity bila nilai ini paling sedikit `k` (Sweeney, 2002) |
| Risiko maksimum | `1 / min |E|` | Peluang terbesar menebak rekaman seseorang dengan benar (model jaksa) |
| Risiko rata-rata | `jumlah kelas / n` | Proporsi rekaman yang diperkirakan tertebak bila setiap orang diserang |
| l terkecil | `min` jumlah nilai sensitif berbeda per kelas | l-diversity berbeda (Machanavajjhala dkk., 2007) |
| Kelas homogen | jumlah kelas dengan satu nilai sensitif | Kelas yang rentan serangan homogenitas |
| Jarak *t* terbesar | `max ½ Σ |p_kelas(v) − p_tabel(v)|` | Jarak variasi total antara sebaran sensitif kelas dan tabel, yang sama dengan *earth mover's distance* berjarak seragam pada data kategori (Li dkk., 2007). Dilaporkan, bukan syarat |

Nilai kosong diperlakukan sebagai satu nilai tersendiri, karena penyerang dapat mengetahui bahwa sel seseorang kosong.

## Kisi generalisasi dan pemilihan simpul

Setiap kombinasi tingkat untuk semua kolom kuasi adalah satu simpul kisi (Samarati, 2001). Data contoh memiliki lima kolom kuasi dengan 5, 2, 3, 4, dan 4 tingkat, sehingga kisinya berisi 480 simpul.

```mermaid
flowchart TD
    A["Simpul (h₁, …, hₘ)"] --> B["Generalisasi setiap kolom kuasi<br/>ke tingkat hᵢ"]
    B --> C["Kelompokkan menjadi kelas kesetaraan"]
    C --> D{"|E| ≥ k dan<br/>nilai sensitif berbeda ≥ l?"}
    D -- ya --> E["Rekaman bertahan"]
    D -- tidak --> F["Rekaman disupresi"]
    E --> G{"Disupresi ≤ batas?"}
    F --> G
    G -- ya --> H["Simpul layak:<br/>hitung kehilangan informasi"]
    G -- tidak --> I["Simpul tidak layak"]
```

Pada setiap simpul, rekaman di kelas yang lebih kecil dari `k` atau memiliki kurang dari `l` nilai sensitif berbeda disupresi. Simpul layak bila jumlah rekaman yang disupresi tidak melebihi `batas_supresi` dikali jumlah rekaman.

Kelayakan bersifat monoton. Menaikkan tingkat satu kolom hanya menyatukan kelas: kelas gabungan yang gagal syarat `k` atau `l` pasti tersusun dari kelas-kelas yang semuanya gagal. Karena itu rekaman yang disupresi pada simpul atas selalu merupakan himpunan bagian dari rekaman yang disupresi pada simpul di bawahnya. Sifat ini diuji pada setiap pasangan simpul bertetangga dengan data acak.

Seluruh simpul dievaluasi, sehingga simpul optimum selalu ditemukan. Simpul terpilih adalah simpul layak dengan kehilangan informasi terkecil:

```text
kehilangan = ((n − s) × Σ bᵢ hᵢ / Hᵢ ÷ Σ bᵢ + s) / n
```

dengan `n` jumlah rekaman, `s` rekaman yang disupresi, `hᵢ` tingkat terpilih, `Hᵢ` tingkat puncak, dan `bᵢ` bobot kepentingan kolom (bawaan 1). Bagian `hᵢ / Hᵢ` adalah kebalikan ukuran presisi Sweeney; rekaman yang disupresi dihitung kehilangan penuh. Seri dipecahkan dengan metrik daya beda (*discernibility*), `Σ |E|² + s × n`, lalu jumlah tingkat. Seluruh perhitungan kehilangan memakai pecahan rasional sehingga hasil sama di setiap sistem operasi.

Data rilis tidak memuat kolom identitas dan rekaman yang disupresi, lalu diurutkan menurut isinya. Urutan asli dibuang karena sering mengikuti urutan pendaftaran atau NIK.

## Privasi diferensial untuk tabel hitungan

k-anonymity melindungi rilis tingkat rekaman yang dilakukan sekali. Statistik yang diterbitkan berulang, misalnya jumlah penerima bantuan per desa setiap bulan, membutuhkan jaminan yang tetap berlaku ketika rilis digabungkan. Privasi diferensial memberikan jaminan itu: keluaran mekanisme hampir tidak berubah, dengan faktor paling besar `e^ε`, apakah data satu orang ada atau tidak (Dwork dkk., 2017).

Setiap warga menyumbang tepat satu rekaman ke tepat satu sel tabel hitungan, sehingga sensitivitasnya 1. Derau ditambahkan dari Laplace diskret (mekanisme geometrik dua sisi; Ghosh, Roughgarden, dan Sundararajan, 2012):

```text
P(X = x) = (1 − q) / (1 + q) × q^|x|,   q = e^(−ε)
```

Sampel diambil dengan algoritme eksak Canonne, Kamath, dan Steinke (2022). Skala `1/ε` disimpan sebagai pecahan, uji Bernoulli `exp(−γ)` dikerjakan dengan deret pergantian tanda pada bilangan bulat, dan tidak ada operasi titik mengambang pada jalur pengambilan sampel. Implementasi berbasis titik mengambang dapat membocorkan nilai sebenarnya melalui bit terendah hasilnya. Uji khi-kuadrat pada 30.000 sampel per skala memastikan sebaran sampel sesuai fungsi massa di atas.

Tiga aturan tambahan berlaku:

1. **Domain publik.** Kategori setiap kolom pengelompok diambil dari kebijakan, bukan dari data, dan seluruh sel dirilis termasuk sel nol. Daftar kategori yang diambil dari data sudah membocorkan keberadaan seseorang dengan kategori langka.
2. **Anggaran tercatat.** Jumlah epsilon semua tabel tidak boleh melebihi `epsilon_total` (komposisi berurutan). Pemeriksaan terjadi saat kebijakan dibaca dan saat derau diambil.
3. **Pascaproses.** Hitungan berderau yang negatif dibulatkan ke nol. Pascaproses tidak mengurangi jaminan privasi, tetapi membuat sel kecil sedikit bias ke atas.

Margin galat 95% dilaporkan untuk setiap tabel: bilangan bulat `m` terkecil dengan `P(|X| ≤ m) ≥ 0,95`. Untuk `ε = 1/2` nilainya ±6.

## Hasil pada data contoh

Kebijakan [`data/contoh/kebijakan.toml`](../data/contoh/kebijakan.toml) dengan `k = 5`, `l = 3`, dan supresi paling banyak 5% pada 2.000 rekaman sintetis:

| Ukuran | Sebelum | Sesudah |
| --- | ---: | ---: |
| Rekaman | 2.000 | 1.957 |
| Kelas kesetaraan | 2.000 | 85 |
| k terkecil | 1 | 5 |
| Rekaman unik | 2.000 | 0 |
| Risiko maksimum | 100% | 20% |
| Risiko rata-rata | 100% | 4,3% |
| l terkecil, kondisi kesehatan | 1 | 3 |
| Kelas homogen, kondisi kesehatan | 2.000 | 0 |

Dari 480 simpul, 111 layak. Simpul terpilih menyembunyikan tanggal lahir seluruhnya, mempertahankan jenis kelamin dan kode desa, menaikkan pekerjaan ke sektor, dan mengelompokkan jumlah anggota keluarga ke interval empat orang. Sebanyak 43 rekaman (2,2%) disupresi dan kehilangan informasi 41,3%.

Hasil ini menunjukkan biaya nyata syarat privasi pada populasi kecil: dengan lima kolom kuasi dan delapan desa, tanggal lahir harus dikorbankan agar desa tetap terbaca. Bobot kolom di kebijakan dapat menggeser pilihan itu bila tanggal lahir lebih penting bagi pengguna data.

Pada 100.000 rekaman sintetis dengan kebijakan yang sama, pekerjaan dapat dirilis apa adanya, supresi turun ke 0,6%, dan kehilangan informasi ke 20,5%. Evaluasi 480 simpul pada data itu selesai dalam kurang dari tujuh detik di mesin cloud empat inti.

## Batas pemakaian

- k-anonymity dan l-diversity hanya melindungi terhadap penyerang yang mengetahui kolom yang dinyatakan sebagai kuasi. Menentukan kolom mana yang mungkin diketahui pihak luar tetap merupakan keputusan pengendali data.
- l-diversity berbeda tidak memperhitungkan kedekatan makna nilai sensitif. Kelas dengan tiga jenis penyakit kronis yang berbeda tetap memberi tahu bahwa setiap anggotanya memiliki penyakit kronis. Jarak *t* dilaporkan untuk membantu menilai hal ini.
- Rilis tingkat rekaman yang berulang dengan generalisasi berbeda dapat digabungkan. Tabel hitungan untuk rilis berkala sebaiknya memakai `perisai agregat`.
- Data contoh sepenuhnya sintetis. Peluang kondisi kesehatan dan bantuan di dalamnya dipilih untuk demonstrasi dan tidak mewakili statistik penduduk.

## Rujukan

- Canonne, C. L., Kamath, G., & Steinke, T. (2022). Discrete Gaussian for differential privacy. *Journal of Privacy and Confidentiality*, 12(1). <https://doi.org/10.29012/jpc.784>
- Dwork, C., McSherry, F., Nissim, K., & Smith, A. (2017). Calibrating noise to sensitivity in private data analysis. *Journal of Privacy and Confidentiality*, 7(3), 17–51. <https://doi.org/10.29012/jpc.v7i3.405>
- Ghosh, A., Roughgarden, T., & Sundararajan, M. (2012). Universally utility-maximizing privacy mechanisms. *SIAM Journal on Computing*, 41(6), 1673–1693. <https://doi.org/10.1137/09076828X>
- Li, N., Li, T., & Venkatasubramanian, S. (2007). t-Closeness: Privacy beyond k-anonymity and l-diversity. *2007 IEEE 23rd International Conference on Data Engineering*, 106–115. <https://doi.org/10.1109/ICDE.2007.367856>
- Machanavajjhala, A., Kifer, D., Gehrke, J., & Venkitasubramaniam, M. (2007). l-Diversity: Privacy beyond k-anonymity. *ACM Transactions on Knowledge Discovery from Data*, 1(1), 3. <https://doi.org/10.1145/1217299.1217302>
- Rocher, L., Hendrickx, J. M., & de Montjoye, Y.-A. (2019). Estimating the success of re-identifications in incomplete datasets using generative models. *Nature Communications*, 10, 3069. <https://doi.org/10.1038/s41467-019-10933-3>
- Samarati, P. (2001). Protecting respondents' identities in microdata release. *IEEE Transactions on Knowledge and Data Engineering*, 13(6), 1010–1027. <https://doi.org/10.1109/69.971193>
- Sweeney, L. (2002). k-Anonymity: A model for protecting privacy. *International Journal of Uncertainty, Fuzziness and Knowledge-Based Systems*, 10(5), 557–570. <https://doi.org/10.1142/S0218488502001648>
