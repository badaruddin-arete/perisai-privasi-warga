"""Lembar gaya situs statis."""

GAYA = """
:root{--navy:#0e2a3b;--teal:#1f7a6d;--amber:#b7791f;--merah:#a63d40;--abu:#5b6770;--garis:#d5dce1;--latar:#f3f6f8;--teks:#1c2328}
*{box-sizing:border-box}
html{font-size:16px}
body{margin:0;font-family:"Source Serif 4","Iowan Old Style","Palatino Linotype",Georgia,serif;color:var(--teks);background:#fff;line-height:1.6}
code,pre,.mono{font-family:"JetBrains Mono","SFMono-Regular",Consolas,monospace;font-size:.86em}
a{color:var(--teal)}
a:focus-visible,button:focus-visible{outline:3px solid var(--amber);outline-offset:2px}
.lewati{position:absolute;left:-999px}.lewati:focus{left:1rem;top:1rem;background:#fff;padding:.5rem;z-index:9}
header.kepala{background:var(--navy);color:#fff;padding:3.2rem 1.25rem 2.6rem}
.isi{max-width:68rem;margin:0 auto;padding:0 1.25rem}
header.kepala .isi{padding:0}
.label{font:600 .78rem/1 system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#8fd3c7}
h1{font-size:clamp(1.8rem,3.6vw,2.6rem);line-height:1.15;margin:.6rem 0 .8rem;max-width:26ch}
.lead{font-size:1.08rem;max-width:62ch;color:#dce6ec;margin:0}
.kepala-isi{display:grid;gap:2rem;align-items:end}
@media (min-width:56rem){.kepala-isi{grid-template-columns:minmax(0,1fr) 19rem}}
dl.keputusan{margin:0;border:1px solid rgba(255,255,255,.18);border-radius:6px;padding:.4rem 1.1rem;font-family:system-ui,sans-serif}
dl.keputusan div{display:flex;justify-content:space-between;gap:1rem;padding:.55rem 0;border-bottom:1px solid rgba(255,255,255,.12)}
dl.keputusan div:last-child{border-bottom:0}
dl.keputusan dt{color:#a9bcc7;font-size:.86rem}
dl.keputusan dd{margin:0;font-weight:600;font-variant-numeric:tabular-nums}
dl.keputusan .status dd{color:#8fd3c7}
main{padding:2.2rem 0 3rem}
section{margin:0 0 2.6rem}
h2{color:var(--navy);font-size:1.4rem;margin:0 0 .8rem;border-bottom:2px solid var(--navy);padding-bottom:.3rem}
h3{color:var(--navy);font-size:1.08rem;margin:1.4rem 0 .5rem}
.kartu{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.8rem;margin:1rem 0}
.kartu div{background:var(--latar);border-radius:4px;padding:.9rem 1rem}
.kartu span{display:block;font:500 .78rem/1.3 system-ui,sans-serif;color:var(--abu)}
.kartu strong{display:block;font-size:1.5rem;color:var(--navy);margin-top:.2rem}
.tabel{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.94rem}
th,td{text-align:left;padding:.45rem .6rem;border-bottom:1px solid var(--garis);vertical-align:top}
th{color:var(--navy);font-weight:700}
td.angka,th.angka{text-align:right;font-variant-numeric:tabular-nums}
caption{text-align:left;color:var(--abu);font-size:.88rem;padding:.3rem 0}
figure{margin:1rem 0}
figcaption{color:var(--abu);font-size:.9rem;margin-top:.5rem;max-width:70ch}
svg.kisi{width:100%;height:auto;background:var(--latar);border-radius:4px}
.legenda{display:flex;flex-wrap:wrap;gap:1.2rem;font:500 .85rem system-ui,sans-serif;color:var(--abu);margin-top:.6rem}
.legenda i{display:inline-block;width:.8rem;height:.8rem;border-radius:50%;margin-right:.35rem;vertical-align:-.05rem}
.l-layak{background:#1f7a6d}.l-tidak{background:#c4ccd2}.l-pilih{background:#b7791f}
.catatan{border-left:4px solid var(--amber);background:#fbf6ee;padding:.8rem 1rem;margin:1rem 0;max-width:72ch}
ul.unduh{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.6rem}
ul.unduh a{display:block;border:1px solid var(--garis);border-radius:4px;padding:.7rem .9rem;text-decoration:none;color:var(--navy)}
ul.unduh a span{display:block;color:var(--abu);font-size:.86rem}
ol.rujukan li{margin-bottom:.4rem}
footer{border-top:1px solid var(--garis);color:var(--abu);font-size:.88rem;padding:1.4rem 0 2.4rem}
@media (prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
"""
