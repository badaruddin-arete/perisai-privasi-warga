// Laporan penilaian risiko pengungkapan, perisai-privasi-warga.
// Data masuk sebagai satu string JSON lewat sys.inputs.data; templat tidak pernah
// menyisipkan teks masukan sebagai markup, sehingga isi data tidak dapat
// menjalankan perintah Typst.

#let d = json(bytes(sys.inputs.at("data", default: "{}")))

#let navy = rgb("#0E2A3B")
#let teal = rgb("#1F7A6D")
#let amber = rgb("#B7791F")
#let merah = rgb("#A63D40")
#let abu = rgb("#5B6770")
#let garis = rgb("#D5DCE1")
#let latar = rgb("#F3F6F8")

#set document(title: "Laporan penilaian risiko pengungkapan", author: "perisai-privasi-warga")
#set text(font: "Libertinus Serif", size: 10.5pt, lang: "id", fill: rgb("#1C2328"))
#set par(justify: true, leading: 0.62em)
#set page(
  paper: "a4",
  margin: (x: 2.2cm, top: 2.2cm, bottom: 2.4cm),
  footer: context [
    #set text(size: 8.5pt, fill: abu)
    perisai-privasi-warga #d.versi
    #h(1fr)
    halaman #counter(page).display() dari #counter(page).final().first()
  ],
)
#show heading.where(level: 1): it => block(above: 1.4em, below: 0.7em)[
  #set text(size: 12.5pt, weight: "bold", fill: navy)
  #it.body
]
#set table(stroke: (x, y) => (bottom: 0.5pt + garis), inset: (x: 6pt, y: 5pt))
#show table.cell.where(y: 0): set text(weight: "bold", fill: navy, size: 9.5pt)

#let desimal(x, n) = str(calc.round(x, digits: n)).replace(".", ",")
#let persen(x) = desimal(x * 100, 1) + "%"
// Bilangan bulat dengan titik pemisah ribuan: 2000 -> 2.000.
#let angka(x) = {
  let s = str(x)
  let n = s.len()
  let hasil = ""
  for (i, c) in s.clusters().enumerate() {
    if i > 0 and calc.rem(n - i, 3) == 0 { hasil += "." }
    hasil += c
  }
  hasil
}

// --- Kepala ------------------------------------------------------------------

#block(width: 100%, inset: (bottom: 10pt), stroke: (bottom: 1.5pt + navy))[
  #text(size: 9pt, fill: teal, weight: "bold", tracking: 0.08em)[LAPORAN PENILAIAN RISIKO PENGUNGKAPAN]
  #v(2pt)
  #text(size: 17pt, weight: "bold", fill: navy)[#d.judul]
  #v(2pt)
  #text(size: 9pt, fill: abu)[Sumber #raw(d.sumber) · disusun #d.tanggal]
]

#let akhir = d.risiko_akhir
#let awal = d.risiko_awal
#let syarat = d.syarat
#let l_teks = if syarat.l == none { "" } else { " dan l = " + str(syarat.l) }

#block(width: 100%, fill: latar, inset: 12pt, radius: 3pt)[
  #text(weight: "bold", fill: navy)[Keputusan.]
  Data rilis memenuhi k = #syarat.k#l_teks. Setiap rekaman tidak dapat dibedakan
  dari paling sedikit #(akhir.k_minimum - 1) rekaman lain berdasarkan kolom kuasi-identifikasi,
  dan #angka(d.terpilih.tersupresi) dari #angka(awal.jumlah_rekaman) rekaman
  (#persen(d.terpilih.tersupresi / awal.jumlah_rekaman)) disupresi.
  #v(6pt)
  #grid(
    columns: (1fr, 1fr, 1fr, 1fr),
    gutter: 8pt,
    ..(
      ("Risiko maksimum", persen(awal.risiko_maksimum) + " → " + persen(akhir.risiko_maksimum)),
      ("Rekaman unik", angka(awal.rekaman_unik) + " → " + angka(akhir.rekaman_unik)),
      ("Rekaman dirilis", angka(d.rekaman_dirilis)),
      ("Kehilangan informasi", persen(d.terpilih.kehilangan_informasi)),
    ).map(((judul, nilai)) => [
      #text(size: 8pt, fill: abu)[#judul] \
      #text(size: 12pt, weight: "bold", fill: navy)[#nilai]
    ])
  )
]

// --- Kebijakan ---------------------------------------------------------------

= Perlakuan setiap kolom

#table(
  columns: (auto, 1fr, auto),
  table.header([Kolom], [Peran], [Generalisasi terpilih]),
  ..d.kolom.map(k => (
    raw(k.nama),
    k.keterangan,
    if "tingkat" in k { k.uraian + " (" + str(k.tingkat) + " dari " + str(k.tinggi) + ")" } else { "–" },
  )).flatten()
)

Tingkat 0 berarti nilai asli; tingkat tertinggi berarti nilai disembunyikan
seluruhnya (`*`). Kombinasi tingkat dipilih dari #angka(d.kisi.jumlah_simpul) simpul
kisi generalisasi, #angka(d.kisi.jumlah_layak) di antaranya layak. Simpul terpilih adalah
simpul layak dengan kehilangan informasi terkecil.

// --- Risiko ------------------------------------------------------------------

= Risiko sebelum dan sesudah

#let baris(label, kunci, bentuk) = (label, bentuk(awal.at(kunci)), bentuk(akhir.at(kunci)))
#table(
  columns: (1fr, auto, auto),
  align: (left, right, right),
  table.header([Ukuran], [Sebelum], [Sesudah]),
  ..baris("Rekaman", "jumlah_rekaman", angka),
  ..baris("Kelas kesetaraan", "jumlah_kelas", angka),
  ..baris("k terkecil", "k_minimum", angka),
  ..baris("Rekaman unik", "rekaman_unik", angka),
  ..baris("Rekaman di kelas lebih kecil dari k", "rekaman_di_bawah_k", angka),
  ..baris("Risiko maksimum (model jaksa)", "risiko_maksimum", persen),
  ..baris("Risiko rata-rata", "risiko_rata", persen),
  ..awal.sensitif.enumerate().map(((i, s)) => (
    ("l terkecil: " + s.kolom, angka(s.l_minimum), angka(akhir.sensitif.at(i).l_minimum)),
    ("Kelas homogen: " + s.kolom, angka(s.kelas_homogen), angka(akhir.sensitif.at(i).kelas_homogen)),
    ("Jarak t terbesar: " + s.kolom, desimal(s.t_maksimum, 3), desimal(akhir.sensitif.at(i).t_maksimum, 3)),
  )).flatten(),
)

#text(size: 9.5pt)[
  *Risiko maksimum* adalah peluang terbesar menebak rekaman seseorang dengan benar bila
  penyerang mengetahui seluruh kolom kuasi-identifikasinya. *Risiko rata-rata* adalah
  proporsi rekaman yang diperkirakan tertebak bila setiap orang diserang. *l terkecil*
  adalah jumlah nilai sensitif berbeda paling sedikit dalam satu kelas. *Jarak t* diukur
  sebagai jarak variasi total dan dilaporkan sebagai informasi, bukan syarat rilis.
]

#if d.temuan.len() > 0 [
  = Temuan pemindai
  #for t in d.temuan [
    - #text(fill: if t.keparahan == "galat" { merah } else { amber }, weight: "bold")[#t.keparahan]
      #raw(t.kolom): #t.pesan
  ]
]

// --- Batas -------------------------------------------------------------------

= Batas jaminan

#text(size: 9.5pt)[
  - Jaminan k-anonymity berlaku terhadap penyerang yang hanya mengetahui kolom yang dinyatakan
    sebagai kuasi-identifikasi. Kolom berperan *lain* dirilis apa adanya dan dapat menjadi
    pintu penautan bila ternyata diketahui pihak luar.
  - Rilis berulang dari data yang sama dengan generalisasi berbeda dapat digabungkan
    untuk mempersempit kelas. Rilis tingkat rekaman sebaiknya satu kali per periode data.
  - Untuk tabel hitungan yang dirilis berulang, gunakan perintah `perisai agregat`
    yang memakai privasi diferensial dengan anggaran epsilon tercatat.
  - Laporan ini menilai data sintetis atau data yang diberikan operator. Laporan tidak
    menggantikan penilaian dampak pelindungan data pribadi oleh pengendali data.
]

= Rujukan

#set par(justify: false)
#text(size: 9pt)[
  #for r in d.rujukan [
    - #r.kutipan. #emph(r.judul). #r.terbitan. #link("https://doi.org/" + r.doi)[doi:#r.doi]
  ]
]
