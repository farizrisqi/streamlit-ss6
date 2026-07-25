"""
ETL KTA/TTA/Inspection — Download dari website → simpan ke data/*.xlsx → upload ke Google Sheets.

Jalankan: python etl/etl_ss6_download.py
"""

import json
import os
from pathlib import Path

import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv
from playwright.sync_api import Playwright, sync_playwright

load_dotenv()

SAVE_DIR   = Path(__file__).parent.parent / "data"
SAVE_DIR.mkdir(exist_ok=True)

SHEET_ID   = os.environ['SHEET_ID']
BATCH_SIZE = 500

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# filename di data/ → nama tab di Google Sheets
SHEET_MAP = {
    'KTA'     : ('KTA.xlsx',      'REPORT KTA'),
    'TTA'     : ('TTA.xlsx',      'REPORT TTA'),
    'Inspeksi': ('Inspeksi.xlsx', 'REPORT INSPECTION'),
}


# ── Step 1: Download dari website ────────────────────────────────────────────

def save(download, label: str) -> None:
    dest = SAVE_DIR / f"{label}.xlsx"
    download.save_as(dest)
    print(f"[{label}] Tersimpan: {dest}")


def download_all(playwright: Playwright) -> None:
    headless = os.environ.get('CI', '').lower() == 'true'
    print(f'Membuka browser Chromium (headless={headless})...')
    # Flag hemat memori untuk container RAM kecil (Streamlit Cloud ~1GB): tanpa ini
    # Chromium di-kill saat navigasi -> "Target page/browser has been closed".
    browser = playwright.chromium.launch(headless=headless, chromium_sandbox=False, args=[
        '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
        '--disable-gpu', '--single-process', '--no-zygote',
        '--disable-extensions', '--disable-background-networking',
    ])
    context = browser.new_context(ignore_https_errors=True)
    page = context.new_page()
    page.goto("https://ppa-dmp.net/auth", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    NRP=os.getenv("NRP")
    PASSWORD=os.getenv("PASSWORD")
    page.get_by_text("NRP").click()
    page.get_by_role("textbox", name="NRP").fill(NRP)
    page.get_by_text("Password").click()
    page.get_by_role("textbox", name="Password").fill(PASSWORD)
    page.get_by_role("button", name="Enter").click()
    page.wait_for_timeout(10000)
    tgl1 = os.environ.get('ETL_TGL1', '2026-01-01')
    tgl2 = os.environ.get('ETL_TGL2', '2026-06-15')
    print(f'Navigasi ke halaman monitoring SAP (periode {tgl1} s/d {tgl2})...')
    page.goto("https://ppa-dmp.net/safety/monitoring_sap")
    page.locator("#p_tgl1").fill(tgl1)
    page.locator("#p_tgl2").fill(tgl2)

    print('[1/3] Export Inspeksi (filter default)...')
    try:
        page.get_by_role("button", name="Show").click()
        with page.expect_download() as download_info:
            with page.expect_popup() as page1_info:
                page.get_by_role("button", name="   Export").click()
            page1_info.value
        save(download_info.value, "Inspeksi")
    except Exception as e:
        print(f'[Inspeksi] GAGAL download: {e}')

    print('[2/3] Export KTA...')
    try:
        page.locator("#p_report").select_option("KTA")
        page.get_by_role("button", name="Show").click()
        with page.expect_download() as download_info:
            with page.expect_popup() as page2_info:
                page.get_by_role("button", name="   Export").click()
            page2_info.value
        save(download_info.value, "KTA")
    except Exception as e:
        print(f'[KTA] GAGAL download: {e}')

    print('[3/3] Export TTA...')
    try:
        page.locator("#p_report").select_option("TTA")
        page.get_by_role("button", name="Show").click()
        with page.expect_download() as download_info:
            with page.expect_popup() as page3_info:
                page.get_by_role("button", name="   Export").click()
            page3_info.value
        save(download_info.value, "TTA")
    except Exception as e:
        print(f'[TTA] GAGAL download: {e}')

    page.close()
    context.close()
    browser.close()
    print('Browser ditutup. Semua file tersimpan di folder data/.')


# ── Step 2: Upload ke Google Sheets ──────────────────────────────────────────

def get_spreadsheet():
    creds = Credentials.from_service_account_info(
        json.loads(os.environ['GOOGLE_CREDS_JSON']), scopes=SCOPES
    )
    return gspread.authorize(creds).open_by_key(SHEET_ID)


def to_rows(df: pd.DataFrame) -> list:
    return [df.columns.tolist()] + df.astype(str).replace('nan', '').values.tolist()


def upload(ws: gspread.Worksheet, rows: list) -> None:
    total     = len(rows)
    n_cols    = len(rows[0]) if rows else 1
    n_batches = -(-total // BATCH_SIZE)

    print(f'  Menghapus data lama di sheet...')
    ws.clear()
    ws.resize(rows=total, cols=n_cols)  # pangkas grid — cegah baris kosong menumpuk tiap run

    print(f'  Menulis {total} baris ({total - 1} data + 1 header) dalam {n_batches} batch...')
    ws.update(rows[:BATCH_SIZE], 'A1', value_input_option='RAW')
    print(f'  Batch 1/{n_batches}: {min(BATCH_SIZE, total)} baris ditulis (mulai A1).')

    for batch_idx, start in enumerate(range(BATCH_SIZE, total, BATCH_SIZE), 2):
        chunk = rows[start:start + BATCH_SIZE]
        ws.update(chunk, f'A{start + 1}', value_input_option='RAW')
        print(f'  Batch {batch_idx}/{n_batches}: {len(chunk)} baris ditulis.')


def upload_all() -> None:
    print('Autentikasi Google Sheets dengan service account...')
    ss = get_spreadsheet()
    print(f'Terhubung ke spreadsheet: {SHEET_ID}')

    for label, (filename, tab_name) in SHEET_MAP.items():
        filepath = SAVE_DIR / filename
        print(f'\n[{label}] ── Memproses {filename} ──')

        if not filepath.exists():
            print(f'  SKIP — file tidak ditemukan: {filepath}')
            continue

        print(f'  Membaca Excel dari {filepath}...')
        df = pd.read_excel(filepath, dtype=str).fillna('')
        print(f'  Ditemukan {len(df)} baris, {len(df.columns)} kolom.')

        print(f'  Membuka tab "{tab_name}" di Google Sheets...')
        ws = ss.worksheet(tab_name)
        upload(ws, to_rows(df))
        print(f'[{label}] Selesai diupload ke tab "{tab_name}".')

    print('\nSemua file berhasil diupload ke Google Sheets.')


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    with sync_playwright() as playwright:
        download_all(playwright)
    upload_all()


if __name__ == '__main__':
    main()
