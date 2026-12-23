"""Website klasterisasi usulan sarana dan prasarana sekolah (data POKIR) dengan K-Means.
Jalankan:  streamlit run app.py
Berkas yang dibutuhkan satu folder: app.py, logic.py, tema.py, logo.png, logo_tutwuri.png"""
import base64
import html
import time
from pathlib import Path

import pandas as pd
import seaborn as sns
import streamlit as st
from matplotlib.figure import Figure

import auth
import logic as L
import tema

FOLDER = Path(__file__).parent
NAMA_LOGO = ("logo.png", "logo.jpg", "logo.jpeg", "logo.webp")


def _berkas_logo():
    for n in NAMA_LOGO:
        if (FOLDER / n).exists():
            return FOLDER / n
    return None


def _ikon():
    p = _berkas_logo()
    if p is None:
        return None
    try:
        from PIL import Image
        return Image.open(p)
    except Exception:
        return None


st.set_page_config(page_title="Sistem Klasterisasi Usulan POKIR", page_icon=_ikon(), layout="wide")
S = st.session_state

HALAMAN = ["1. Unggah Data", "2. Praproses", "3. Penentuan Jumlah Klaster", "4. Hasil Klaster"]
WARNA = tema.WARNA

# tema gelap bawaan: dibuat otomatis bila belum ada (berlaku setelah website dijalankan ulang)
try:
    cfg = FOLDER / ".streamlit" / "config.toml"
    if not cfg.exists():
        cfg.parent.mkdir(exist_ok=True)
        cfg.write_text(tema.CONFIG_TOML, encoding="utf-8")
except Exception:
    pass


# ------------------------------------------------------------------ pembantu
def logo_dinas_uri():
    p = FOLDER / "logo_tutwuri.png"
    if not p.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def logo_uri():
    p = _berkas_logo()
    if p is None:
        return None
    mime = {"png": "image/png", "webp": "image/webp"}.get(p.suffix[1:].lower(), "image/jpeg")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def interpretasi_silhouette(s: float) -> str:
    if s >= 0.71:
        return "struktur klaster kuat"
    if s >= 0.51:
        return "struktur klaster wajar"
    if s >= 0.26:
        return "struktur klaster lemah"
    return "tidak ada struktur yang berarti"


def judul_bagian(teks: str):
    st.markdown(tema.sec_html(teks), unsafe_allow_html=True)


def gaya_grafik(fig: Figure, ax, terang: bool):
    """Grafik gelap (serasi dengan tampilan) atau terang (untuk dokumen cetak)."""
    if terang:
        return
    bg, fg = "#0B2236", "#D5E6EC"
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    for sp in ax.spines.values():
        sp.set_color("#3B566A")
    ax.tick_params(colors=fg)
    ax.xaxis.label.set_color(fg)
    ax.yaxis.label.set_color(fg)
    ax.title.set_color("#FFFFFF")
    ax.grid(color="white", alpha=0.12)
    leg = ax.get_legend()
    if leg:
        leg.get_frame().set_facecolor(bg)
        leg.get_frame().set_edgecolor("#3B566A")
        for tx in leg.get_texts():
            tx.set_color(fg)
        if leg.get_title():
            leg.get_title().set_color(fg)


def gambar_elbow(t: pd.DataFrame, terang: bool, k_sorot=None) -> Figure:
    fig = Figure(figsize=(6.5, 4))
    ax = fig.subplots()
    ax.plot(t["k"], t["WCSS"], marker="o", color="#0F766E" if terang else WARNA[0], lw=2.2,
            mfc="#F5C451" if not terang else None)
    if k_sorot is not None:
        ax.axvline(k_sorot, ls="--", color="gray")
    ax.set_xlabel("Jumlah klaster (k)")
    ax.set_ylabel("WCSS")
    ax.set_title("Grafik Elbow")
    ax.grid(alpha=0.3)
    gaya_grafik(fig, ax, terang)
    fig.tight_layout()
    return fig


def gambar_sebaran(res: dict, terang: bool) -> Figure:
    Z, C, var = L.proyeksi_pca(res["X"], res["centers_raw"])
    fig = Figure(figsize=(6.5, 5))
    ax = fig.subplots()
    palet = (["#0F766E", "#D97706", "#2563EB", "#9333EA", "#DC2626",
              "#65A30D", "#0891B2", "#DB2777", "#4B5563", "#CA8A04"] if terang else WARNA)
    sns.scatterplot(x=Z[:, 0], y=Z[:, 1], hue=res["label"].astype(str),
                    hue_order=[str(i) for i in range(1, res["k"] + 1)],
                    palette=palet[:res["k"]], s=60, ax=ax)
    ax.scatter(C[:, 0], C[:, 1], c="black" if terang else "white", marker="X", s=130,
               edgecolors="black", label="Centroid")
    ax.set_xlabel(f"PC1 ({var[0] * 100:.1f}%)")
    ax.set_ylabel(f"PC2 ({var[1] * 100:.1f}%)")
    ax.set_title(f"Sebaran Klaster (proyeksi PCA, k = {res['k']})")
    ax.legend(title="Klaster", fontsize=8)
    ax.grid(alpha=0.3)
    gaya_grafik(fig, ax, terang)
    fig.tight_layout()
    return fig


def butuh_data() -> bool:
    if "df" not in S:
        st.warning("Belum ada data. Unggah berkas di halaman **1. Unggah Data** terlebih dahulu.")
        return False
    return True


def siapkan_praproses():
    S["pre"], S["info"] = L.praproses(S["df"])


def kartu_klaster(kar: pd.DataFrame):
    total = float(kar["Total Pagu (Rp juta)"].sum())
    for awal in range(0, len(kar), 3):
        kolom = st.columns(3)
        for kol, (_, r) in zip(kolom, kar.iloc[awal:awal + 3].iterrows()):
            kol.markdown(tema.kcard_html(
                int(r["Klaster"]), int(r["Anggota"]), float(r["Rata-rata Pagu (Rp juta)"]),
                str(r["Rentang Pagu (Rp juta)"]), str(r["Jenis Usulan Dominan"]),
                float(r["Total Pagu (Rp juta)"]), total), unsafe_allow_html=True)


def chip_ringkas() -> list:
    chips = ["Metode <b>K-Means</b>", "Data <b>POKIR 2026</b>"]
    if "df" in S:
        d = S["df"]
        chips = [f"<b>{len(d)}</b> usulan", f"<b>{d['Kecamatan'].nunique()}</b> kecamatan",
                 f"Total pagu <b>Rp{tema.angka(d['Pagu'].sum())}</b> juta"]
    if "hasil" in S:
        chips += [f"k = <b>{S['hasil']['k']}</b>", f"Silhouette <b>{tema.angka(S['hasil']['silhouette'], 3)}</b>"]
    return chips


# ----------------------------------------------------------------- tampilan awal
st.markdown(tema.css(), unsafe_allow_html=True)
try:  # bahasa halaman = Indonesia agar peramban tidak menawarkan terjemahan otomatis
    import streamlit.components.v1 as components
    components.html("<script>const d=window.parent.document.documentElement;"
                    "d.lang='id';d.setAttribute('translate','no');</script>", height=0)
except Exception:
    pass

LOGO = logo_uri()
LOGO_DINAS = logo_dinas_uri()

# ----------------------------------------------------------------- login
try:
    _pengguna = st.secrets["users"]
except Exception:
    _pengguna = None
AKUN = auth.muat_akun(_pengguna)
MAKS_GAGAL = 5


def halaman_awal():
    """Halaman selamat datang, lalu halaman login. Sidebar disembunyikan."""
    st.markdown(tema.css_awal(), unsafe_allow_html=True)
    if S.get("tahap", "selamat") == "selamat":
        st.markdown(tema.welcome_html(LOGO, LOGO_DINAS), unsafe_allow_html=True)
        _, tengah, _ = st.columns([1, 1, 1])
        if tengah.button("Masuk ke Sistem", type="primary", use_container_width=True):
            S["tahap"] = "login"
            st.rerun()
        judul_bagian("Yang dapat Anda lakukan")
        k1, k2, k3 = st.columns(3)
        k1.markdown(tema.card_html(1, "Unggah data usulan", "Unggah berkas POKIR dalam format Excel "
                                   "atau CSV, lalu periksa isinya."), unsafe_allow_html=True)
        k2.markdown(tema.card_html(2, "Kelompokkan dengan K-Means", "Tentukan jumlah klaster dengan "
                                   "metode Elbow, lalu jalankan K-Means."), unsafe_allow_html=True)
        k3.markdown(tema.card_html(3, "Baca dan unduh hasil", "Lihat karakteristik tiap klaster "
                                   "dan simpan hasilnya dalam PDF."), unsafe_allow_html=True)
    else:
        st.markdown(tema.hero_html(LOGO, ["Metode <b>K-Means</b>", "Data <b>POKIR 2026</b>"],
                                   LOGO_DINAS),
                    unsafe_allow_html=True)
        _, tengah, _ = st.columns([1, 1.4, 1])
        with tengah:
            st.markdown('<div class="login-judul">Masuk ke Sistem</div>'
                        '<div class="login-sub">Gunakan akun yang diberikan oleh peneliti.</div>',
                        unsafe_allow_html=True)
            if S.get("gagal", 0) >= MAKS_GAGAL:
                st.error("Terlalu banyak percobaan masuk yang gagal. Muat ulang halaman untuk mencoba lagi.")
            else:
                with st.form("form_login"):
                    nama = st.text_input("Nama pengguna")
                    sandi = st.text_input("Kata sandi", type="password")
                    kirim = st.form_submit_button("Masuk", type="primary", use_container_width=True)
                if kirim:
                    tampil = auth.verifikasi(nama, sandi, AKUN)
                    if tampil:
                        S["auth"], S["user"], S["sambut"], S["gagal"] = True, tampil, True, 0
                        st.rerun()
                    S["gagal"] = S.get("gagal", 0) + 1
                    time.sleep(1)
                    st.error("Nama pengguna atau kata sandi salah.")
            if st.button("Kembali ke halaman awal"):
                S["tahap"] = "selamat"
                st.rerun()
    st.markdown('<div class="gonjong"></div><div class="foot">Implementasi Data Mining K-Means untuk '
                'Klasterisasi Kebutuhan Sarana dan Prasarana Sekolah<br>Data POKIR Dinas Pendidikan dan '
                'Kebudayaan Kabupaten Pesisir Selatan Tahun 2026</div>', unsafe_allow_html=True)


if not S.get("auth"):
    halaman_awal()
    st.stop()
if S.pop("sambut", False):
    try:
        st.toast(f"Selamat datang, {S['user']}!")
    except Exception:
        pass
isi_logo = f'<img src="{LOGO}">' if LOGO else "<span>PS</span>"
st.sidebar.markdown(
    f'<div class="sb-brand"><div class="sb-logo">{isi_logo}</div>'
    + (f'<div class="sb-logo"><img src="{LOGO_DINAS}"></div>' if LOGO_DINAS else "") + '<div>'
    '<div class="sb-title">Sistem Klasterisasi<br>Usulan POKIR</div></div></div>'
    '<div class="sb-sub">Dinas Pendidikan dan Kebudayaan<br>Kabupaten Pesisir Selatan</div>',
    unsafe_allow_html=True)
st.sidebar.markdown(f'<span class="user-chip">Masuk sebagai {html.escape(str(S["user"]))}</span>',
                    unsafe_allow_html=True)
if st.sidebar.button("Keluar"):
    S.clear()
    st.rerun()
halaman = st.sidebar.radio("Menu", HALAMAN)
with st.sidebar.expander("Pengaturan lanjutan"):
    atribut = st.multiselect(
        "Atribut yang dipakai pada K-Means", L.ATTR, default=L.ATTR,
        help="Bawaan: keempat atribut. Pengurangan atribut hanya untuk pengujian, "
             "misalnya contoh perhitungan manual (Jenjang dan Pagu).")
    terang = st.checkbox("Grafik berlatar terang (untuk dokumen cetak)", value=False)
if len(atribut) < 2:
    st.sidebar.error("Pilih minimal dua atribut.")
    st.stop()
if S.get("atribut") != atribut:
    S["atribut"] = list(atribut)
    S.pop("elbow", None)
    S.pop("hasil", None)

aktif = HALAMAN.index(halaman)
st.markdown(tema.hero_html(LOGO, chip_ringkas(), LOGO_DINAS), unsafe_allow_html=True)
st.markdown(tema.stepper_html([("df" in S), ("pre" in S), ("elbow" in S), ("hasil" in S)], aktif),
            unsafe_allow_html=True)

# ------------------------------------------------------------------- halaman 1
if halaman == HALAMAN[0]:
    judul_bagian("1. Unggah Data")
    st.write("Unggah berkas Excel (.xlsx) atau CSV berisi usulan. Kolom yang dibutuhkan: "
             "**Usulan, Jenis Usulan, Jenjang, Kecamatan, Pagu**. Pagu boleh dalam rupiah "
             "penuh atau juta rupiah.")
    berkas = st.file_uploader("Berkas data usulan", type=["xlsx", "csv"])
    if berkas is not None:
        try:
            df = L.muat_data(berkas.getvalue(), berkas.name)
        except L.DataError as e:
            st.error(f"Berkas tidak dapat diproses: {e}")
            for k in ("df", "pre", "info", "elbow", "hasil", "sig"):
                S.pop(k, None)
        else:
            baru = S.get("sig") != (berkas.name, len(berkas.getvalue()))
            S["df"] = df
            S["sig"] = (berkas.name, len(berkas.getvalue()))
            for k in ("elbow", "hasil"):
                S.pop(k, None)
            siapkan_praproses()
            if baru:
                st.rerun()  # perbarui banner dan indikator langkah
            st.success(f"{len(df)} usulan berhasil dibaca.")
    if "df" in S:
        df = S["df"]
        a, b, c = st.columns(3)
        a.metric("Jumlah usulan", len(df))
        b.metric("Total pagu (Rp juta)", tema.angka(df["Pagu"].sum()))
        c.metric("Jumlah kecamatan", df["Kecamatan"].nunique())
        judul_bagian("Pratinjau data")
        st.dataframe(df.rename(columns={"Pagu": "Pagu (Rp juta)"}),
                     use_container_width=True, hide_index=True)
    else:
        judul_bagian("Cara menggunakan")
        k1, k2, k3 = st.columns(3)
        k1.markdown(tema.card_html(1, "Unggah dan periksa", "Unggah berkas usulan. Sistem memeriksa "
                                   "kolom dan nilainya."), unsafe_allow_html=True)
        k2.markdown(tema.card_html(2, "Tentukan jumlah klaster", "Lihat grafik Elbow beserta "
                                   "Silhouette dan DBI untuk memilih k."), unsafe_allow_html=True)
        k3.markdown(tema.card_html(3, "Baca hasil", "Lihat karakteristik tiap klaster dan "
                                   "unduh hasilnya dalam PDF."), unsafe_allow_html=True)

# ------------------------------------------------------------------- halaman 2
elif halaman == HALAMAN[1]:
    judul_bagian("2. Praproses Data")
    if butuh_data():
        if "pre" not in S:
            siapkan_praproses()
        pre, info = S["pre"], S["info"]
        st.write("Tiga atribut kategorikal diberi skor berjenjang, lalu keempat atribut "
                 "dinormalisasi Min-Max ke rentang 0 sampai 1 sehingga setiap usulan diwakili "
                 "empat variabel numerik.")
        k1, k2 = st.columns(2)
        with k1:
            judul_bagian("Skor jenis usulan")
            st.caption("Diurutkan dari rata-rata pagu terkecil ke terbesar.")
            sj = pd.DataFrame({
                "Jenis Usulan": list(info["skor_jenis"].keys()),
                "Rata-rata Pagu (Rp juta)": info["rata_jenis"].round(1).values,
                "Skor": list(info["skor_jenis"].values())})
            st.dataframe(sj, hide_index=True, use_container_width=True)
        with k2:
            judul_bagian("Skor jenjang dan kecamatan")
            st.caption("Jenjang: PAUD/TK = 1, SD = 2, SMP = 3. Kecamatan: 1 sampai 3 usulan = 1, "
                       "4 sampai 7 = 2, 8 atau lebih = 3.")
            kec = (pre.groupby("Kecamatan").agg(Jumlah=("No", "count"), Skor=("Skor Kecamatan", "first"))
                   .sort_values("Jumlah", ascending=False).reset_index())
            st.dataframe(kec, hide_index=True, use_container_width=True)
        judul_bagian("Data hasil praproses")
        kolom = ["No", "Usulan", "Skor Jenis", "Skor Jenjang", "Skor Kecamatan", "Pagu"] + \
                [f"{a} (norm)" for a in L.ATTR]
        st.dataframe(pre[kolom].round(3), hide_index=True, use_container_width=True)
        norm = pre[[f"{a} (norm)" for a in L.ATTR]]
        if norm.min().min() >= 0 and norm.max().max() <= 1:
            st.success("Seluruh nilai normalisasi berada pada rentang 0 sampai 1.")

# ------------------------------------------------------------------- halaman 3
elif halaman == HALAMAN[2]:
    judul_bagian("3. Penentuan Jumlah Klaster")
    if butuh_data():
        if "pre" not in S:
            siapkan_praproses()
        st.write("Metode Elbow menjalankan K-Means untuk k = 2 sampai 10 dan menghitung WCSS. "
                 "Hasilnya dikonfirmasi dengan Silhouette Coefficient dan Davies-Bouldin Index (DBI).")
        if st.button("Jalankan Elbow", type="primary"):
            with st.spinner("Menghitung..."):
                S["elbow"] = L.elbow(L.matriks(S["pre"], atribut))
            st.rerun()  # perbarui indikator langkah
        if "elbow" in S:
            t = S["elbow"]
            kiri, kanan = st.columns([3, 2])
            with kiri:
                st.pyplot(gambar_elbow(t, terang))
            with kanan:
                tampil = t.round(3).copy()
                tampil.insert(0, "No", range(1, len(tampil) + 1))
                st.dataframe(tampil, hide_index=True, use_container_width=True)
            st.info("Titik siku adalah k tempat penurunan WCSS mulai melandai. Silhouette yang "
                    "tinggi dan DBI yang rendah mendukung pilihan k. Bila ketiganya tidak sejalan, "
                    "pilih k yang menyeimbangkan kekompakan klaster dan kemudahan interpretasi.")

# ------------------------------------------------------------------- halaman 4
else:
    judul_bagian("4. Hasil Klaster")
    if butuh_data():
        if "pre" not in S:
            siapkan_praproses()
        n = len(S["pre"])
        k_maks = max(2, min(10, n - 1))
        kk, kb = st.columns([3, 1])
        k = kk.slider("Jumlah klaster (k)", 2, k_maks, min(6, k_maks))
        kb.write("")
        if kb.button("Jalankan K-Means", type="primary"):
            with st.spinner("Menghitung..."):
                S["hasil"] = L.jalankan_kmeans(S["pre"], S["info"], atribut, k)
            st.rerun()  # perbarui banner dan indikator langkah
        res = S.get("hasil")
        if res is not None and res["k"] != k:
            st.caption(f"Menampilkan hasil untuk k = {res['k']}. Tekan **Jalankan K-Means** "
                       f"untuk k = {k}.")
        if res is not None:
            a, b, c, d = st.columns(4)
            a.metric("Jumlah klaster", res["k"])
            b.metric("WCSS", tema.angka(res["wcss"], 3))
            c.metric("Silhouette", tema.angka(res["silhouette"], 3))
            d.metric("DBI", tema.angka(res["dbi"], 3))
            st.write(f"Algoritma konvergen pada iterasi ke-{res['iterasi']}. Silhouette Coefficient "
                     f"{tema.angka(res['silhouette'], 3)} termasuk **{interpretasi_silhouette(res['silhouette'])}**.")

            kar = L.karakteristik(res["hasil"])
            t1, t2, t3, t4 = st.tabs(["Ringkasan", "Karakteristik dan Centroid", "Sebaran", "Daftar Usulan"])
            with t1:
                kartu_klaster(kar)
            with t2:
                judul_bagian("Karakteristik klaster")
                kt = kar.copy()
                kt.insert(0, "No", range(1, len(kt) + 1))
                st.dataframe(kt, hide_index=True, use_container_width=True)
                judul_bagian("Centroid")
                cn = res["centroid_norm"].round(3).add_suffix(" (norm)")
                ca = res["centroid_asli"].round(2).add_suffix(" (skala asli)")
                st.dataframe(pd.concat([cn, ca], axis=1).reset_index(), hide_index=True,
                             use_container_width=True)
            with t3:
                st.pyplot(gambar_sebaran(res, terang))
            with t4:
                h = res["hasil"]
                for c_id, g in h.groupby("Klaster"):
                    with st.expander(f"Klaster {c_id} ({len(g)} usulan)"):
                        st.dataframe(g[["No", "Usulan", "Jenis", "Jenjang", "Kecamatan", "Pagu"]]
                                     .rename(columns={"Pagu": "Pagu (Rp juta)"}),
                                     hide_index=True, use_container_width=True)

            st.download_button(
                "Unduh hasil (PDF)", data=L.ke_pdf(res, S.get("elbow")), type="primary",
                file_name="Hasil_Klasterisasi_POKIR.pdf",
                mime="application/pdf")
            st.caption("Klaster hanya menunjukkan kemiripan karakteristik usulan dan bukan "
                       "label prioritas. Penentuan usulan yang disetujui tetap menjadi "
                       "kewenangan Dinas Pendidikan dan Kebudayaan.")

st.markdown('<div class="gonjong"></div><div class="foot">Implementasi Data Mining K-Means untuk '
            'Klasterisasi Kebutuhan Sarana dan Prasarana Sekolah<br>Data POKIR Dinas Pendidikan dan '
            'Kebudayaan Kabupaten Pesisir Selatan Tahun 2026</div>', unsafe_allow_html=True)
