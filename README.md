# Update Data SS6 — Streamlit ETL Trigger

Aplikasi Streamlit satu halaman untuk memicu ETL secara manual (tanpa cron):
buka URL, klik tombol, data ke-refresh. Meniru pola app DIZA (`dashboard-diza-etl`).

Dua tombol:

| Tombol | Menjalankan | Tujuan |
|---|---|---|
| **Update Data Weekly** | `etl/etl_ss6_download.py` → `etl/etl_ss6_supabase.py` | KTA/TTA/Inspeksi: website → Google Sheets → Supabase |
| **Update Data SAP** | `etl/etl_weeklysap_supabase.py` | Achievement SAP mingguan: website → Supabase `sap_weekly` |

Tombol SAP punya input **Minggu**: `0` = minggu berjalan (otomatis), atau isi nomor
minggu tertentu (mis. `30`) untuk menarik ulang minggu itu. Data SAP ditumpuk per
minggu (tidak menimpa minggu lain); menjalankan ulang minggu yang sama akan
menggantinya (idempoten).

> Skrip ETL di folder `etl/` adalah **salinan** dari repo utama `ss6-project`.
> Kalau logika ETL di repo utama berubah, salin ulang ke sini agar tetap sinkron:
> `etl_ss6_download.py`, `etl_ss6_supabase.py`, `master_kategori.py`, `etl_weeklysap_supabase.py`.

## Struktur

```
streamlit_app.py     # UI + orchestrator subprocess (2 tombol)
etl/
  etl_ss6_download.py        # Weekly step 1: Playwright → xlsx → Google Sheets
  etl_ss6_supabase.py        # Weekly step 2: Sheets → (Groq) → Supabase
  master_kategori.py         # dependency etl_ss6_supabase
  etl_weeklysap_supabase.py  # SAP: Playwright → xlsx → Supabase sap_weekly
requirements.txt
packages.txt         # apt deps Playwright/Chromium untuk Streamlit Cloud
env-to-toml.html     # helper konversi .env → Secrets TOML
.devcontainer/       # untuk GitHub Codespaces (opsional)
```

## Secrets (App settings → Secrets, format TOML)

```toml
NRP = "..."                    # login ppa-dmp.net
PASSWORD = "..."
GOOGLE_CREDS_JSON = "..."      # JSON service account (satu baris) — untuk Weekly
SHEET_ID = "..."               # untuk Weekly
SUPABASE_URL = "https://xxxx.supabase.co"
SUPABASE_SERVICE_KEY = "..."   # service_role (secret), bukan anon
GROQ_API_KEY = "..."           # untuk klasifikasi KTA di Weekly
```

Lokal: taruh nilai yang sama di `.env` (sudah di-gitignore). Gunakan
`env-to-toml.html` untuk mengubah `.env` jadi format TOML sebelum di-paste ke Secrets.

SAP hanya butuh `NRP`, `PASSWORD`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`.
Weekly butuh semuanya.

## Deploy ke Streamlit Cloud

1. Push folder ini sebagai **repo GitHub terpisah** (Streamlit Cloud butuh repo sendiri).
2. Streamlit Cloud → **New app** → pilih repo → main file `streamlit_app.py`.
3. **App settings → Secrets** → paste TOML di atas.
4. Deploy. Chromium di-install otomatis saat pertama kali app dijalankan.

## Jalankan lokal

```bash
pip install -r requirements.txt
playwright install chromium
streamlit run streamlit_app.py
```
