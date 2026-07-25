"""
ETL Achievement SAP (mingguan) — Download dari ppa-dmp.net
→ simpan ke data/AchievementSAP.xlsx → upsert ke Supabase tabel "sap_weekly".

Sumber: SHE → REPORT → MOBILE → SAP → ACHIEVEMENT → INDIVIDUAL

Data ditumpuk per minggu (bukan overwrite antar minggu) supaya bisa dipakai
monitoring tren. Kunci (tahun, week, nrp): re-run minggu yang sama menimpa
minggu itu saja, minggu lain aman. Selalu satu minggu per run.

Default = minggu berjalan. Untuk minggu lain:
    ETL_SAP_WEEK=28 python etl/etl_weeklysap_supabase.py       # minggu tertentu
    ETL_SAP_TAHUN=2025 ETL_SAP_WEEK=5 python etl/...           # tahun lain

Jalankan: python etl/etl_weeklysap_supabase.py
"""

import datetime
import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from supabase import create_client
from playwright.sync_api import Playwright, sync_playwright

load_dotenv()

SAVE_DIR = Path(__file__).parent.parent / "data"
SAVE_DIR.mkdir(exist_ok=True)

XLSX_NAME = 'AchievementSAP.xlsx'
TABLE     = 'sap_weekly'

BULAN_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
            'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

# Program SAP: prefix kolom Excel "X (Act)" / "X (Plan)" -> nama kolom Supabase
PROGRAM = ['KTA', 'TTA', 'SMT', 'INS', 'OBS', 'WUC', 'PKR', 'CNC']


# ── Penentuan minggu ─────────────────────────────────────────────────────────
#
# Penomoran minggu situs BUKAN ISO murni: Week 1 dipotong ke 1 Januari, bukan
# mundur ke Desember tahun sebelumnya seperti ISO. Untuk 2026 keduanya kebetulan
# sama mulai Week 2, tapi di tahun lain (1 Jan bukan Sen–Kam) penomorannya
# bergeser. Karena itu label minggu TIDAK di-generate — script membaca opsi
# langsung dari dropdown situs lalu memilih yang cocok. Lihat pilih_minggu().

# Tombol opsi minggu: "Week 30 - (20 Jul 2026)"
OPT_RE = re.compile(r'Week\s+(\d+)\s*-\s*\((\d{2})\s+(\w{3})\s+(\d{4})\)')
OPT_TOMBOL = re.compile(r'Week\s+\d+\s*-')


def periode() -> tuple:
    """
    (tahun, week).

    week None berarti auto — minggu berjalan, ditentukan saat runtime dari opsi
    dropdown (tidak bisa dihitung di sini karena butuh tanggal dari situs).
    """
    tahun = int(os.environ.get('ETL_SAP_TAHUN', datetime.date.today().year))
    w = os.environ.get('ETL_SAP_WEEK')
    return tahun, int(w) if w else None


def parse_opsi(teks_list: list) -> list:
    """['Week 30 - (20 Jul 2026)', ...] -> [(nomor, tanggal, teks), ...]"""
    out = []
    for teks in teks_list:
        m = OPT_RE.search(teks)
        if m:
            tg = datetime.date(int(m.group(4)), BULAN_EN.index(m.group(3)) + 1, int(m.group(2)))
            out.append((int(m.group(1)), tg, teks.strip()))
    return out


# Placeholder kotak pemicu dropdown + kotak "Cari ..." di dalamnya. Keduanya
# bertipe searchbox, jadi harus dibedakan; kotak "Cari" baru muncul setelah
# dropdown terbuka dan dipakai untuk menyaring daftar minggu yang panjang.
PH_START = "Start Week"
PH_END   = "End Week"
CARI = {PH_START: "Cari start", PH_END: "Cari end"}


def _buka(page, placeholder: str) -> None:
    page.get_by_placeholder(re.compile(rf'^{re.escape(placeholder)}', re.I)).first.click()
    page.wait_for_timeout(500)


def _tombol(page):
    return page.get_by_role("button").filter(has_text=OPT_TOMBOL)


def baca_opsi(page, placeholder: str) -> list:
    """Buka dropdown, baca semua opsi minggu apa adanya, lalu tutup lagi."""
    _buka(page, placeholder)
    opsi = parse_opsi(_tombol(page).all_inner_texts())
    page.keyboard.press("Escape")
    if not opsi:
        raise RuntimeError(f'Dropdown "{placeholder}" tidak mengembalikan opsi minggu apa pun.')
    return opsi


def pilih_minggu(page, placeholder: str, target_wk: int) -> tuple:
    """
    Pilih opsi dengan nomor minggu target.

    Daftar 53 minggu terlalu panjang untuk di-scroll dan diklik langsung (tombol
    bawah sering ketutup elemen lain), jadi disaring dulu lewat kotak "Cari".
    Filter "Week N -" (pakai tanda hubung) unik: "Week 3 -" tidak kena "Week 30 -".
    """
    _buka(page, placeholder)
    page.get_by_placeholder(re.compile(rf'^{CARI[placeholder]}', re.I)).first.fill(f'Week {target_wk} -')
    page.wait_for_timeout(700)

    tombol = _tombol(page)
    opsi = parse_opsi(tombol.all_inner_texts())
    idx = next((i for i, o in enumerate(opsi) if o[0] == target_wk), None)
    if idx is None:
        page.keyboard.press("Escape")
        raise RuntimeError(f'Week {target_wk} tidak ketemu di "{placeholder}" setelah difilter.')

    tombol.nth(idx).click()
    return opsi[idx]


# ── Step 1: Download dari website ────────────────────────────────────────────

# Karakter ikon Font Awesome di sidebar berada di area private-use Unicode
IKON = r'[\s\ue000-\uf8ff]*'   # spasi + ikon Font Awesome (Unicode private-use)


def klik_menu(page, nama: str) -> None:
    """
    Klik menu sidebar berdasarkan nama persisnya.

    Tidak bisa sekadar get_by_role(name=...) karena pencocokannya substring dan
    ada menu yang saling mengandung — "SAP" juga cocok dengan "SUMMARY SAP".
    Di sini teks menu dicocokkan penuh setelah ikon dan spasi diabaikan.
    """
    page.get_by_role("link", name=nama).filter(
        has_text=re.compile(rf'^{IKON}{re.escape(nama)}{IKON}$')
    ).first.click()


def download_sap(playwright: Playwright) -> tuple:
    """Download xlsx minggu terpilih. Kembalikan (path, tahun, week)."""
    tahun, week = periode()
    dest = SAVE_DIR / XLSX_NAME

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
    context.set_default_timeout(120_000)
    context.set_default_navigation_timeout(120_000)
    page = context.new_page()

    try:
        print('Login ke ppa-dmp.net...')
        page.goto("https://ppa-dmp.net/auth", wait_until="domcontentloaded")
        page.wait_for_timeout(3000)
        page.get_by_text("NRP").click()
        page.get_by_role("textbox", name="NRP").fill(os.environ['NRP'])
        page.get_by_text("Password").click()
        page.get_by_role("textbox", name="Password").fill(os.environ['PASSWORD'])
        page.get_by_role("button", name="Enter").click()
        page.wait_for_timeout(10_000)

        print('Navigasi: SHE -> REPORT -> MOBILE -> SAP -> ACHIEVEMENT -> INDIVIDUAL...')
        for menu in ('SHE', 'REPORT', 'MOBILE', 'SAP', 'ACHIEVEMENT', 'INDIVIDUAL'):
            klik_menu(page, menu)

        print(f'Set tahun {tahun}...')
        page.locator('select[name="tahun"]').select_option(str(tahun))
        page.wait_for_timeout(1500)  # opsi minggu dimuat ulang mengikuti tahun

        if week is None:
            # Auto: minggu berjalan = opsi dengan tanggal Senin terbesar yang <= hari ini.
            # Dibaca dari situs, jadi benar walau penomorannya bergeser di batas tahun.
            hari_ini = datetime.date.today()
            opsi = baca_opsi(page, PH_START)
            lewat = [o for o in opsi if o[1] <= hari_ini]
            pilihan = max(lewat, key=lambda o: o[1]) if lewat else min(opsi, key=lambda o: o[1])
            week = pilihan[0]
            print(f'Auto: minggu berjalan = Week {week}')

        # Situs punya dua dropdown (Start & End); untuk satu minggu, isi sama.
        awal  = pilih_minggu(page, PH_START, week)
        akhir = pilih_minggu(page, PH_END,   week)
        print(f'Set periode: {awal[2]}  s/d  {akhir[2]}')

        print('Tampilkan data...')
        # Tombol Show tidak punya teks — dikenali lewat label kosong (hasil codegen)
        page.get_by_role("button").filter(has_text=re.compile(r"^$")).click()
        page.wait_for_timeout(5000)

        print('Download Excel...')
        with page.expect_download() as dl_info:
            page.get_by_title("Download").click()
        dl_info.value.save_as(dest)
        print(f'Tersimpan: {dest}')
        return dest, tahun, week

    except Exception:
        gagal = SAVE_DIR / 'sap_failure.png'
        try:
            page.screenshot(path=str(gagal))
            print(f'Screenshot kegagalan: {gagal}')
        except Exception:
            pass
        raise
    finally:
        context.close()
        browser.close()
        print('Browser ditutup.')


# ── Step 2: Transform xlsx → Supabase ────────────────────────────────────────

def _int(v):
    """'3' -> 3, kosong/'-' -> None."""
    s = str(v).strip()
    if not s or s in ('-', '–', 'nan'):
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def _ach(v):
    """'33%' -> 33, '-' -> None."""
    s = str(v).strip().rstrip('%').strip()
    if not s or s in ('-', '–', 'nan'):
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def transform(df: pd.DataFrame, tahun: int, week: int) -> list:
    """DataFrame xlsx -> list dict siap upsert ke sap_weekly."""
    rows = []
    for _, r in df.iterrows():
        nrp = str(r.get('NRP', '')).strip()
        if not nrp:
            continue  # baris tanpa NRP tidak bisa jadi bagian PK
        rec = {
            'tahun'        : tahun,
            'week'         : week,
            'nrp'          : nrp,
            'nama'         : str(r.get('Nama', '')).strip(),
            'level'        : str(r.get('Level', '')).strip(),
            'dept'         : str(r.get('Dept', '')).strip(),
            'working_days' : _int(r.get('Working Days')),
            'ach'          : _ach(r.get('Ach')),
        }
        for p in PROGRAM:
            rec[f'{p.lower()}_act']  = _int(r.get(f'{p} (Act)'))
            rec[f'{p.lower()}_plan'] = _int(r.get(f'{p} (Plan)'))
        rows.append(rec)
    return rows


def upsert_supabase(tahun: int, week: int) -> None:
    filepath = SAVE_DIR / XLSX_NAME
    if not filepath.exists():
        print(f'SKIP upsert - file tidak ditemukan: {filepath}')
        return

    print(f'\nMembaca Excel dari {filepath}...')
    df = pd.read_excel(filepath, dtype=str).fillna('')
    rows = transform(df, tahun, week)
    print(f'{len(rows)} baris personel siap untuk Week {week} tahun {tahun}.')
    if not rows:
        print('Tidak ada baris ber-NRP — dibatalkan.')
        return

    sb = create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_SERVICE_KEY'])

    # Ganti-per-minggu: hapus baris minggu ini dulu, lalu insert bersih. Menjaga
    # riwayat minggu lain, sekaligus membuang orang yang tidak lagi ada di export
    # minggu ini (kalau ada). Idempoten untuk re-run minggu yang sama.
    print(f'Menghapus baris lama untuk (tahun={tahun}, week={week})...')
    sb.table(TABLE).delete().eq('tahun', tahun).eq('week', week).execute()

    print(f'Menulis {len(rows)} baris ke Supabase "{TABLE}"...')
    for i in range(0, len(rows), 500):
        sb.table(TABLE).insert(rows[i:i + 500]).execute()
    print('Selesai masuk Supabase.')

    # Stempel waktu sync — dibaca badge "diperbarui" di landing page (branch 'sap')
    sb.table('etl_sync_status').upsert({
        'branch': 'sap',
        'last_synced_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }).execute()
    print('Stempel waktu sync "sap" tercatat.')


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    tahun, week = periode()
    label = 'minggu berjalan' if week is None else f'Week {week}'
    print(f'=== ETL Achievement SAP - {label} tahun {tahun} ===\n')

    with sync_playwright() as playwright:
        _, tahun, week = download_sap(playwright)
    upsert_supabase(tahun, week)
    print('\nETL Achievement SAP selesai.')


if __name__ == '__main__':
    main()
