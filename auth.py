"""Autentikasi sederhana untuk website klasterisasi (tanpa basis data).
Kata sandi disimpan sebagai hash PBKDF2-SHA256, tidak pernah sebagai teks biasa.
Akun bawaan dapat diganti lewat Streamlit Secrets (lihat README di bawah)."""
import hashlib
import hmac

GARAM = b"pokir-pessel-2026"
ITERASI = 120_000

# nama pengguna -> (nama tampilan, hash kata sandi)
AKUN_BAWAAN = {
    "peneliti": ("Peneliti", "66f2a18e758ebe986ddfd69051006ff4e136707186846468271aef2e5caae7c4"),
    "dinas": ("Pihak Dinas", "5823307b36eed60c4d5a8179e464b2c9adeff7d9e0dee854424d56a4a5815a62"),
}


def buat_hash(kata_sandi: str) -> str:
    """Hasilkan hash untuk disimpan (dipakai saat membuat akun baru)."""
    return hashlib.pbkdf2_hmac("sha256", kata_sandi.encode("utf-8"), GARAM, ITERASI).hex()


def muat_akun(secrets_users=None) -> dict:
    """Akun dari Streamlit Secrets ([users] nama = "hash") bila ada, jika tidak akun bawaan."""
    if secrets_users:
        return {str(k).lower(): (str(k).capitalize(), str(v)) for k, v in dict(secrets_users).items()}
    return AKUN_BAWAAN


def verifikasi(nama_pengguna: str, kata_sandi: str, akun: dict):
    """Kembalikan nama tampilan bila cocok, selain itu None."""
    entri = akun.get((nama_pengguna or "").strip().lower())
    # selalu hitung hash agar waktu respons tidak membocorkan keberadaan akun
    hitung = buat_hash(kata_sandi or "")
    if entri is None:
        return None
    nama, hash_tersimpan = entri
    return nama if hmac.compare_digest(hitung, hash_tersimpan) else None
