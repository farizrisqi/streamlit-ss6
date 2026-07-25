import streamlit as st
import subprocess
import sys
import os

st.set_page_config(page_title="Update Data SS6", page_icon="🔄", layout="centered")

st.markdown("""
<style>
    .block-container { padding-top: 2rem; max-width: 720px; }
    .info-card {
        background: #f5f3ff;
        border-left: 4px solid #7c3aed;
        border-radius: 8px;
        padding: 1rem 1.2rem;
        margin-bottom: 1.2rem;
        font-size: 0.95rem;
        color: #333;
    }
    .info-card ul { margin: 0.4rem 0 0 1rem; padding: 0; }
    .info-card li { margin-bottom: 0.2rem; }
    h1, h2, h3 { color: #4c1d95; }
</style>
""", unsafe_allow_html=True)

st.title("🔄 Update Data SS6")
st.markdown(
    "<div class='info-card'>"
    "Halaman ini menarik data terbaru dari website <b>ppa-dmp.net</b> dan "
    "memperbarui dashboard secara otomatis. Pilih data yang ingin diperbarui di bawah.<br><br>"
    "<ul>"
    "<li>⏱️ Tiap proses biasanya selesai dalam <b>1–3 menit</b></li>"
    "<li>📋 Jangan tutup halaman ini sampai proses selesai</li>"
    "</ul>"
    "</div>",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Menyiapkan sistem, mohon tunggu...")
def install_playwright():
    subprocess.run(
        [sys.executable, "-m", "playwright", "install", "chromium"],
        capture_output=True,
    )


install_playwright()


def get_env(extra=None):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["CI"] = "true"  # dipakai skrip download → headless=True
    for key in ["NRP", "PASSWORD", "GOOGLE_CREDS_JSON", "SHEET_ID",
                "SUPABASE_URL", "SUPABASE_SERVICE_KEY", "GROQ_API_KEY"]:
        if key in st.secrets:
            env[key] = str(st.secrets[key])
    if extra:
        env.update({k: str(v) for k, v in extra.items()})
    return env


def run_script(label, script_path, env):
    st.markdown(f"**{label}**")
    output_box = st.empty()
    lines = []

    proc = subprocess.Popen(
        [sys.executable, script_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
        encoding="utf-8",
        errors="replace",
    )
    for line in proc.stdout:
        lines.append(line.rstrip())
        output_box.code("\n".join(lines[-50:]))
    proc.wait()
    output_box.code("\n".join(lines))
    return proc.returncode


def jalankan(steps, sukses_msg, env):
    """steps: list of (label, script_path). Berhenti di step pertama yang gagal."""
    with st.status("Sedang memproses, mohon tunggu...", expanded=True) as status:
        for label, path in steps:
            rc = run_script(label, path, env)
            if rc != 0:
                status.update(label="❌ Gagal — proses dihentikan", state="error")
                st.error("Terjadi kesalahan. Coba lagi beberapa saat lagi.")
                st.stop()
        status.update(label="✅ Data berhasil diperbarui!", state="complete")
        st.success(sukses_msg)
        st.balloons()


# ── Weekly (KTA / TTA / Inspeksi) ────────────────────────────────────────────
st.subheader("📋 Weekly — KTA / TTA / Inspeksi")
st.caption("Ambil temuan terbaru dari ppa-dmp.net → Google Sheets → dashboard.")
if st.button("🔄 Update Data Weekly Sekarang", type="primary", use_container_width=True):
    jalankan(
        [
            ("📥 Mengambil data dari website...", "etl/etl_ss6_download.py"),
            ("📤 Memperbarui dashboard...",        "etl/etl_ss6_supabase.py"),
        ],
        "Data Weekly (KTA/TTA/Inspeksi) sudah diperbarui.",
        get_env(),
    )

st.divider()

# ── Achievement SAP (mingguan) ───────────────────────────────────────────────
st.subheader("📊 Achievement SAP (mingguan)")
st.caption("Ambil capaian SAP per personel untuk satu minggu → dashboard.")

wk = st.number_input(
    "Minggu (0 = otomatis, minggu berjalan)",
    min_value=0, max_value=53, value=0, step=1,
    help="Isi 0 untuk mengambil minggu yang sedang berjalan. Isi nomor minggu tertentu (mis. 30) untuk menarik ulang minggu itu.",
)

if st.button("🔄 Update Data SAP Sekarang", type="primary", use_container_width=True):
    extra = {} if wk == 0 else {"ETL_SAP_WEEK": int(wk)}
    label = "minggu berjalan" if wk == 0 else f"Week {int(wk)}"
    jalankan(
        [(f"📥 Mengambil & menulis Achievement SAP ({label})...", "etl/etl_weeklysap_supabase.py")],
        f"Achievement SAP ({label}) sudah diperbarui.",
        get_env(extra),
    )
