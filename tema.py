"""Tema tampilan website (CSS dan potongan HTML). Tidak bergantung pada Streamlit."""
import html
import base64
import io
from PIL import Image, ImageDraw
from urllib.parse import quote

WARNA = ["#2DD4BF", "#FBBF24", "#60A5FA", "#C084FC", "#F87171",
         "#A3E635", "#22D3EE", "#F472B6", "#9CA3AF", "#FACC15"]

# hiasan atap gonjong (rumah gadang) berulang
_GONJONG = ("<svg xmlns='http://www.w3.org/2000/svg' width='56' height='26' viewBox='0 0 56 26'>"
            "<path d='M0 26 Q10 24 14 3 Q18 24 28 26 Q38 24 42 3 Q46 24 56 26' "
            "fill='rgba(245,196,81,0.28)' stroke='rgba(245,196,81,0.85)' stroke-width='1.3'/></svg>")
GONJONG_URI = "data:image/svg+xml;utf8," + quote(_GONJONG)

CONFIG_TOML = """[theme]
base = "dark"
primaryColor = "#2DD4BF"
backgroundColor = "#061A2B"
secondaryBackgroundColor = "#0A2740"
textColor = "#E8F3F7"
font = "sans serif"

[server]
maxUploadSize = 20
"""


def angka(x, d: int = 0) -> str:
    """Format angka Indonesia: titik untuk ribuan, koma untuk desimal."""
    s = f"{float(x):,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def css() -> str:
    return """
<style>
:root{--gold:#F5C451;--teal:#2DD4BF;--ink:#E8F3F7;--muted:#9DB8C4;--line:rgba(255,255,255,.13);
      --card:rgba(255,255,255,.055);}
.stApp{background:
  radial-gradient(1000px 520px at 88% -8%, rgba(45,212,191,.20), transparent 60%),
  radial-gradient(800px 500px at -8% 28%, rgba(245,196,81,.10), transparent 55%),
  linear-gradient(180deg,#061A2B 0%,#071F34 100%); color:var(--ink);}
.stApp [data-testid="stMarkdownContainer"], .stApp label, .stApp .stCaption {color:var(--ink);}
.stApp [data-testid="stCaptionContainer"] {color:var(--muted);}
header[data-testid="stHeader"]{background:transparent;}
[data-testid="stAppDeployButton"], #MainMenu, footer {display:none !important;}
.block-container{padding-top:1.4rem; padding-bottom:3rem; max-width:1250px;}
@keyframes rise{from{opacity:0; transform:translateY(12px)} to{opacity:1; transform:none}}
@keyframes glow{0%,100%{box-shadow:0 0 0 0 rgba(245,196,81,.0), 0 8px 24px rgba(0,0,0,.35)}
                50%{box-shadow:0 0 26px 4px rgba(245,196,81,.45), 0 8px 24px rgba(0,0,0,.35)}}
@keyframes geser{from{transform:translateX(0)} to{transform:translateX(-50%)}}
@keyframes denyut{0%,100%{box-shadow:0 0 0 0 rgba(245,196,81,.55)} 50%{box-shadow:0 0 0 7px rgba(245,196,81,0)}}
.block-container > div > div {animation:rise .55s ease both;}

/* ---------- banner ---------- */
.hero{position:relative; overflow:hidden; border-radius:24px; padding:30px 34px 58px 34px;
  border:1px solid var(--line);
  background:linear-gradient(125deg,#0A2F4A 0%,#0B4D5E 55%,#0F766E 100%);
  box-shadow:0 14px 40px rgba(0,0,0,.45);}
.hero::before{content:""; position:absolute; right:-80px; top:-80px; width:340px; height:340px;
  border-radius:50%; background:radial-gradient(circle,rgba(245,196,81,.30),transparent 65%);}
.hero-row{position:relative; display:flex; align-items:center; gap:26px;}
.logo-ring{flex:0 0 auto; width:96px; height:110px; border-radius:20px; background:#fff;
  display:flex; align-items:center; justify-content:center; border:3px solid var(--gold);
  animation:glow 3.4s ease-in-out infinite;}
.logo-ring img{max-width:82%; max-height:84%; object-fit:contain;}
.logos{display:flex; gap:12px; flex:0 0 auto;}
.logo-ring span{font-weight:800; font-size:30px; color:#0A2F4A;}
.eyebrow{font-size:12.5px; letter-spacing:1.6px; text-transform:uppercase; color:#BFE9E4; font-weight:600;}
.title{font-size:34px; font-weight:800; line-height:1.15; margin:6px 0 8px 0; color:#fff;}
.title .grad{background:linear-gradient(90deg,#F5C451,#FDE9A8 55%,#7FF0E1); -webkit-background-clip:text;
  background-clip:text; color:transparent;}
.sub{font-size:14.5px; color:#D5ECEA; max-width:720px;}
.chips{display:flex; gap:8px; margin-top:14px; flex-wrap:wrap;}
.chip{padding:5px 13px; border-radius:999px; font-size:12.5px; font-weight:600; color:#E8F3F7;
  background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.22); backdrop-filter:blur(6px);}
.chip b{color:var(--gold);}
.wave{position:absolute; left:0; bottom:0; width:100%; height:44px; overflow:hidden;}
.wave svg{position:absolute; bottom:0; left:0; width:200%; height:44px; animation:geser 14s linear infinite;}
.wave svg.b{opacity:.55; animation-duration:22s; animation-direction:reverse;}
.gonjong{height:26px; margin:14px 0 4px; opacity:.75; background-repeat:repeat-x; background-size:auto 26px;}

/* ---------- langkah ---------- */
.stepper{display:flex; align-items:center; margin:16px 0 6px;}
.st{display:flex; align-items:center; gap:10px; flex:0 0 auto;}
.st .dot{width:36px; height:36px; border-radius:50%; display:flex; align-items:center; justify-content:center;
  font-weight:800; font-size:14px; border:2px solid var(--line); color:var(--muted); background:rgba(255,255,255,.04);}
.st .lbl{font-size:13.5px; font-weight:600; color:var(--muted); line-height:1.2;}
.st .lbl small{display:block; font-weight:500; font-size:11px; opacity:.85;}
.st.done .dot{background:var(--teal); border-color:var(--teal); color:#03302B;}
.st.done .lbl{color:var(--ink);}
.st.now .dot{border-color:var(--gold); color:var(--gold); animation:denyut 2s ease infinite;}
.st.now .lbl{color:var(--gold);}
.line{flex:1; height:2px; margin:0 14px; background:var(--line); min-width:18px; border-radius:2px;}
.line.done{background:linear-gradient(90deg,var(--teal),rgba(45,212,191,.4));}

/* ---------- judul bagian dan kartu ---------- */
.sec{display:flex; align-items:center; gap:12px; font-size:21px; font-weight:800; margin:26px 0 10px;}
.sec::before{content:""; width:34px; height:18px; background-repeat:no-repeat; background-size:contain;
  background-position:center;}
.sec::after{content:""; flex:1; height:1px; background:linear-gradient(90deg,rgba(245,196,81,.55),transparent);}
.card{background:var(--card); border:1px solid var(--line); border-radius:18px; padding:18px 20px; height:100%;
  backdrop-filter:blur(8px); transition:transform .25s, border-color .25s;}
.card:hover{transform:translateY(-4px); border-color:rgba(245,196,81,.6);}
.card .no{width:34px; height:34px; border-radius:10px; display:flex; align-items:center; justify-content:center;
  font-weight:800; color:#03302B; background:linear-gradient(135deg,#2DD4BF,#7FF0E1); margin-bottom:10px;}
.card h4{margin:0 0 6px; font-size:16px; color:#fff;}
.card p{margin:0; font-size:13.5px; color:var(--muted);}
.kcard{position:relative; border-radius:18px; padding:16px 18px 14px; margin-bottom:14px; overflow:hidden;
  background:var(--card); border:1px solid var(--line); backdrop-filter:blur(8px);
  transition:transform .25s, box-shadow .25s;}
.kcard:hover{transform:translateY(-4px); box-shadow:0 10px 30px rgba(0,0,0,.4);}
.kcard::before{content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:var(--c);}
.kcard .t{font-weight:800; font-size:14px; letter-spacing:.8px; text-transform:uppercase; color:var(--c);}
.kcard .n{font-size:34px; font-weight:800; color:#fff; line-height:1.1; margin:2px 0 6px;}
.kcard .n small{font-size:13px; font-weight:600; color:var(--muted);}
.kcard .d{font-size:12.8px; color:var(--muted); line-height:1.55;}
.kcard .d b{color:var(--ink);}
.bar{height:7px; border-radius:6px; background:rgba(255,255,255,.1); margin:10px 0 4px; overflow:hidden;}
.bar i{display:block; height:100%; border-radius:6px; background:var(--c);}
.bar-l{font-size:11.5px; color:var(--muted);}

/* ---------- komponen Streamlit ---------- */
[data-testid="stMetric"]{position:relative; background:var(--card); border:1px solid var(--line);
  border-radius:16px; padding:14px 18px; backdrop-filter:blur(8px); overflow:hidden;}
[data-testid="stMetric"]::before{content:""; position:absolute; left:0; right:0; top:0; height:3px;
  background:linear-gradient(90deg,var(--gold),var(--teal));}
[data-testid="stMetricLabel"] *{color:var(--muted) !important;}
[data-testid="stMetricValue"] *{color:var(--gold) !important; font-weight:800 !important;}
div.stButton > button, [data-testid="stDownloadButton"] button{border-radius:12px; font-weight:700;
  padding:.55rem 1.4rem; transition:transform .2s, box-shadow .2s; border:1px solid var(--line);}
div.stButton > button:hover, [data-testid="stDownloadButton"] button:hover{transform:translateY(-2px);}
button[kind="primary"], button[data-testid="stBaseButton-primary"],
[data-testid="stDownloadButton"] button{background:linear-gradient(135deg,#0F9D8F,#2DD4BF) !important;
  color:#032B27 !important; border:0 !important; box-shadow:0 8px 22px rgba(45,212,191,.35);}
[data-testid="stFileUploaderDropzone"]{border:2px dashed rgba(45,212,191,.55); border-radius:18px;
  background:rgba(45,212,191,.07);}
[data-testid="stExpander"]{border:1px solid var(--line) !important; border-radius:14px; background:var(--card);}
[data-testid="stAlert"]{border-radius:14px;}
[data-testid="stDataFrame"]{border:1px solid var(--line); border-radius:14px; overflow:hidden;}
button[role="tab"]{font-weight:700; color:var(--muted);}
button[role="tab"][aria-selected="true"]{color:var(--gold);}
[data-baseweb="tab-highlight"]{background:var(--gold) !important; height:3px !important;}
[data-baseweb="tab-border"]{background:var(--line) !important;}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{background:linear-gradient(185deg,#041322 0%,#082640 100%);
  border-right:1px solid var(--line);}
.sb-brand{display:flex; align-items:center; gap:12px; margin:4px 0 6px;}
.sb-logo{flex:0 0 auto; width:46px; height:54px; border-radius:11px; background:#fff;
  display:flex; align-items:center; justify-content:center; border:2px solid var(--gold);}
.sb-logo img{max-width:80%; max-height:84%;}
.sb-logo span{font-weight:800; color:#0A2F4A;}
.sb-title{font-weight:800; font-size:15.5px; color:#fff; line-height:1.2;}
.sb-sub{font-size:11.5px; color:var(--muted); line-height:1.4;}
[data-testid="stSidebar"] div[role="radiogroup"] label{padding:10px 12px; border-radius:12px;
  border:1px solid transparent; margin-bottom:6px; transition:.2s; width:100%;}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(45,212,191,.10);}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){
  background:linear-gradient(90deg,rgba(45,212,191,.24),rgba(45,212,191,.04));
  border-color:rgba(45,212,191,.55);}
.user-chip{display:inline-block; padding:4px 12px; border-radius:999px; font-size:12.5px; font-weight:600;
  background:rgba(45,212,191,.14); border:1px solid rgba(45,212,191,.45); color:#BFF3EC; margin:4px 0 8px;}
.foot{text-align:center; font-size:12px; color:var(--muted); margin-top:30px; line-height:1.6;}
/* banner: logo mengapit judul, Pessel di kiri dan Tut Wuri di kanan */
.hero .logos{display:contents;}
.hero .logos .logo-ring + .logo-ring{order:3; margin-left:auto;}
.hero-row > div:not(.logos):not(.logo-ring){flex:1 1 auto;}
@media (max-width:760px){
  .hero .logos{display:flex; justify-content:space-between; align-self:stretch;}
  .hero .logos .logo-ring + .logo-ring{order:0;}
  .hero-row{flex-direction:column; align-items:flex-start;}
}
/* logo tampil langsung tanpa bingkai */
.stApp .logos .logo-ring{background:transparent; border:0; box-shadow:none; border-radius:0;
  animation:none; overflow:visible;}
.stApp .logos .logo-ring::before, .stApp .logos .logo-ring::after{display:none;}
.stApp .logos .logo-ring img{max-width:100%; max-height:100%;
  filter:drop-shadow(0 8px 14px rgba(0,0,0,.45));}
</style>
""" + f"""
<style>
.gonjong{{background-image:url("{GONJONG_URI}");}}
.sec::before{{background-image:url("{GONJONG_URI}");}}
</style>
"""


def _bening(uri):
    """Buang latar putih di tepi gambar logo (putih di dalam lambang tetap ada)."""
    if not uri:
        return uri
    try:
        im = Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))).convert("RGBA")
        w, h = im.size
        for titik in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
            r, g, b, a = im.getpixel(titik)
            if a and min(r, g, b) > 225:
                ImageDraw.floodfill(im, titik, (255, 255, 255, 0), thresh=60)
        buf = io.BytesIO()
        im.crop(im.getbbox()).save(buf, "PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:  # bila gagal, pakai gambar asli
        return uri


def _cincin_dinas(uri) -> str:
    return f'<div class="logo-ring"><img src="{uri}"></div>' if uri else ""


def hero_html(logo_uri, chips, dinas_uri=None) -> str:
    logo_uri, dinas_uri = _bening(logo_uri), _bening(dinas_uri)
    isi = f'<img src="{logo_uri}">' if logo_uri else "<span>PS</span>"
    ch = "".join(f'<div class="chip">{c}</div>' for c in chips)
    gelombang = ("<svg viewBox='0 0 1200 44' preserveAspectRatio='none'>"
                 "<path d='M0 22 Q150 0 300 22 T600 22 T900 22 T1200 22 V44 H0Z' fill='%s'/></svg>")
    return f"""
<div class="hero">
  <div class="hero-row">
    <div class="logos"><div class="logo-ring">{isi}</div>{_cincin_dinas(dinas_uri)}</div>
    <div>
      <div class="eyebrow">Dinas Pendidikan dan Kebudayaan &middot; Kabupaten Pesisir Selatan</div>
      <div class="title">Sistem Klasterisasi <span class="grad">Usulan Sarpras Sekolah</span></div>
      <div class="sub">Memetakan pola kebutuhan sarana dan prasarana sekolah dari data POKIR 2026
        dengan algoritma K-Means.</div>
      <div class="chips">{ch}</div>
    </div>
  </div>
  <div class="wave">{gelombang % '#061A2B'}{gelombang.replace("<svg ", "<svg class='b' ") % '#0F766E'}</div>
</div>
<div class="gonjong"></div>"""


def stepper_html(selesai, aktif) -> str:
    nama = ["Unggah data", "Praproses", "Jumlah klaster", "Hasil klaster"]
    bagian = []
    for i, n in enumerate(nama):
        kelas = "done" if selesai[i] else ("now" if i == aktif else "")
        ket = "Selesai" if selesai[i] else ("Sedang dibuka" if i == aktif else "Menunggu")
        tanda = "&#10003;" if selesai[i] else str(i + 1)
        bagian.append(f'<div class="st {kelas}"><div class="dot">{tanda}</div>'
                      f'<div class="lbl">{n}<small>{ket}</small></div></div>')
        if i < len(nama) - 1:
            bagian.append(f'<div class="line {"done" if selesai[i] else ""}"></div>')
    return '<div class="stepper">' + "".join(bagian) + "</div>"


def sec_html(teks: str) -> str:
    return f'<div class="sec">{html.escape(teks)}</div>'


def card_html(no: int, judul: str, isi: str) -> str:
    return (f'<div class="card"><div class="no">{no}</div><h4>{html.escape(judul)}</h4>'
            f'<p>{html.escape(isi)}</p></div>')


def kcard_html(klaster: int, anggota: int, rata: float, rentang: str, jenis: str,
               total_pagu: float, total_semua: float) -> str:
    w = WARNA[(klaster - 1) % len(WARNA)]
    persen = 100 * total_pagu / total_semua if total_semua else 0
    return (f'<div class="kcard" style="--c:{w}"><div class="t">Klaster {klaster}</div>'
            f'<div class="n">{anggota} <small>usulan</small></div>'
            f'<div class="d">Rata-rata pagu <b>Rp{angka(rata, 1)} juta</b><br>'
            f'Rentang <b>Rp{html.escape(rentang)} juta</b><br>'
            f'Dominan: <b>{html.escape(jenis)}</b></div>'
            f'<div class="bar"><i style="width:{persen:.1f}%"></i></div>'
            f'<div class="bar-l">{angka(persen, 1)}% dari total pagu (Rp{angka(total_pagu)} juta)</div></div>')


def css_awal() -> str:
    """Gaya untuk halaman selamat datang dan login (sidebar disembunyikan)."""
    return """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {display:none !important;}
.welcome{position:relative; overflow:hidden; text-align:center; border-radius:28px;
  padding:54px 30px 86px; border:1px solid var(--line);
  background:linear-gradient(125deg,#0A2F4A 0%,#0B4D5E 55%,#0F766E 100%);
  box-shadow:0 18px 50px rgba(0,0,0,.5);}
.welcome::before{content:""; position:absolute; right:-90px; top:-90px; width:380px; height:380px;
  border-radius:50%; background:radial-gradient(circle,rgba(245,196,81,.32),transparent 65%);}
.welcome::after{content:""; position:absolute; left:-120px; bottom:-140px; width:380px; height:380px;
  border-radius:50%; background:radial-gradient(circle,rgba(45,212,191,.22),transparent 65%);}
.welcome > *{position:relative; z-index:1;}
.welcome .logos{justify-content:center; margin-bottom:18px;}
.welcome .logo-ring{ width:118px; height:136px; border-radius:24px;}
.welcome .small{font-size:13px; letter-spacing:2px; text-transform:uppercase; color:#BFE9E4; font-weight:700;}
.welcome .big{font-size:58px; font-weight:800; line-height:1.05; margin:10px 0 6px; color:#fff;}
.welcome .big .grad{background:linear-gradient(90deg,#F5C451,#FDE9A8 55%,#7FF0E1);
  -webkit-background-clip:text; background-clip:text; color:transparent;}
.welcome .lead{font-size:19px; font-weight:600; color:#fff; margin-bottom:10px;}
.welcome .desc{font-size:15px; color:#D5ECEA; max-width:680px; margin:0 auto;}
.welcome .wave{position:absolute; left:0; bottom:0; width:100%; height:44px; overflow:hidden;}
.welcome .wave svg{position:absolute; bottom:0; left:0; width:200%; height:44px; animation:geser 14s linear infinite;}
.welcome .wave svg.b{opacity:.55; animation-duration:22s; animation-direction:reverse;}
.login-judul{font-size:26px; font-weight:800; color:#fff; margin-bottom:2px;}
.login-sub{font-size:13.5px; color:var(--muted); margin-bottom:12px;}
[data-testid="stForm"]{background:var(--card); border:1px solid var(--line) !important;
  border-radius:20px; padding:22px 24px; backdrop-filter:blur(8px);
  box-shadow:0 12px 34px rgba(0,0,0,.35);}
.user-chip{display:inline-block; padding:4px 12px; border-radius:999px; font-size:12.5px; font-weight:600;
  background:rgba(45,212,191,.14); border:1px solid rgba(45,212,191,.45); color:#BFF3EC; margin:4px 0 8px;}
@media (max-width: 640px){
  .welcome{padding:36px 16px 80px;} .welcome .big{font-size:38px;} .welcome .lead{font-size:16px;}
}
/* dua logo mengapit judul: kiri atas dan kanan atas */
.welcome{position:relative;}
.welcome .logos{position:static; display:block; height:0; margin:0;}
.welcome .logos .logo-ring{position:absolute; top:34px; left:34px; margin:0; z-index:3;
  border-radius:50%; transform:rotate(-6deg); transition:transform .35s;}
.welcome .logos .logo-ring + .logo-ring{left:auto; right:34px; transform:rotate(6deg);}
.welcome .logos .logo-ring:hover{transform:rotate(0) scale(1.08);}
.welcome .small{padding:0 120px;}
@media (max-width:760px){
  .welcome .logos{display:flex; height:auto; justify-content:space-between; margin:0 8px 20px;}
  .welcome .logos .logo-ring, .welcome .logos .logo-ring + .logo-ring{position:static;}
  .welcome .small{padding:0;}
}
/* logo tampil langsung tanpa bingkai */
.stApp .logos .logo-ring{background:transparent; border:0; box-shadow:none; border-radius:0;
  animation:none; overflow:visible;}
.stApp .logos .logo-ring::before, .stApp .logos .logo-ring::after{display:none;}
.stApp .logos .logo-ring img{max-width:100%; max-height:100%;
  filter:drop-shadow(0 8px 14px rgba(0,0,0,.45));}
</style>
"""


def welcome_html(logo_uri, dinas_uri=None) -> str:
    logo_uri, dinas_uri = _bening(logo_uri), _bening(dinas_uri)
    isi = f'<img src="{logo_uri}">' if logo_uri else "<span>PS</span>"
    gel = ("<svg viewBox='0 0 1200 44' preserveAspectRatio='none'>"
           "<path d='M0 22 Q150 0 300 22 T600 22 T900 22 T1200 22 V44 H0Z' fill='%s'/></svg>")
    return f"""
<div class="welcome">
  <div class="logos"><div class="logo-ring">{isi}</div>{_cincin_dinas(dinas_uri)}</div>
  <div class="small">Dinas Pendidikan dan Kebudayaan &middot; Kabupaten Pesisir Selatan</div>
  <div class="big"><span class="grad">Selamat Datang</span></div>
  <div class="lead">di Sistem Klasterisasi Usulan Sarana dan Prasarana Sekolah</div>
  <div class="desc">Memetakan pola kebutuhan sarana dan prasarana sekolah dari data POKIR 2026
    dengan algoritma K-Means. Silakan masuk untuk memulai.</div>
  <div class="wave">{gel % '#061A2B'}{gel.replace("<svg ", "<svg class='b' ") % '#0F766E'}</div>
</div>
<div class="gonjong"></div>"""
