"""Logika klasterisasi usulan POKIR (praproses, Elbow, K-Means, evaluasi).
Dipisah dari tampilan (app.py) agar mudah diuji."""
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
from PIL import Image as PILImage, ImageDraw
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import davies_bouldin_score, silhouette_samples, silhouette_score

N_INIT = 100
SEED = 42
ATTR = ["Jenis", "Jenjang", "Kecamatan", "Pagu"]
JENJANG_SKOR = {"PAUD/TK": 1, "SD": 2, "SMP": 3}
JENJANG_ALIAS = {
    "PAUD": "PAUD/TK", "TK": "PAUD/TK", "KB": "PAUD/TK", "PAUD/TK": "PAUD/TK",
    "TK/PAUD": "PAUD/TK", "PAUD / TK": "PAUD/TK", "SD": "SD", "SDN": "SD",
    "SMP": "SMP", "SMPN": "SMP",
}


class DataError(Exception):
    """Kesalahan format atau isi berkas data."""


# ----------------------------------------------------------------- unggah data
def _baca_mentah(isi: bytes, nama: str) -> pd.DataFrame:
    nama = nama.lower()
    try:
        if nama.endswith(".xlsx"):
            return pd.read_excel(io.BytesIO(isi), sheet_name=0, header=None)
        if nama.endswith(".csv"):
            for enc in ("utf-8-sig", "latin-1"):
                try:
                    return pd.read_csv(io.BytesIO(isi), header=None, sep=None,
                                       engine="python", encoding=enc)
                except UnicodeDecodeError:
                    continue
    except Exception as e:  # berkas rusak
        raise DataError(f"Berkas tidak dapat dibaca: {e}")
    raise DataError("Format berkas harus Excel (.xlsx) atau CSV (.csv).")


def _cari_header(mentah: pd.DataFrame) -> int:
    for i in range(min(len(mentah), 30)):
        v = [str(x).strip().lower() for x in mentah.iloc[i].tolist() if pd.notna(x)]
        if any(s.startswith("usulan") for s in v) and any(s.startswith("pagu") for s in v):
            return i
    raise DataError("Baris judul kolom tidak ditemukan. Berkas harus memuat kolom "
                    "Usulan, Jenis Usulan, Jenjang, Kecamatan, dan Pagu.")


def muat_data(isi: bytes, nama: str) -> pd.DataFrame:
    """Membaca berkas, memeriksa kolom dan nilai, lalu mengembalikan tabel bersih
    dengan kolom Usulan, Jenis, Jenjang, Kecamatan, Pagu (Rp juta)."""
    mentah = _baca_mentah(isi, nama)
    h = _cari_header(mentah)
    df = mentah.iloc[h + 1:].copy()
    df.columns = [str(c).strip() for c in mentah.iloc[h]]
    peta = {}
    for c in df.columns:
        n = c.lower()
        for kunci, awalan in (("Usulan", "usulan"), ("Jenis", "jenis"), ("Jenjang", "jenjang"),
                              ("Kecamatan", "kecamatan"), ("Pagu", "pagu")):
            if n.startswith(awalan) and kunci not in peta:
                peta[kunci] = c
    hilang = [k for k in ("Usulan", "Jenis", "Jenjang", "Kecamatan", "Pagu") if k not in peta]
    if hilang:
        raise DataError("Kolom tidak ditemukan: " + ", ".join(hilang))
    df = df[[peta[k] for k in peta]].copy()
    df.columns = list(peta.keys())
    df = df.dropna(how="all")
    # baris rekap (TOTAL/JUMLAH) bukan usulan
    rekap = df["Usulan"].astype(str).str.strip().str.lower().str.match(r"^(total|jumlah)\b")
    df = df[~rekap].reset_index(drop=True)
    if df.empty:
        raise DataError("Berkas tidak berisi data usulan.")

    for k in ("Usulan", "Jenis", "Jenjang", "Kecamatan"):
        df[k] = df[k].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    kosong = [k for k in ("Usulan", "Jenis", "Jenjang", "Kecamatan") if df[k].isna().any()]
    if kosong:
        raise DataError("Ada nilai kosong pada kolom: " + ", ".join(kosong))

    # satu penulisan baku untuk kategori yang sama (abaikan huruf besar/kecil)
    for k in ("Jenis", "Kecamatan"):
        baku = {}
        for v in df[k]:
            baku.setdefault(v.lower(), v)
        df[k] = df[k].str.lower().map(baku)

    df["Jenjang"] = df["Jenjang"].str.upper().map(lambda s: JENJANG_ALIAS.get(s, s))
    salah = sorted(set(df["Jenjang"]) - set(JENJANG_SKOR))
    if salah:
        raise DataError("Jenjang tidak dikenal: " + ", ".join(salah)
                        + ". Gunakan PAUD/TK, SD, atau SMP.")

    pagu = pd.to_numeric(df["Pagu"], errors="coerce")
    if pagu.isna().any():
        raise DataError("Kolom Pagu harus berisi angka.")
    if pagu.median() > 100_000:  # rupiah penuh -> juta
        pagu = pagu / 1_000_000
    df["Pagu"] = pagu.astype(float)
    df = df.astype({"Usulan": str, "Jenis": str, "Jenjang": str, "Kecamatan": str})
    df.insert(0, "No", range(1, len(df) + 1))
    return df


# -------------------------------------------------------------------- praproses
def praproses(df: pd.DataFrame):
    """Memberi skor pada tiga atribut kategorikal lalu normalisasi Min-Max."""
    d = df.copy()
    rata = d.groupby("Jenis")["Pagu"].mean().sort_values(kind="mergesort")
    skor_jenis = {j: i + 1 for i, j in enumerate(rata.index)}
    d["Skor Jenis"] = d["Jenis"].map(skor_jenis)
    d["Skor Jenjang"] = d["Jenjang"].map(JENJANG_SKOR)
    jml = d["Kecamatan"].map(d["Kecamatan"].value_counts())
    d["Skor Kecamatan"] = np.where(jml <= 3, 1, np.where(jml <= 7, 2, 3))

    n_jenis = len(skor_jenis)
    pmin, pmax = d["Pagu"].min(), d["Pagu"].max()
    batas = {
        "Jenis": (1, max(n_jenis, 2)), "Jenjang": (1, 3), "Kecamatan": (1, 3),
        "Pagu": (pmin, pmax if pmax > pmin else pmin + 1),
    }
    sumber = {"Jenis": "Skor Jenis", "Jenjang": "Skor Jenjang",
              "Kecamatan": "Skor Kecamatan", "Pagu": "Pagu"}
    for a in ATTR:
        lo, hi = batas[a]
        d[f"{a} (norm)"] = ((d[sumber[a]] - lo) / (hi - lo)).astype(float)
    info = {"skor_jenis": skor_jenis, "batas": batas, "rata_jenis": rata}
    return d, info


def matriks(pre: pd.DataFrame, atribut) -> np.ndarray:
    return pre[[f"{a} (norm)" for a in atribut]].to_numpy(dtype=float)


# ----------------------------------------------------------------------- Elbow
def _km(X, k):
    return KMeans(n_clusters=k, init="random", n_init=N_INIT, random_state=SEED).fit(X)


def elbow(X: np.ndarray, k_min=2, k_max=10) -> pd.DataFrame:
    k_max = min(k_max, len(X) - 1)
    baris = []
    for k in range(k_min, k_max + 1):
        m = _km(X, k)
        baris.append({"k": k, "WCSS": m.inertia_,
                      "Silhouette": silhouette_score(X, m.labels_),
                      "DBI": davies_bouldin_score(X, m.labels_)})
    t = pd.DataFrame(baris)
    t["Penurunan WCSS (%)"] = (t["WCSS"].shift(1) - t["WCSS"]) / t["WCSS"].shift(1) * 100
    return t[["k", "WCSS", "Penurunan WCSS (%)", "Silhouette", "DBI"]]


# --------------------------------------------------------------------- K-Means
def jalankan_kmeans(pre: pd.DataFrame, info: dict, atribut, k: int) -> dict:
    X = matriks(pre, atribut)
    m = _km(X, k)
    urut = pd.Series(pre["Pagu"].to_numpy()).groupby(m.labels_).mean().sort_values().index
    peta = {lama: baru + 1 for baru, lama in enumerate(urut)}
    label = np.array([peta[x] for x in m.labels_])

    pusat = pd.DataFrame(m.cluster_centers_, columns=atribut)
    pusat.index = [peta[i] for i in range(k)]
    pusat = pusat.sort_index()
    asli = pusat.copy()
    for a in atribut:
        lo, hi = info["batas"][a]
        asli[a] = pusat[a] * (hi - lo) + lo
    pusat.index.name = asli.index.name = "Klaster"

    sil_i = silhouette_samples(X, label)
    hasil = pre.copy()
    hasil["Klaster"] = label
    hasil["Silhouette"] = sil_i
    return {
        "X": X, "label": label, "hasil": hasil, "k": k,
        "centroid_norm": pusat, "centroid_asli": asli,
        "wcss": m.inertia_, "iterasi": int(m.n_iter_),
        "silhouette": silhouette_score(X, label),
        "dbi": davies_bouldin_score(X, label),
        "sil_klaster": pd.Series(sil_i).groupby(label).mean(),
        "centers_raw": m.cluster_centers_[np.argsort([peta[i] for i in range(k)])],
    }


def _dominan(s: pd.Series) -> str:
    vc = s.value_counts()
    teratas = vc[vc == vc.iloc[0]]
    return " / ".join(f"{i} ({n})" for i, n in teratas.items())


def karakteristik(hasil: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for c, g in hasil.groupby("Klaster"):
        baris.append({
            "Klaster": c, "Anggota": len(g),
            "Total Pagu (Rp juta)": g["Pagu"].sum(),
            "Rata-rata Pagu (Rp juta)": round(g["Pagu"].mean(), 1),
            "Rentang Pagu (Rp juta)": f"{g['Pagu'].min():.0f} - {g['Pagu'].max():.0f}",
            "Jenis Usulan Dominan": _dominan(g["Jenis"]),
            "Jenjang Dominan": _dominan(g["Jenjang"]),
            "Kecamatan Dominan": _dominan(g["Kecamatan"]),
        })
    return pd.DataFrame(baris)


def proyeksi_pca(X: np.ndarray, pusat: np.ndarray):
    p = PCA(n_components=2, random_state=0).fit(X)
    return p.transform(X), p.transform(pusat), p.explained_variance_ratio_


# ----------------------------------------------------------------------- unduh
def _fmt(v) -> str:
    """Angka gaya Indonesia; nilai kosong menjadi tanda strip."""
    if isinstance(v, (float, np.floating)):
        if pd.isna(v):
            return "-"
        teks = f"{v:,.3f}".rstrip("0").rstrip(".")
        return teks.translate(str.maketrans(",.", ".,"))
    return str(v)


def _logo_kop():
    """Logo daerah (logo.png/jpg di folder aplikasi), latar putih di tepinya dibuang."""
    for nama in ("logo.png", "logo.jpg", "logo.jpeg"):
        p = Path(__file__).with_name(nama)
        if p.exists():
            im = PILImage.open(p).convert("RGBA")
            w, h = im.size
            for titik in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                r, g, b, a = im.getpixel(titik)
                if a and min(r, g, b) > 225:
                    ImageDraw.floodfill(im, titik, (255, 255, 255, 0), thresh=60)
            buf = io.BytesIO()
            im.crop(im.getbbox()).save(buf, "PNG")
            return ImageReader(buf)
    return None


def _kop(kanvas, doc):
    """Kop surat di halaman pertama."""
    lebar, tinggi = doc.pagesize
    tengah = lebar / 2 + 24
    logo = _logo_kop()
    if logo:
        kanvas.drawImage(logo, 60, tinggi - 108, width=70, height=80,
                         preserveAspectRatio=True, mask="auto")
    for teks, font, ukuran, turun in (
            ("PEMERINTAH KABUPATEN PESISIR SELATAN", "Times-Bold", 15, 40),
            ("DINAS PENDIDIKAN", "Times-Bold", 18, 60),
            ("Alamat: Jl. H. Agus Salim Painan  Telp: (0756) 21602", "Times-Bold", 11, 76),
            ("Posel: dinaspendidikan@pesisirselatankab.go.id / diknaspessel@yahoo.co.id",
             "Times-Roman", 11, 90),
            ("Laman: http://disdikbud.pesisirselatan.go.id", "Times-Roman", 11, 104)):
        kanvas.setFont(font, ukuran)
        kanvas.drawCentredString(tengah, tinggi - turun, teks)
    for tebal, turun in ((2.5, 113), (0.7, 117)):
        kanvas.setLineWidth(tebal)
        kanvas.line(36, tinggi - turun, lebar - 36, tinggi - turun)


def ke_pdf(res: dict, tabel_elbow: pd.DataFrame | None) -> bytes:
    """Laporan PDF (A4 mendatar): evaluasi, karakteristik, centroid, Elbow, daftar usulan."""
    gaya = getSampleStyleSheet()
    gaya["Heading2"].keepWithNext = gaya["Heading3"].keepWithNext = 1
    sel = ParagraphStyle("sel", parent=gaya["Normal"], fontSize=8, leading=10)
    kepala = ParagraphStyle("kepala", parent=sel, fontName="Helvetica-Bold", textColor=colors.white)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=36, rightMargin=36,
                            topMargin=36, bottomMargin=36,
                            title="Hasil Klasterisasi Usulan POKIR")

    def tabel(df: pd.DataFrame, bobot):
        data = [[Paragraph(escape(str(c)), kepala) for c in df.columns]]
        for baris in df.itertuples(index=False, name=None):
            data.append([Paragraph(escape(_fmt(v)), sel) for v in baris])
        lebar = [doc.width * b / sum(bobot) for b in bobot]
        t = Table(data, colWidths=lebar, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#94A3B8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return t

    h = res["hasil"]
    judul = lambda teks: Paragraph(teks, gaya["Heading2"])
    tengah = ParagraphStyle("tengah", parent=gaya["Normal"], alignment=1)
    isi = [Spacer(1, 92),  # ruang untuk kop
           Paragraph("Hasil Klasterisasi Usulan Sarana dan Prasarana Sekolah", gaya["Title"]),
           Paragraph("Data POKIR Dinas Pendidikan Kabupaten Pesisir Selatan", tengah),
           Spacer(1, 8), judul("Evaluasi Klaster")]
    ringkas = pd.DataFrame({
        "Ukuran": ["Jumlah usulan", "Jumlah klaster (k)", "WCSS", "Iterasi",
                   "Silhouette Coefficient", "Davies-Bouldin Index"],
        "Nilai": pd.Series([len(h), res["k"], float(res["wcss"]), res["iterasi"],
                            float(res["silhouette"]), float(res["dbi"])], dtype=object)})
    isi.append(tabel(ringkas, [2, 6]))
    isi += [judul("Karakteristik Klaster"),
            tabel(karakteristik(h), [5, 6, 7, 8, 8, 14, 10, 14])]

    atribut = list(res["centroid_norm"].columns)
    pusat = pd.concat([res["centroid_norm"].round(3).add_suffix(" (norm)"),
                       res["centroid_asli"].round(2).add_suffix(" (asli)")], axis=1).reset_index()
    isi += [judul("Centroid"), tabel(pusat, [2] + [3] * (2 * len(atribut)))]
    if tabel_elbow is not None:
        isi += [judul("Metode Elbow"), tabel(tabel_elbow, [1, 2, 3, 2, 2])]

    isi += [PageBreak(), judul("Daftar Usulan per Klaster")]
    kolom = ["No", "Usulan", "Jenis", "Jenjang", "Kecamatan", "Pagu"]
    for c, g in h.groupby("Klaster"):
        daftar = g.sort_values("No")[kolom].rename(columns={"Pagu": "Pagu (Rp juta)"})
        isi += [Paragraph(f"Klaster {c} ({len(g)} usulan)", gaya["Heading3"]),
                tabel(daftar, [3, 25, 14, 7, 12, 7])]
    ttd = ParagraphStyle("ttd", parent=gaya["Normal"], fontName="Times-Roman",
                         fontSize=11, leading=14)
    blok = Table([["", [Paragraph("Pesisir Selatan, ........................", ttd),
                        Paragraph("Kepala Dinas,", ttd), Spacer(1, 56),
                        Paragraph("<u><b>SALIM MUHAIMIN, S.Pd, M.Si</b></u>", ttd),
                        Paragraph("Pembina Utama Muda (IV/c)", ttd),
                        Paragraph("NIP. 19701107 199702 1 003", ttd)]]],
                 colWidths=[doc.width - 230, 230])
    catatan = Paragraph(
        "Klaster hanya menunjukkan kemiripan karakteristik usulan dan bukan label prioritas.",
        gaya["Italic"])
    isi += [KeepTogether([Spacer(1, 10), catatan, Spacer(1, 18), blok])]

    def nomor(kanvas, d):
        kanvas.setFont("Helvetica", 8)
        kanvas.drawRightString(d.pagesize[0] - 36, 20, f"Halaman {d.page}")

    def pertama(kanvas, d):
        _kop(kanvas, d)
        nomor(kanvas, d)

    doc.build(isi, onFirstPage=pertama, onLaterPages=nomor)
    return buf.getvalue()
