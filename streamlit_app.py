"""
Streamlit app — Update Data SS6 (Weekly KTA/TTA/Inspeksi + Achievement SAP).

UI dibuat ramah pemula (pola app RKB SHE): hero banner, kartu bertahap,
bahasa sederhana, detail teknis disembunyikan di balik expander.

Run lokal:  streamlit run streamlit_app.py
"""

import os
import subprocess
import sys

import streamlit as st

# Setelah berhasil update, tautan buka dashboard
DASHBOARD_URL = "https://ss6-project.vercel.app"

st.set_page_config(page_title="Update Data SS6", page_icon="🔄", layout="centered")

# ── Styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .block-container { padding-top: 2rem; max-width: 760px; }
  #hero {
    background: linear-gradient(135deg,#4c1d95,#7c3aed 55%,#db2777);
    border-radius: 18px; padding: 26px 30px; margin-bottom: 22px; color:#fff;
    box-shadow: 0 8px 30px rgba(124,58,237,0.22);
  }
  #hero h1 { font-size: 1.45rem; margin: 0 0 6px 0; color:#fff; }
  #hero p  { margin:0; opacity:.9; font-size:.92rem; line-height:1.55; }
  .step-title {
    font-weight:700; font-size:1.05rem; color:#4c1d95; margin-bottom:4px;
    display:flex; align-items:center; gap:9px;
  }
  .step-ico {
    display:inline-flex; align-items:center; justify-content:center;
    width:30px; height:30px; border-radius:9px; background:#f3e8ff; flex-shrink:0; font-size:1rem;
  }
  .pill { display:inline-block; padding:3px 11px; border-radius:20px; font-size:.78rem; font-weight:700; }
  .pill-ok   { background:#d1fae5; color:#065f46; }
  .pill-bad  { background:#fee2e2; color:#991b1b; }
  div[data-testid="stExpander"] summary { font-size:.85rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div id="hero">
  <h1>🔄 Update Data SS6</h1>
  <p>Tarik data terbaru dari website <b>ppa-dmp.net</b> dan perbarui dashboard
  secara otomatis. Pilih data yang ingin diperbarui di bawah, lalu klik tombolnya.
  Prosesnya cukup satu klik — sisanya sistem yang kerjakan.</p>
</div>
""", unsafe_allow_html=True)


# ── Playwright (browser otomatis) disiapkan sekali ───────────────────────────
@st.cache_resource(show_spinner="Menyiapkan sistem untuk pertama kali, mohon tunggu…")
def install_playwright():
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], capture_output=True)


install_playwright()


# ── Cek kesiapan (secrets) ───────────────────────────────────────────────────
CORE_KEYS = ["NRP", "PASSWORD", "SUPABASE_URL", "SUPABASE_SERVICE_KEY"]
WEEKLY_EXTRA = ["GOOGLE_CREDS_JSON", "SHEET_ID", "GROQ_API_KEY"]


def punya(key):
    try:
        return key in st.secrets and str(st.secrets[key]).strip() != ""
    except Exception:
        return False


weekly_siap = all(punya(k) for k in CORE_KEYS + WEEKLY_EXTRA)
sap_siap    = all(punya(k) for k in CORE_KEYS)

with st.expander("🔌 Status sistem", expanded=not (weekly_siap and sap_siap)):
    def baris(nama, siap):
        pill = ('<span class="pill pill-ok">🟢 Siap</span>' if siap
                else '<span class="pill pill-bad">🔴 Belum siap</span>')
        st.markdown(f"**{nama}** &nbsp; {pill}", unsafe_allow_html=True)

    baris("Update Weekly (KTA/TTA/Inspeksi)", weekly_siap)
    baris("Update Achievement SAP", sap_siap)
    if not (weekly_siap and sap_siap):
        st.caption("Ada pengaturan yang belum lengkap. Hubungi admin/developer untuk melengkapi "
                   "kredensial di menu **Settings → Secrets**.")
        with st.expander("Lihat detail teknis"):
            kurang = [k for k in CORE_KEYS + WEEKLY_EXTRA if not punya(k)]
            st.code("Secrets belum terisi: " + (", ".join(kurang) if kurang else "-"))

st.write("")


# ── Menjalankan ETL ──────────────────────────────────────────────────────────
def get_env(extra=None):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["CI"] = "true"  # skrip download → headless=True
    for key in CORE_KEYS + WEEKLY_EXTRA:
        if punya(key):
            env[key] = str(st.secrets[key])
    if extra:
        env.update({k: str(v) for k, v in extra.items()})
    return env


def jalankan(judul, steps, sukses_msg, extra=None):
    """steps: list (label ramah, path skrip). Log teknis disembunyikan di expander."""
    env = get_env(extra)
    with st.status(f"⏳ {judul} — mohon tunggu, biasanya 1–3 menit…", expanded=True) as status:
        st.caption("📋 Jangan tutup halaman ini sampai selesai.")
        for label, path in steps:
            st.write(label)
            box = None
            lines = []
            with st.expander("🔧 Lihat proses (detail teknis)"):
                box = st.empty()
            proc = subprocess.Popen(
                [sys.executable, path],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, env=env, encoding="utf-8", errors="replace",
            )
            for line in proc.stdout:
                lines.append(line.rstrip())
                if box is not None:
                    box.code("\n".join(lines[-40:]))
            proc.wait()
            if proc.returncode != 0:
                status.update(label="❌ Gagal — proses dihentikan", state="error")
                st.error("Maaf, terjadi kendala saat memperbarui data. Coba lagi beberapa saat lagi. "
                         "Kalau tetap gagal, hubungi admin.")
                with st.expander("Lihat detail teknis"):
                    st.code("\n".join(lines[-60:]) or "(tidak ada keluaran)")
                st.stop()
        status.update(label="✅ Selesai — data berhasil diperbarui!", state="complete")

    st.success(sukses_msg)
    st.balloons()
    st.markdown(f"[📊 Buka Dashboard SS6 »]({DASHBOARD_URL})")


# ── Bagian 1: Weekly ─────────────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="step-title"><span class="step-ico">📋</span> Weekly — KTA / TTA / Inspeksi</div>',
                unsafe_allow_html=True)
    st.caption("Menarik temuan terbaru dari ppa-dmp.net, lalu memperbarui dashboard. "
               "Data lama tetap aman.")
    if st.button("🔄 Update Data Weekly Sekarang", type="primary",
                 use_container_width=True, disabled=not weekly_siap):
        jalankan(
            "Mengambil data Weekly",
            [
                ("📥 Mengambil data dari website…", "etl/etl_ss6_download.py"),
                ("📤 Memperbarui dashboard…",        "etl/etl_ss6_supabase.py"),
            ],
            "Data Weekly (KTA/TTA/Inspeksi) sudah diperbarui.",
        )
    if not weekly_siap:
        st.caption("⚠️ Belum bisa dijalankan — pengaturan belum lengkap (lihat Status sistem di atas).")

st.write("")

# ── Bagian 2: Achievement SAP ────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="step-title"><span class="step-ico">📊</span> Achievement SAP (mingguan)</div>',
                unsafe_allow_html=True)
    st.caption("Menarik capaian SAP tiap personel untuk satu minggu, lalu memperbarui dashboard.")

    wk = st.number_input(
        "Minggu ke berapa?",
        min_value=0, max_value=53, value=0, step=1,
        help="Biarkan 0 untuk mengambil minggu yang sedang berjalan (paling sering dipakai). "
             "Isi nomor minggu tertentu (misalnya 30) hanya kalau ingin menarik ulang minggu itu.",
    )
    st.caption("Isi **0** = otomatis ambil minggu berjalan (disarankan).")

    if st.button("🔄 Update Data SAP Sekarang", type="primary",
                 use_container_width=True, disabled=not sap_siap):
        info = "minggu berjalan" if wk == 0 else f"Minggu {int(wk)}"
        extra = {} if wk == 0 else {"ETL_SAP_WEEK": int(wk)}
        jalankan(
            f"Mengambil Achievement SAP ({info})",
            [(f"📥 Mengambil & menyimpan data SAP ({info})…", "etl/etl_weeklysap_supabase.py")],
            f"Achievement SAP ({info}) sudah diperbarui.",
            extra,
        )
    if not sap_siap:
        st.caption("⚠️ Belum bisa dijalankan — pengaturan belum lengkap (lihat Status sistem di atas).")
