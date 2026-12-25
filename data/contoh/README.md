# Data contoh

Seluruh berkas di folder ini rekaan dan dilisensikan di bawah CC BY 4.0.

| Berkas | Isi |
| --- | --- |
| `warga-sintetis.csv` | 2.000 rekaman warga rekaan, dibangkitkan dengan `perisai sintetis --jumlah 2000 --benih 7` |
| `kebijakan.toml` | Kebijakan rilis contoh: `k = 5`, `l = 3`, supresi paling banyak 5%, dua tabel agregat dengan epsilon total 1 |

Ciri yang membuat data ini aman dipakai sebagai contoh:

- Kode wilayah memakai kode provinsi rekaan `99`. Delapan desa di tiga kecamatan Kabupaten Rekaan (`99.01`) beserta namanya dikarang.
- NIK sintetis mengikuti struktur 16 digit dengan awalan wilayah rekaan `9901` dan nomor urut pembangkitan, bukan nomor yang diterbitkan untuk seseorang.
- Nomor telepon berawalan `0800`; nama dibentuk dari daftar nama depan dan belakang yang umum secara acak.
- Peluang kondisi kesehatan dan program bantuan dipilih untuk menghasilkan kelas kecil dan kelas homogen yang memperlihatkan kerja k-anonymity dan l-diversity. Peluang itu tidak mewakili statistik penduduk.

Data warga yang nyata tidak boleh disimpan di repositori ini. Simpan di `data/kerja/` atau `data/nyata/`, yang sudah diabaikan Git.
