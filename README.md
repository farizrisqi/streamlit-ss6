# Update Data SS6 — Pemicu GitHub Actions

Aplikasi Streamlit satu halaman untuk **memicu** ETL secara manual lewat tombol,
lalu memantau prosesnya sampai selesai.

App ini **tidak menjalankan scraping sendiri**. Ia memicu **GitHub Actions**
(workflow `etl.yml` di repo `ss6-project`), yang menjalankan ETL di server GitHub
(RAM besar, browser lengkap). Streamlit Community Cloud RAM-nya kecil (~1 GB)
sehingga Chromium sering mati saat scraping — makanya kerja beratnya dipindah
ke GitHub Actions.

Dua tombol:

| Tombol | Memicu | Hasil |
|---|---|---|
| **Update Data Weekly** | `etl.yml` (skip DIZA & SAP) → job `etl-ss6` | KTA/TTA/Inspeksi: website → Google Sheets → Supabase |
| **Update Data SAP** | `etl.yml` (skip SS6 & DIZA) → job `etl-sap` | Achievement SAP minggu berjalan → Supabase `sap_weekly` |

Setelah tombol diklik, app menampilkan status live (menunggu → berjalan → selesai)
dan tautan ke halaman GitHub Actions untuk detail lengkap.

## Struktur

```
streamlit_app.py     # UI + pemicu & pemantau GitHub Actions
requirements.txt     # streamlit, requests (ringan — tanpa Playwright)
env-to-toml.html     # helper konversi .env → Secrets TOML (opsional)
.streamlit/config.toml
.devcontainer/       # untuk GitHub Codespaces (opsional)
```

> Kredensial ETL (NRP, Supabase, Google, Groq) **tidak** di app ini —
> semuanya sudah tersimpan sebagai **Secrets/Variables di repo `ss6-project`**
> dan dipakai oleh GitHub Actions. App ini cuma butuh satu token untuk memicu.

## Secrets (App settings → Secrets, format TOML)

```toml
GH_TOKEN = "ghp_xxx"   # token GitHub untuk memicu workflow
```

**Cara membuat GH_TOKEN:**
- **Fine-grained token** (disarankan): GitHub → Settings → Developer settings →
  Fine-grained tokens → repo `ss6-project` → Permissions → **Actions: Read and write**.
- Atau **classic token** dengan scope `repo` + `workflow`.

Repo `ss6-project` bersifat privat, jadi tokennya harus punya akses ke repo itu.

## Deploy ke Streamlit Cloud

1. Repo ini: `streamlit-etl-ss6` (sudah terpisah).
2. Streamlit Cloud → **New app** → pilih repo → main file `streamlit_app.py`.
3. **App settings → Secrets** → isi `GH_TOKEN`.
4. Deploy. Tidak perlu Chromium/Playwright di sisi Streamlit.

## Jalankan lokal

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```
