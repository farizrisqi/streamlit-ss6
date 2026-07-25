"""
Streamlit app — Pemicu Update Data SS6 (Weekly KTA/TTA/Inspeksi + Achievement SAP).

App ini TIDAK menjalankan scraping sendiri. Ia hanya memicu GitHub Actions
(workflow etl.yml di repo ss6-project) yang menjalankan ETL di server GitHub
(RAM besar, browser lengkap), lalu memantau statusnya sampai selesai.

Kenapa begini: Streamlit Community Cloud RAM-nya kecil (~1GB) sehingga Chromium
sering mati saat scraping. GitHub Actions jauh lebih andal untuk tugas ini.

Run lokal:  streamlit run streamlit_app.py
"""

import time
from datetime import datetime, timezone

import requests
import streamlit as st

# ── Konfigurasi target ───────────────────────────────────────────────────────
OWNER = "farizrisqi"
REPO = "ss6-project"
WORKFLOW = "etl.yml"
REF = "main"
API = f"https://api.github.com/repos/{OWNER}/{REPO}"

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
  .pill-ok  { background:#d1fae5; color:#065f46; }
  .pill-bad { background:#fee2e2; color:#991b1b; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div id="hero">
  <h1>🔄 Update Data SS6</h1>
  <p>Tarik data terbaru dari website dan perbarui dashboard secara otomatis.
  Pilih data yang ingin diperbarui, lalu klik tombolnya — sisanya sistem yang kerjakan
  di server. Kamu boleh menutup halaman ini; proses tetap jalan di latar.</p>
</div>
""", unsafe_allow_html=True)


# ── Token & kesiapan ─────────────────────────────────────────────────────────
def get_token():
    try:
        t = st.secrets.get("GH_TOKEN", "")
        return str(t).strip()
    except Exception:
        return ""


TOKEN = get_token()
siap = bool(TOKEN)


def headers():
    return {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


with st.expander("🔌 Status sistem", expanded=not siap):
    pill = ('<span class="pill pill-ok">🟢 Siap</span>' if siap
            else '<span class="pill pill-bad">🔴 Belum siap</span>')
    st.markdown(f"**Koneksi ke server otomatis (GitHub Actions)** &nbsp; {pill}",
                unsafe_allow_html=True)
    if not siap:
        st.caption("Token akses belum diatur. Hubungi admin/developer untuk mengisi "
                   "**GH_TOKEN** di menu Settings → Secrets.")

st.write("")


# ── Pemicu & pemantau GitHub Actions ─────────────────────────────────────────
def latest_run_id():
    """id run terbaru untuk workflow ini (buat tahu run 'lama' sebelum dispatch)."""
    r = requests.get(f"{API}/actions/workflows/{WORKFLOW}/runs?per_page=1",
                     headers=headers(), timeout=20)
    r.raise_for_status()
    runs = r.json().get("workflow_runs", [])
    return runs[0]["id"] if runs else 0


def dispatch(inputs):
    r = requests.post(f"{API}/actions/workflows/{WORKFLOW}/dispatches",
                      headers=headers(), json={"ref": REF, "inputs": inputs}, timeout=20)
    if r.status_code != 204:
        raise RuntimeError(f"Gagal memicu ({r.status_code}): {r.text[:200]}")


def tunggu_run_baru(prev_id, sejak, batas_detik=40):
    """Cari run baru yang muncul setelah dispatch."""
    for _ in range(batas_detik // 2):
        r = requests.get(f"{API}/actions/workflows/{WORKFLOW}/runs"
                         f"?event=workflow_dispatch&per_page=5", headers=headers(), timeout=20)
        r.raise_for_status()
        for run in r.json().get("workflow_runs", []):
            dibuat = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
            if run["id"] != prev_id and dibuat >= sejak:
                return run
        time.sleep(2)
    return None


def status_run(run_id):
    r = requests.get(f"{API}/actions/runs/{run_id}", headers=headers(), timeout=20)
    r.raise_for_status()
    j = r.json()
    return j["status"], j.get("conclusion"), j.get("html_url")


LABEL = {
    "queued": "⏳ Menunggu giliran di server…",
    "in_progress": "⚙️ Sedang mengambil & memproses data…",
    "requested": "⏳ Menyiapkan…",
    "waiting": "⏳ Menunggu…",
}


def jalankan(judul, inputs, sukses_msg):
    try:
        prev = latest_run_id()
        sejak = datetime.now(timezone.utc)
        with st.status(f"🚀 {judul}…", expanded=True) as status:
            dispatch(inputs)
            st.caption("Perintah terkirim ke server. Boleh tinggalkan halaman ini — proses jalan sendiri.")
            run = tunggu_run_baru(prev, sejak)
            if not run:
                status.update(label="⚠️ Perintah terkirim, tapi status belum bisa dipantau",
                              state="error")
                st.info("Prosesnya kemungkinan tetap jalan. Cek halaman GitHub Actions untuk memastikan.")
                st.stop()

            run_id, url = run["id"], run["html_url"]
            st.markdown(f"[🔗 Lihat proses lengkap di GitHub Actions »]({url})")
            box = st.empty()

            # Pantau sampai selesai (maks ~10 menit)
            for _ in range(120):
                stt, concl, url = status_run(run_id)
                if stt == "completed":
                    break
                box.write(LABEL.get(stt, f"⏳ {stt}…"))
                time.sleep(5)
            else:
                status.update(label="⏱️ Masih berjalan — cek di GitHub Actions", state="error")
                st.info(f"Proses lebih lama dari biasanya. Pantau di sini: {url}")
                st.stop()

            if concl == "success":
                status.update(label="✅ Selesai — data berhasil diperbarui!", state="complete")
            else:
                status.update(label=f"❌ Gagal ({concl})", state="error")
                st.error("Proses gagal di server. Buka tautan GitHub Actions di atas untuk lihat detailnya, "
                         "atau coba lagi beberapa saat lagi.")
                st.stop()

        st.success(sukses_msg)
        st.balloons()
        st.markdown("[📊 Buka Dashboard SS6 »](https://ss6-project.vercel.app)")

    except Exception as e:
        st.error("Terjadi kendala saat menghubungi server otomatis.")
        with st.expander("Lihat detail teknis"):
            st.code(str(e))


# ── Bagian 1: Weekly ─────────────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="step-title"><span class="step-ico">📋</span> Weekly — KTA / TTA / Inspeksi</div>',
                unsafe_allow_html=True)
    st.caption("Menarik temuan terbaru dari website, lalu memperbarui dashboard. Data lama tetap aman.")
    if st.button("🔄 Update Data Weekly Sekarang", type="primary",
                 use_container_width=True, disabled=not siap):
        jalankan(
            "Memicu update Weekly",
            {"skip_diza": "true", "skip_sap": "true"},   # hanya SS6
            "Data Weekly (KTA/TTA/Inspeksi) sudah diperbarui.",
        )

st.write("")

# ── Bagian 2: Achievement SAP ────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="step-title"><span class="step-ico">📊</span> Achievement SAP (mingguan)</div>',
                unsafe_allow_html=True)
    st.caption("Menarik capaian SAP tiap personel untuk **minggu yang sedang berjalan**, "
               "lalu memperbarui dashboard.")
    if st.button("🔄 Update Data SAP Sekarang", type="primary",
                 use_container_width=True, disabled=not siap):
        jalankan(
            "Memicu update Achievement SAP",
            {"skip_ss6": "true", "skip_diza": "true"},   # hanya SAP
            "Achievement SAP (minggu berjalan) sudah diperbarui.",
        )

if not siap:
    st.caption("⚠️ Tombol nonaktif karena token akses belum diatur (lihat Status sistem di atas).")
