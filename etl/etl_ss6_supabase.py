"""
ETL KTA SS6:
1. Baca data dari Google Sheets
2. Klasifikasi "Lain-Lain" via Groq — skip yang sudah ada di Supabase
3. Integrasikan sub_kategori → kategori high-level
4. Upsert ke Supabase
"""

import json, os, time
from datetime import date, timedelta, datetime, timezone
from difflib import get_close_matches

import gspread
from google.oauth2.service_account import Credentials
from groq import Groq, RateLimitError, APIStatusError
from supabase import create_client
from dotenv import load_dotenv
from master_kategori import (
    SUB_KATEGORI, KATEGORI_MAP, normalisasi_sub_kategori,
    TTA_KATEGORI_MAP, normalisasi_tta_sub_kategori,
)

load_dotenv()

BASE             = os.path.dirname(os.path.abspath(__file__))
SHEET_ID         = os.environ['SHEET_ID']
SHEET_GID        = int(os.environ['SHEET_GID'])
INSPECTION_GID   = 835236264
SUPABASE_URL     = os.environ['SUPABASE_URL']
SUPABASE_KEY     = os.environ['SUPABASE_SERVICE_KEY']

SCOPES     = ['https://www.googleapis.com/auth/spreadsheets.readonly']
MODELS_KTA       = ['llama-3.3-70b-versatile', 'qwen/qwen3-32b', 'llama-3.1-8b-instant']  # fallback urutan
MODEL_INSPECTION = 'llama-3.1-8b-instant'   # opsi 1: model ringan, limit 1M TPD
MAX_RETRY    = 4
BATCH_SIZE   = 20
TPM_LIMIT    = 6000
UPSERT_CHUNK = 500

sb = create_client(SUPABASE_URL, SUPABASE_KEY)


def sanitize(s: str) -> str:
    return str(s or '').replace('"', "'").replace('\n', ' ').replace('\r', ' ').replace('\t', ' ').strip()

CATATAN_NIHIL = {'tidak ada', 'no', '-', '.', 'n/a', 'nihil', 'none', 'tidak ada catatan', 'tdk ada'}

def is_nihil(catatan: str) -> bool:
    return catatan.lower().strip() in CATATAN_NIHIL

# Opsi 2: keyword pre-filter (unambiguous signals only)
_KATA_PERHATIAN = frozenset([
    'rusak', 'bocor', 'retak', 'patah', 'hilang', 'lepas', 'macet', 'buntu', 'kotor',
    'sempit', 'perlu perbaik', 'belum ada', 'tidak standart', 'tidak berfungsi',
    'tidak layak', 'tidak sesuai', 'tidak terpasang', 'tidak tersedia', 'tidak ada rambu',
    'perlu ditambah', 'perlu diperbaik', 'kurang', 'berlebih', 'melebihi',
])
_KATA_BAIK = frozenset([
    'kondisi baik', 'berfungsi baik', 'berfungsi dengan baik', 'dalam kondisi baik',
    'bersih dan rapi', 'sesuai standart', 'sesuai standard', 'lengkap dan berfungsi',
    'terpasang dengan baik', 'tersedia dan berfungsi', 'sudah sesuai', 'sudah terpasang',
    'cukup baik', 'masih baik', 'kondisi aman', 'aman dan baik', 'terkondisikan',
    'rfu',
])

def preklasifikasi(catatan: str):
    """Opsi 2: klasifikasi cepat via keyword. Return 'Baik'/'Perhatian'/None."""
    c = catatan.lower()
    for k in _KATA_PERHATIAN:
        if k in c:
            return 'Perhatian'
    for k in _KATA_BAIK:
        if k in c:
            return 'Baik'
    return None

INSPECTION_PROMPT = """Kamu adalah analis HSE tambang batubara.
Klasifikasikan catatan inspeksi ke salah satu status:
- Baik      : kondisi normal, tidak ada masalah
- Perhatian : ada kekurangan atau kondisi yang perlu diperbaiki

Jawab HANYA dengan JSON array: [{"no": "...", "status": "..."}]
Status hanya boleh: Baik atau Perhatian. Jumlah objek = jumlah input."""

SYSTEM_PROMPT = f"""Kamu adalah asisten HSE di perusahaan tambang batubara.
Tugasmu: klasifikasikan sejumlah temuan keselamatan (KTA) ke kategori resmi.

Kategori resmi:
{chr(10).join(f'- {k}' for k in SUB_KATEGORI)}

Aturan:
1. Pilih TEPAT SATU kategori untuk setiap item
2. Jawab HANYA dengan JSON array, format:
   [{{"no": "...", "kategori": "...", "alasan": "..."}}]
3. Jangan pakai kategori di luar daftar di atas
4. Alasan maksimal 1 kalimat singkat Bahasa Indonesia
5. Jumlah objek dalam array harus sama dengan jumlah item input"""


# ── Google Sheets ────────────────────────────────────────────────────────────

def serial_to_iso(val):
    if val == '' or val is None:
        return None
    try:
        return str(date(1899, 12, 30) + timedelta(days=int(float(val))))
    except (ValueError, TypeError):
        s = str(val).strip()[:10]
        # Loloskan hanya kalau formatnya YYYY-MM-DD, tolak nilai seperti '-'
        if len(s) == 10 and s[4] == '-' and s[7] == '-':
            return s
        return None


PAGE_SIZE = 1000

def sb_fetch_all(table, columns):
    """Paginated fetch — Supabase caps tiap request di 1000 baris."""
    all_data, page = [], 0
    while True:
        chunk = sb.table(table).select(columns) \
                  .range(page * PAGE_SIZE, (page + 1) * PAGE_SIZE - 1).execute().data
        all_data.extend(chunk)
        if len(chunk) < PAGE_SIZE:
            break
        page += 1
    return all_data

def sb_upsert(table, rows):
    for i in range(0, len(rows), UPSERT_CHUNK):
        sb.table(table).upsert(rows[i:i+UPSERT_CHUNK]).execute()

def sb_all_nos(table):
    return {r['no'] for r in sb_fetch_all(table, 'no')}

def sb_status_map(table):
    """Returns {no: status} — used for skip-Close logic AND sync-delete."""
    return {r['no']: r['status'] for r in sb_fetch_all(table, 'no,status')}

def stamp_sync(branch):
    """Catat waktu ETL terakhir untuk branch ini (dibaca landing page)."""
    sb.table('etl_sync_status').upsert({
        'branch': branch,
        'last_synced_at': datetime.now(timezone.utc).isoformat(),
    }).execute()
    print(f'  Stempel waktu sync "{branch}" tercatat.')


def get_spreadsheet():
    creds = Credentials.from_service_account_info(
        json.loads(os.environ['GOOGLE_CREDS_JSON']), scopes=SCOPES
    )
    return gspread.authorize(creds).open_by_key(SHEET_ID)


def load_sheet():
    ws   = get_spreadsheet().get_worksheet_by_id(SHEET_GID)
    rows = ws.get_all_values(value_render_option='UNFORMATTED_VALUE')
    return rows[1:]


def load_tta_sheet():
    ws   = get_spreadsheet().worksheet('REPORT TTA')
    rows = ws.get_all_values(value_render_option='UNFORMATTED_VALUE')
    return rows[1:]


def load_inspection_sheet():
    ws   = get_spreadsheet().get_worksheet_by_id(INSPECTION_GID)
    rows = ws.get_all_values(value_render_option='UNFORMATTED_VALUE')
    return rows[1:]


# ── Groq klasifikasi ─────────────────────────────────────────────────────────

def call_with_retry(client, messages):
    for model in MODELS_KTA:
        delay = 5
        for attempt in range(1, MAX_RETRY + 1):
            try:
                resp = client.chat.completions.create(
                    model=model, messages=messages, temperature=0, max_tokens=4096
                )
                if model != MODELS_KTA[0]:
                    print(f'  (fallback model: {model})')
                return resp
            except RateLimitError:
                if attempt == MAX_RETRY:
                    print(f'  Rate limit {model} habis, coba model berikutnya...')
                    break
                print(f'  Rate limit, tunggu {delay}s...')
                time.sleep(delay); delay *= 2
            except APIStatusError as e:
                if e.status_code in (413, 429):
                    print(f'  Error {e.status_code} {model}, coba model berikutnya...')
                    break
                if attempt == MAX_RETRY: raise
                print(f'  API error {e.status_code}, tunggu {delay}s...')
                time.sleep(delay); delay *= 2
    raise Exception('Semua model KTA rate limited / request terlalu besar')


def fuzzy_fix(kategori):
    if kategori in SUB_KATEGORI:
        return kategori, False
    for k in SUB_KATEGORI:
        if k.startswith(kategori) or kategori.startswith(k):
            return k, True
    matches = get_close_matches(kategori, SUB_KATEGORI, n=1, cutoff=0.6)
    return (matches[0], True) if matches else (kategori, False)


def parse_response(raw):
    if '```' in raw:
        raw = raw.split('```')[1].lstrip('json').strip()
    return {item['no']: item for item in json.loads(raw)}


def klasifikasi_inspection(rows):
    """Klasifikasi catatan inspection: Baik atau Perhatian."""
    client = Groq(api_key=os.environ.get('GROQ_API_KEY', ''))
    chunks = [rows[i:i+BATCH_SIZE] for i in range(0, len(rows), BATCH_SIZE)]
    hasil  = {}
    for idx, chunk in enumerate(chunks, 1):
        print(f'  Inspection Groq batch {idx}/{len(chunks)} ({len(chunk)} item)...')
        lines = [
            f'- no: "{sanitize(r[0])}" | inspeksi: "{sanitize(r[5])}" | lokasi: "{sanitize(r[6])}" | catatan: "{sanitize(r[7])}"'
            for r in chunk
        ]
        messages = [
            {'role': 'system', 'content': INSPECTION_PROMPT},
            {'role': 'user',   'content': '\n'.join(lines)},
        ]
        # opsi 1: pakai model ringan khusus inspection
        resp = client.chat.completions.create(
            model=MODEL_INSPECTION, messages=messages, temperature=0, max_tokens=2048
        )
        raw  = resp.choices[0].message.content.strip()
        if '```' in raw:
            raw = raw.split('```')[1].lstrip('json').strip()
        for item in json.loads(raw):
            status = item.get('status', 'Baik')
            if status not in ('Baik', 'Perhatian'):
                status = 'Baik'
            hasil[str(item['no'])] = status
        # Upsert batch ini langsung — jadi tidak hilang kalau crash
        partial = []
        for r in chunk:
            no      = str(r[0]).strip()
            catatan = str(r[7]).strip() if r[7] else ''
            partial.append({
                'no'            : no,
                'tgl'           : serial_to_iso(r[1]),
                'nrp'           : str(r[2]).strip() if r[2] else '',
                'nama'          : str(r[3]).strip() if r[3] else '',
                'dept'          : str(r[4]).strip() if r[4] else '',
                'inspeksi'      : str(r[5]).strip() if r[5] else '',
                'lokasi'        : str(r[6]).strip() if r[6] else '',
                'catatan'       : catatan,
                'lampiran'      : str(r[8]).strip() if len(r) > 8 and r[8] else '',
                'status_catatan': hasil.get(no, 'Baik'),
            })
        sb_upsert('inspection_findings', partial)
        print(f'  Batch {idx} tersimpan.')
        if idx < len(chunks):
            time.sleep(5)
    return hasil


def klasifikasi_groq(rows_lain_lain):
    """Klasifikasi batch via Groq. Kembalikan dict no -> sub_kategori."""
    client  = Groq(api_key=os.environ.get('GROQ_API_KEY', ''))
    chunks  = [rows_lain_lain[i:i+BATCH_SIZE] for i in range(0, len(rows_lain_lain), BATCH_SIZE)]
    hasil   = {}

    for idx, chunk in enumerate(chunks, 1):
        print(f'  Groq batch {idx}/{len(chunks)} ({len(chunk)} item)...')
        lines = [
            f'- no: "{sanitize(r[0])}" | lokasi: "{sanitize(r[9])} - {sanitize(r[10])}" | deskripsi: "{sanitize(r[11])}"'
            for r in chunk
        ]
        messages = [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user',   'content': '\n'.join(lines)},
        ]
        resp  = call_with_retry(client, messages)
        usage = resp.usage.total_tokens
        print(f'  Token: {usage}')
        try:
            parsed = parse_response(resp.choices[0].message.content.strip())
            for no, item in parsed.items():
                kat, _ = fuzzy_fix(item.get('kategori', ''))
                hasil[str(no)] = kat
        except Exception as e:
            print(f'  Gagal parse batch {idx}: {e}')

        # Upsert batch ini langsung — jadi tidak hilang kalau crash
        partial = []
        for r in chunk:
            no       = str(r[0]).strip()
            sub_kat  = hasil.get(no, 'Lain-Lain')
            sub_norm = sub_kat.replace('\xa0', ' ').strip()
            partial.append({
                'no'             : no,
                'tgl'            : serial_to_iso(r[1]),
                'dept_pelapor'   : r[2],
                'nrp_pelapor'    : r[3],
                'pelapor'        : r[4],
                'level'          : r[5],
                'jabatan_pelapor': r[6],
                'posisi_pelapor' : r[7],
                'sub_kategori'   : sub_kat,
                'kategori'       : KATEGORI_MAP.get(sub_norm, 'Lain-Lain'),
                'lokasi'         : r[9],
                'detail_lokasi'  : r[10],
                'deskripsi'      : r[11],
                'dept_pic'       : r[12],
                'nrp_pic'        : r[13],
                'pic'            : r[14],
                'jabatan_pic'    : r[15],
                'posisi_pic'     : r[16],
                'status'         : r[17],
                'perbaikan'      : r[18],
                'lampiran'       : r[20] if len(r) > 20 else '',
            })
        sb_upsert('kta_findings', partial)
        print(f'  Batch {idx} tersimpan.')

        if idx < len(chunks):
            wait = max(5, int(usage / TPM_LIMIT * 62))
            print(f'  Tunggu {wait}s...'); time.sleep(wait)

    return hasil


# ── Main ETL ─────────────────────────────────────────────────────────────────

def main():
    # ── KTA ──────────────────────────────────────────────────────────────────
    print('\n── KTA ──────────────────────────────────────────')
    print('Membaca sheet KTA dari Google Sheets...')
    data = load_sheet()
    print(f'  {len(data)} baris ditemukan.')

    # Identifikasi Lain-Lain
    lain_lain_rows = [r for r in data if str(r[8]).strip() == 'Lain-Lain']
    lain_lain_nos  = [str(r[0]).strip() for r in lain_lain_rows]
    print(f'  {len(lain_lain_rows)} baris sub_kategori "Lain-Lain" (perlu klasifikasi Groq).')

    # Cek Supabase — mana yang sudah pernah diklasifikasi
    sudah = {}
    if lain_lain_nos:
        print(f'  Cek Supabase: mana dari {len(lain_lain_nos)} Lain-Lain yang sudah pernah diklasifikasi...')
        resp = sb.table('kta_findings') \
                 .select('no,sub_kategori') \
                 .in_('no', lain_lain_nos) \
                 .neq('sub_kategori', 'Lain-Lain') \
                 .execute()
        sudah = {r['no']: r['sub_kategori'] for r in resp.data}

    perlu_klasifikasi = [r for r in lain_lain_rows if str(r[0]).strip() not in sudah]
    print(f'  Hasil: {len(sudah)} sudah ada di Supabase (skip), {len(perlu_klasifikasi)} perlu klasifikasi Groq.')

    groq_map = dict(sudah)
    if perlu_klasifikasi:
        print(f'  Mengirim {len(perlu_klasifikasi)} item ke Groq untuk klasifikasi sub_kategori...')
        groq_map.update(klasifikasi_groq(perlu_klasifikasi))
    else:
        print('  Tidak ada item baru untuk Groq.')

    print('  Mapping sub_kategori → kategori untuk semua baris...')
    hasil = []
    tidak_terpetakan = []

    for r in data:
        no           = str(r[0]).strip()
        kategori_raw = str(r[8]).strip() if r[8] != '' else ''
        sub_kategori = groq_map.get(no, 'Lain-Lain') if kategori_raw == 'Lain-Lain' else normalisasi_sub_kategori(kategori_raw)
        sub_norm     = sub_kategori.replace('\xa0', ' ').strip()
        kategori     = KATEGORI_MAP.get(sub_norm, 'Lain-Lain')
        if kategori == 'Lain-Lain' and sub_norm != 'Lain-Lain':
            tidak_terpetakan.append((no, sub_kategori))
        hasil.append({
            'no'             : no,
            'tgl'            : serial_to_iso(r[1]),
            'dept_pelapor'   : r[2],
            'nrp_pelapor'    : r[3],
            'pelapor'        : r[4],
            'level'          : r[5],
            'jabatan_pelapor': r[6],
            'posisi_pelapor' : r[7],
            'sub_kategori'   : sub_kategori,
            'kategori'       : kategori,
            'lokasi'         : r[9],
            'detail_lokasi'  : r[10],
            'deskripsi'      : r[11],
            'dept_pic'       : r[12],
            'nrp_pic'        : r[13],
            'pic'            : r[14],
            'jabatan_pic'    : r[15],
            'posisi_pic'     : r[16],
            'status'         : r[17],
            'perbaikan'      : r[18],
            'lampiran'       : r[20] if len(r) > 20 else '',
        })

    if tidak_terpetakan:
        print(f'  PERHATIAN — {len(tidak_terpetakan)} sub_kategori tidak terpetakan ke KATEGORI_MAP:')
        for no, sk in tidak_terpetakan:
            print(f'    [{no}] {sk}')
    else:
        print(f'  Semua {len(hasil)} baris berhasil dipetakan ke kategori.')

    print('  Fetch status KTA dari Supabase (untuk skip Close & sync delete)...')
    kta_sb    = sb_status_map('kta_findings')
    to_upsert = [r for r in hasil if kta_sb.get(r['no']) != 'Close']
    skipped   = len(hasil) - len(to_upsert)
    print(f'  Upsert {len(to_upsert)} baris (skip {skipped} yang sudah Close)...')
    sb_upsert('kta_findings', to_upsert)

    nos_sheets = {r['no'] for r in hasil}
    nos_db     = set(kta_sb.keys())
    to_delete  = list(nos_db - nos_sheets)
    if to_delete:
        print(f'  Sync delete: {len(to_delete)} baris di Supabase tidak ada di Sheets, menghapus...')
        sb.table('kta_findings').delete().in_('no', to_delete).execute()
    else:
        print('  Sync delete: tidak ada baris yang perlu dihapus.')
    print('KTA selesai.')

    # ── TTA ──────────────────────────────────────────────────────────────────
    print('\n── TTA ──────────────────────────────────────────')
    print('Membaca sheet TTA dari Google Sheets...')
    tta_data = load_tta_sheet()
    print(f'  {len(tta_data)} baris ditemukan.')

    print('  Mapping sub_kategori → kategori (tanpa Groq)...')
    tta_hasil = []
    for r in tta_data:
        no = str(r[0]).strip()
        if not no:
            continue
        sub_kategori_raw = str(r[8]).strip() if r[8] != '' else ''
        sub_kategori = normalisasi_tta_sub_kategori(sub_kategori_raw)
        kategori     = TTA_KATEGORI_MAP.get(sub_kategori, 'Lain-Lain')
        tta_hasil.append({
            'no'             : no,
            'tgl'            : serial_to_iso(r[1]),
            'dept_pelapor'   : r[2],
            'nrp_pelapor'    : r[3],
            'pelapor'        : r[4],
            'level'          : r[5],
            'jabatan_pelapor': r[6],
            'posisi_pelapor' : r[7],
            'sub_kategori'   : sub_kategori,
            'kategori'       : kategori,
            'deskripsi'      : r[9],
            'lokasi'         : r[10],
            'detail_lokasi'  : r[11],
            'dept_pic'       : r[12],
            'nrp_pic'        : r[13],
            'pic'            : r[14],
            'jabatan_pic'    : r[15],
            'posisi_pic'     : r[16],
            'status'         : r[17],
            'perbaikan'      : r[18],
            'lampiran'       : r[19] if len(r) > 19 else '',
        })

    print('  Fetch status TTA dari Supabase (untuk skip Close & sync delete)...')
    tta_sb        = sb_status_map('tta_findings')
    tta_to_upsert = [r for r in tta_hasil if tta_sb.get(r['no']) != 'Close']
    tta_skipped   = len(tta_hasil) - len(tta_to_upsert)
    print(f'  Upsert {len(tta_to_upsert)} baris (skip {tta_skipped} yang sudah Close)...')
    sb_upsert('tta_findings', tta_to_upsert)

    nos_tta_sheets = {r['no'] for r in tta_hasil}
    nos_tta_db     = set(tta_sb.keys())
    to_delete_tta  = list(nos_tta_db - nos_tta_sheets)
    if to_delete_tta:
        print(f'  Sync delete: {len(to_delete_tta)} baris di Supabase tidak ada di Sheets, menghapus...')
        sb.table('tta_findings').delete().in_('no', to_delete_tta).execute()
    else:
        print('  Sync delete: tidak ada baris yang perlu dihapus.')
    print('TTA selesai.')

    # ── INSPECTION ────────────────────────────────────────────────────────────
    print('\n── Inspection ───────────────────────────────────')
    print('Membaca sheet Inspection dari Google Sheets...')
    insp_data = load_inspection_sheet()
    print(f'  {len(insp_data)} baris ditemukan.')

    insp_nos = {str(r[0]).strip() for r in insp_data if str(r[0]).strip()}

    print('  Fetch data Inspection dari Supabase (cache no & catatan, paginated)...')
    insp_sb       = sb_fetch_all('inspection_findings', 'no,catatan,status_catatan')
    sudah_insp    = {r['no']: r['status_catatan'] for r in insp_sb if r['status_catatan'] and r['no'] in insp_nos}
    catatan_cache = {r['catatan'].lower().strip(): r['status_catatan']
                     for r in insp_sb
                     if r['catatan'] and r['status_catatan'] and r['status_catatan'] != 'Kosong'}
    print(f'  {len(insp_sb)} baris di-fetch dari Supabase, {len(sudah_insp)} no match sheet, {len(catatan_cache)} entri catatan-cache.')

    print('  Klasifikasi status_catatan per baris (5 layer):')
    groq_insp  = dict(sudah_insp)
    perlu_insp = []
    n_skip_kosong = n_nihil = n_keyword = n_catcache = 0
    for r in insp_data:
        no      = str(r[0]).strip()
        catatan = str(r[7]).strip() if r[7] else ''
        if no in sudah_insp:
            # Izinkan reklasifikasi jika keyword sekarang berbeda dari yang tersimpan
            # (koreksi false positive / false negative dari Groq di run sebelumnya)
            kw = preklasifikasi(catatan) if catatan else None
            if kw is None or kw == sudah_insp[no]:
                continue                      # Layer 1: sudah ada di Supabase, tidak ada perubahan
        if not catatan:
            n_skip_kosong += 1; continue      # Layer 2a: catatan kosong → Kosong
        if is_nihil(catatan):
            n_nihil += 1; continue            # Layer 2b: catatan nihil → Baik
        pk = preklasifikasi(catatan)
        if pk:
            groq_insp[no] = pk
            n_keyword += 1; continue          # Layer 3: keyword pre-filter
        cc = catatan_cache.get(catatan.lower().strip())
        if cc:
            groq_insp[no] = cc
            n_catcache += 1; continue         # Layer 4: cache teks catatan
        perlu_insp.append(r)                  # Layer 5: perlu Groq

    print(f'    Layer 1 (sudah di Supabase) : {len(sudah_insp)} baris → skip')
    print(f'    Layer 2 (kosong/nihil)       : {n_skip_kosong + n_nihil} baris → Kosong/Baik langsung')
    print(f'    Layer 3 (keyword)            : {n_keyword} baris → Baik/Perhatian langsung')
    print(f'    Layer 4 (catatan-cache)      : {n_catcache} baris → reuse hasil sebelumnya')
    print(f'    Layer 5 (Groq)               : {len(perlu_insp)} baris → perlu klasifikasi AI')

    if perlu_insp:
        print(f'  Mengirim {len(perlu_insp)} catatan ke Groq ({MODEL_INSPECTION})...')
        groq_insp.update(klasifikasi_inspection(perlu_insp))
    else:
        print('  Tidak ada item yang perlu dikirim ke Groq.')

    print('  Menyusun data final & upsert ke Supabase...')
    insp_hasil = []
    for r in insp_data:
        no = str(r[0]).strip()
        if not no:
            continue
        catatan = str(r[7]).strip() if r[7] else ''
        insp_hasil.append({
            'no'            : no,
            'tgl'           : serial_to_iso(r[1]),
            'nrp'           : str(r[2]).strip() if r[2] else '',
            'nama'          : str(r[3]).strip() if r[3] else '',
            'dept'          : str(r[4]).strip() if r[4] else '',
            'inspeksi'      : str(r[5]).strip() if r[5] else '',
            'lokasi'        : str(r[6]).strip() if r[6] else '',
            'catatan'       : catatan,
            'lampiran'      : str(r[8]).strip() if len(r) > 8 and r[8] else '',
            'status_catatan': 'Kosong' if not catatan else ('Baik' if is_nihil(catatan) else groq_insp.get(no, 'Baik')),
        })

    print(f'  Upsert {len(insp_hasil)} baris ke Supabase...')
    sb_upsert('inspection_findings', insp_hasil)

    nos_insp_sheets = {r['no'] for r in insp_hasil}
    nos_insp_db     = sb_all_nos('inspection_findings')
    to_delete_insp  = list(nos_insp_db - nos_insp_sheets)
    if to_delete_insp:
        print(f'  Sync delete: {len(to_delete_insp)} baris di Supabase tidak ada di Sheets, menghapus...')
        sb.table('inspection_findings').delete().in_('no', to_delete_insp).execute()
    else:
        print('  Sync delete: tidak ada baris yang perlu dihapus.')
    print('Inspection selesai.')
    stamp_sync('ss6')
    # DIZA sengaja TIDAK diproses di sini — punya pipeline terpisah
    # (etl_diza_download_mirror.py + etl_diza_supabase.py, dijalankan via
    # master_diza_etl.py / job "etl-diza"). Dulu ada duplikat logic DIZA di
    # sini yang jalan BERSAMAAN dengan pipeline dedicated-nya (race condition
    # 2 parser beda nulis ke tabel yang sama) — makanya dihapus.


if __name__ == '__main__':
    main()
