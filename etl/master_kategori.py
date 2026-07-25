"""
Master kategori & sub kategori KTA/TTA.
- *_NORMALISASI : sub_kategori mentah dari sheet sumber (ppa-dmp.net) -> nama baku
                  yang dipakai di Supabase & dashboard (hasil rombakan taksonomi).
- SUB_KATEGORI  : daftar resmi nama baku (untuk klasifikasi LLM saat "Lain-Lain")
- KATEGORI_MAP  : sub kategori baku -> kategori high-level (untuk analisis)
"""

# ── KTA ──────────────────────────────────────────────────────────────────────

SUB_KATEGORI_NORMALISASI = {
    "Blindstop vegetasi"                        : "Tertutup dengan Tanaman",
    "Pohon tumbang"                             : "Pohon Tumbang",
    "Penerangan/pencahayaan"                    : "Penerangan/Pencahayaan",
    "Lingkungan Kerja"                          : "Lingkungan Kerja",
    "Standart Kerja"                            : "Standar Kerja",
    "Kelayakan Bangunan"                        : "Kelayakan Bangunan",
    "Geotek & Hidrologi"                        : "Geotek & Hidrologi",
    "Pelindung / pembatas tidak layak"          : "Pelindung/Pembatas Tidak Layak",
    "APD tidak layak"                           : "APD Tidak Layak",
    "Keterbatasan gerak / tempat"               : "Keterbatasan Gerak/Tempat",
    "Sistem peringatan yang kurang"             : "Rambu & Peringatan Tidak Memadai",
    "Bahaya kebakaran dan atau peledakan"       : "Bahaya Kebakaran/Peledakan",
    "Tata lingkungan yang buruk / tidak teratur": "Tata Lingkungan Tidak Teratur",
    "Paparan / Pajanan Kebisingan"              : "Paparan Kebisingan",
    "Paparan / Pajanan Radiasi"                 : "Paparan Radiasi",
    "Suhu yang ekstrim (tinggi/rendah)"         : "Suhu Ekstrim (Tinggi/Rendah)",
    "Bundwal Tidak Standart"                    : "Bundwal Nonstandar",
    "Jalan Undulating"                          : "Undulating",
    "Jalan Blind Spot"                          : "Jalan Blind Spot",
    "Superelevasi Salah"                        : "Superelevasi Salah",
    "Jalan Licin"                               : "Jalan Licin",
    "Batu Menggantung / Rawan Longsor"          : "Batu Menggantung/Rawan Longsor",
    "Front Tidak Standart"                      : "Front Nonstandar",
    "Lebar, Grade Jalan Tidak Standart"         : "Lebar Jalan Nonstandar",
    "Berkabut (Jarak Pandang Terbatas)"         : "Berkabut / Jarak Pandang Terbatas",
    "Panel Listrik Tidak Standart"              : "Panel/Kabel Listrik Nonstandar",
    "Kabel / Sambungan Terkelupas"              : "Panel/Kabel Listrik Nonstandar",
    "Ceceran / Tumpahan B3"                     : "Ceceran/Tumpahan B3 (Hidrokarbon)",
    "Salah Peletakan / Penempatan"              : "Objek/Material Salah Diletakkan",
    "Tidak Ada Demarkasi"                       : "Rambu & Peringatan Tidak Memadai",
    "Tidak Ada Rambu / Symbol"                  : "Rambu & Peringatan Tidak Memadai",
    "Safety Device Abnormal (Rem, APAR, Seat Belt, Emergency STOP, Lampu dll.)": "Safety Device Abnormal (Rem, APAR, dll.)",
    "Peralatan Tidak Standart / Rusak"          : "Peralatan Nonstandar/Rusak",
    "Disposal Retak / Patah"                    : "Disposal Nonstandar (Retak/Patah)",
    "Alat Kesehatan"                            : "Alat Kesehatan",
    "Material batu lepas"                       : "Batu Lepas",
    "Over Load Muatan"                          : "Over Load Muatan",
    "Over Dimensi OB"                           : "Over Dimensi OB",
    "Over Dimensi Coal"                         : "Over Dimensi Coal",
    "Jalan Pemisah Muatan & Kosongan"           : "Tidak Terdapat Pemisah Muatan dan Kosongan",
    "Drainage tidak standart"                   : "Drainase Nonstandar",
    "Kemiringan jalan (Crossfall)"              : "Kemiringan Jalan (Crossfall)",
    "Area beda tinggi"                          : "Area Beda Tinggi (Geoteknik)",
    "Grade Jalan tidak standart"                : "Grade Jalan Nonstandar",
    "Disposal tidak standart"                   : "Disposal Nonstandar (Retak/Patah)",
    "Mining road tidak standart"                : "Mining Road Nonstandar",
    "Tumpukan material spoil"                   : "Tumpukan Spoil",
    "Sedimentasi"                               : "Sedimentasi",
    "Bahaya binatang (ular, lebah dll)"         : "Bahaya Binatang",
    "Sampah"                                    : "Sampah",
    "Tumpah/jatuhan bolder"                     : "Tumpah/Jatuhan Bolder",
    "Ceceran Hidrokarbon"                       : "Ceceran/Tumpahan B3 (Hidrokarbon)",
    "Ceceran batubara"                          : "Ceceran Batubara",
}

SUB_KATEGORI = sorted(set(SUB_KATEGORI_NORMALISASI.values()))

KATEGORI_MAP = {
    # 1. Kondisi Jalan
    "Undulating"                                : "Kondisi Jalan",
    "Jalan Licin"                                : "Kondisi Jalan",
    "Jalan Blind Spot"                           : "Kondisi Jalan",
    "Lebar Jalan Nonstandar"                     : "Kondisi Jalan",
    "Grade Jalan Nonstandar"                     : "Kondisi Jalan",
    "Kemiringan Jalan (Crossfall)"               : "Kondisi Jalan",
    "Superelevasi Salah"                         : "Kondisi Jalan",
    "Bundwal Nonstandar"                         : "Kondisi Jalan",
    "Tidak Terdapat Pemisah Muatan dan Kosongan" : "Kondisi Jalan",
    "Mining Road Nonstandar"                     : "Kondisi Jalan",
    "Berkabut / Jarak Pandang Terbatas"          : "Kondisi Jalan",

    # 2. Lingkungan (Kondisi)
    "Lingkungan Kerja"             : "Lingkungan (Kondisi)",
    "Tata Lingkungan Tidak Teratur": "Lingkungan (Kondisi)",
    "Penerangan/Pencahayaan"       : "Lingkungan (Kondisi)",

    # 3. Kebersihan (Kondisi)
    "Sampah"              : "Kebersihan (Kondisi)",
    "Drainase Nonstandar" : "Kebersihan (Kondisi)",
    "Sedimentasi"         : "Kebersihan (Kondisi)",

    # 4. Rambu & Penanda (Kondisi)
    "Rambu & Peringatan Tidak Memadai" : "Rambu & Penanda (Kondisi)",
    "Tertutup dengan Tanaman"          : "Rambu & Penanda (Kondisi)",

    # 5. Kondisi Alat & Sarana
    "Peralatan Nonstandar/Rusak"               : "Kondisi Alat & Sarana",
    "Safety Device Abnormal (Rem, APAR, dll.)" : "Kondisi Alat & Sarana",
    "Panel/Kabel Listrik Nonstandar"           : "Kondisi Alat & Sarana",
    "Kelayakan Bangunan"                       : "Kondisi Alat & Sarana",
    "Alat Kesehatan"                           : "Kondisi Alat & Sarana",

    # 6. Geoteknik & Disposal (Kondisi)
    "Batu Menggantung/Rawan Longsor"    : "Geoteknik & Disposal (Kondisi)",
    "Geotek & Hidrologi"                : "Geoteknik & Disposal (Kondisi)",
    "Disposal Nonstandar (Retak/Patah)" : "Geoteknik & Disposal (Kondisi)",
    "Front Nonstandar"                  : "Geoteknik & Disposal (Kondisi)",
    "Area Beda Tinggi (Geoteknik)"      : "Geoteknik & Disposal (Kondisi)",
    "Batu Lepas"                        : "Geoteknik & Disposal (Kondisi)",
    "Tumpukan Spoil"                    : "Geoteknik & Disposal (Kondisi)",
    "Pohon Tumbang"                     : "Geoteknik & Disposal (Kondisi)",

    # 7. Ceceran & Material (Kondisi)
    "Ceceran/Tumpahan B3 (Hidrokarbon)" : "Ceceran & Material (Kondisi)",
    "Ceceran Batubara"                  : "Ceceran & Material (Kondisi)",
    "Tumpah/Jatuhan Bolder"             : "Ceceran & Material (Kondisi)",
    "Over Dimensi Coal"                 : "Ceceran & Material (Kondisi)",
    "Over Dimensi OB"                   : "Ceceran & Material (Kondisi)",
    "Over Load Muatan"                  : "Ceceran & Material (Kondisi)",

    # 8. Standar Kerja & APD (Kondisi)
    "Standar Kerja"                   : "Standar Kerja & APD (Kondisi)",
    "APD Tidak Layak"                 : "Standar Kerja & APD (Kondisi)",
    "Pelindung/Pembatas Tidak Layak"  : "Standar Kerja & APD (Kondisi)",
    "Objek/Material Salah Diletakkan" : "Standar Kerja & APD (Kondisi)",
    "Keterbatasan Gerak/Tempat"       : "Standar Kerja & APD (Kondisi)",

    # 9. Bahaya K3 (Kondisi)
    "Bahaya Kebakaran/Peledakan"   : "Bahaya K3 (Kondisi)",
    "Bahaya Binatang"              : "Bahaya K3 (Kondisi)",
    "Suhu Ekstrim (Tinggi/Rendah)" : "Bahaya K3 (Kondisi)",
    "Paparan Kebisingan"           : "Bahaya K3 (Kondisi)",
    "Paparan Radiasi"              : "Bahaya K3 (Kondisi)",
}

KATEGORI_LIST = sorted(set(KATEGORI_MAP.values()))


def get_kategori(sub: str) -> str:
    return KATEGORI_MAP.get(sub, "Lain-Lain")


def normalisasi_sub_kategori(raw: str) -> str:
    """Raw sub_kategori dari sheet (ppa-dmp.net) -> nama baku Supabase/dashboard.
    Kalau raw tidak dikenali (belum ada di daftar), dikembalikan apa adanya
    (nanti jatuh ke kategori 'Lain-Lain' lewat KATEGORI_MAP)."""
    return SUB_KATEGORI_NORMALISASI.get(str(raw).replace("\xa0", " ").strip(), raw)


# ── TTA ──────────────────────────────────────────────────────────────────────

TTA_SUB_KATEGORI_NORMALISASI = {
    # Pemakaian APD
    "Tidak memakai APD Safety Helm"                : "Safety Helm (Tidak Dipakai/Salah Pakai)",
    "Salah menggunakan APD Safety Helm"            : "Safety Helm (Tidak Dipakai/Salah Pakai)",
    "Tidak memakai APD Safety Glass"               : "Safety Glass (Tidak Dipakai/Salah Pakai)",
    "Salah menggunakan APD Safety Glass"           : "Safety Glass (Tidak Dipakai/Salah Pakai)",
    "Tidak memakai APD Seragam tanpa Reflektor"    : "Seragam tanpa Reflector (Tidak Dipakai/Salah Pakai)",
    "Salah menggunakan APD Seragam tanpa Reflektor": "Seragam tanpa Reflector (Tidak Dipakai/Salah Pakai)",
    "Tidak memakai APD Seragam tanpa Reflector"    : "Seragam tanpa Reflector (Tidak Dipakai/Salah Pakai)",  # alias ejaan sheet
    "Salah menggunakan APD Seragam tanpa Reflector": "Seragam tanpa Reflector (Tidak Dipakai/Salah Pakai)",  # alias ejaan sheet
    "Tidak memakai APD Safety Shoes"               : "Safety Shoes (Tidak Dipakai/Salah Pakai)",
    "Salah menggunakan APD Safety Shoes"           : "Safety Shoes (Tidak Dipakai/Salah Pakai)",

    # Pelanggaran Prosedur & Pemeriksaan
    "Tidak mengikuti prosedur"             : "Tidak Mengikuti Prosedur",
    "Tidak menggikuti prosedur"            : "Tidak Mengikuti Prosedur",  # alias ejaan sheet
    "Tidak melakukan pemeriksaan"          : "Tidak Melakukan Pemeriksaan",
    "Gagal Mengidentifikasi potensi Bahaya": "Gagal Identifikasi Bahaya",
    "Tidak melakukan koreksi pekerjaan"    : "Tidak Koreksi Pekerjaan",
    "Gagal memberi peringatan"             : "Gagal Memberi Peringatan",

    # Penyalahgunaan Alat Pengaman
    "Menggunakan alat secara tidak benar"    : "Menggunakan Alat Tidak Benar",
    "Membuat alat pengaman tidak berfungsi"  : "Menonaktifkan Alat Pengaman",
    "Memakai peralatan yang rusak"           : "Memakai Peralatan Rusak",
    "Gagal Mengamankan / Mengencangkan"      : "Gagal Mengamankan/Mengencangkan",
    "Menghilangkan / Merusak alat pengaman"  : "Menghilangkan/Merusak Alat Pengaman",
    "Memperbaiki alat yang sedang menyala"   : "Memperbaiki Alat Menyala",
    "Mengoperasikan alat yang bukan wewenang": "Mengoperasikan Alat Tanpa Wewenang",

    # Perilaku & Kedisiplinan
    "Berada pada posisi yang salah / tidak aman" : "Posisi Kerja Tidak Aman",
    "Pelanggaran keamanan"                       : "Pelanggaran Keamanan",
    "Merokok ditepat yang salah"                 : "Merokok di Tempat Salah",
    "Pelanggaran bekerja di ketinggian"          : "Pelanggaran Kerja di Ketinggian",
    "Bercanda berlebihan / bermain-main"         : "Bercanda Berlebihan",
    "Beroperasi dengan kecepatan yang tidak aman": "Kecepatan Tidak Aman",
    "Di bawah pengaruh obat / Alkohol"           : "Di Bawah Pengaruh Obat/Alkohol",

    # Pengoperasian Tambang & Alat Berat
    "Kelayakan / Penggunaan Tools"       : "Kelayakan/Penggunaan Tools",
    "Kondisi kendaraan"                  : "Kondisi Kendaraan",
    "Pengoperasian kendaraan"            : "Pengoperasian Kendaraan",
    "Pelanggaran dumping di disposal"    : "Pelanggaran Dumping",
    "Pelanggaran OB removal"             : "Pelanggaran OB Removal",
    "Pelanggaran coal getting"           : "Pelanggaran Coal Getting",
    "Pemuatan / Penyimpanan tidak sesuai": "Pemuatan & Penyimpanan Tidak Sesuai",
    "Pemuatan/loading tidak tepat"       : "Pemuatan & Penyimpanan Tidak Sesuai",
    "Posisi / Penempatan tidak sesuai"   : "Posisi Kerja Tidak Aman",  # pindah tema -> Perilaku & Kedisiplinan
    "Pengangkatan tidak sesuai"          : "Pengangkatan Tidak Sesuai",

    # Pengelolaan Lingkungan & Limbah
    "House keeping"                    : "House Keeping (Perilaku)",
    "Lingkungan kerja"                 : "Lingkungan Kerja (Perilaku)",
    "Limbah B3 / B3"                   : "Limbah/Sampah B3 (Perilaku)",
    "Sampah B3"                        : "Limbah/Sampah B3 (Perilaku)",
    "Sampah Organik"                   : "Sampah Organik (Perilaku)",
    "Sampah Anorganik"                 : "Sampah Anorganik (Perilaku)",
    "Salah penempatan/ salah peletakan": "Posisi Kerja Tidak Aman",  # pindah tema -> Perilaku & Kedisiplinan

    # Pemenuhan Infrastruktur & Geoteknik
    "Perawatan jalan"     : "Standar & Perawatan Jalan (Perilaku)",
    "Standart jalan"      : "Standar & Perawatan Jalan (Perilaku)",
    "Geotek dan hidrologi": "Geotek & Hidrologi (Perilaku)",
    "Area parkir"         : "Area Parkir (Perilaku)",
    "Rambu"               : "Rambu (Perilaku)",

    # Pelaksanaan SOP & Pengawasan
    "Izin kerja"                  : "Izin Kerja",
    "Pengawasan"                  : "Pengawasan",
    "Kelengkapan tanggap darurat" : "Tanggap Darurat (Perilaku)",
    "External Issue"              : "External Issue (Perilaku)",

    # Penanganan Bahaya Spesifik (K3)
    "Bahaya biologi"   : "Bahaya Biologi (Perilaku)",
    "Bahaya elektrikal": "Bahaya Elektrikal (Perilaku)",
    "Bahaya Ergonomi"  : "Bahaya Ergonomi",
}

TTA_SUB_KATEGORI = sorted(set(TTA_SUB_KATEGORI_NORMALISASI.values()))

TTA_KATEGORI_MAP = {
    # Pemakaian APD
    "Safety Helm (Tidak Dipakai/Salah Pakai)"            : "Pemakaian APD",
    "Safety Glass (Tidak Dipakai/Salah Pakai)"           : "Pemakaian APD",
    "Seragam tanpa Reflector (Tidak Dipakai/Salah Pakai)": "Pemakaian APD",
    "Safety Shoes (Tidak Dipakai/Salah Pakai)"           : "Pemakaian APD",

    # Pelanggaran Prosedur & Pemeriksaan
    "Tidak Mengikuti Prosedur"   : "Pelanggaran Prosedur & Pemeriksaan",
    "Tidak Melakukan Pemeriksaan": "Pelanggaran Prosedur & Pemeriksaan",
    "Gagal Identifikasi Bahaya"  : "Pelanggaran Prosedur & Pemeriksaan",
    "Tidak Koreksi Pekerjaan"    : "Pelanggaran Prosedur & Pemeriksaan",
    "Gagal Memberi Peringatan"   : "Pelanggaran Prosedur & Pemeriksaan",

    # Penyalahgunaan Alat Pengaman
    "Menggunakan Alat Tidak Benar"       : "Penyalahgunaan Alat Pengaman",
    "Menonaktifkan Alat Pengaman"        : "Penyalahgunaan Alat Pengaman",
    "Memakai Peralatan Rusak"            : "Penyalahgunaan Alat Pengaman",
    "Gagal Mengamankan/Mengencangkan"    : "Penyalahgunaan Alat Pengaman",
    "Menghilangkan/Merusak Alat Pengaman": "Penyalahgunaan Alat Pengaman",
    "Memperbaiki Alat Menyala"           : "Penyalahgunaan Alat Pengaman",
    "Mengoperasikan Alat Tanpa Wewenang" : "Penyalahgunaan Alat Pengaman",

    # Perilaku & Kedisiplinan
    "Posisi Kerja Tidak Aman"        : "Perilaku & Kedisiplinan",
    "Pelanggaran Keamanan"           : "Perilaku & Kedisiplinan",
    "Merokok di Tempat Salah"        : "Perilaku & Kedisiplinan",
    "Pelanggaran Kerja di Ketinggian": "Perilaku & Kedisiplinan",
    "Bercanda Berlebihan"            : "Perilaku & Kedisiplinan",
    "Kecepatan Tidak Aman"           : "Perilaku & Kedisiplinan",
    "Di Bawah Pengaruh Obat/Alkohol" : "Perilaku & Kedisiplinan",

    # Pengoperasian Tambang & Alat Berat
    "Kelayakan/Penggunaan Tools"         : "Pengoperasian Tambang & Alat Berat",
    "Kondisi Kendaraan"                  : "Pengoperasian Tambang & Alat Berat",
    "Pengoperasian Kendaraan"            : "Pengoperasian Tambang & Alat Berat",
    "Pelanggaran Dumping"                : "Pengoperasian Tambang & Alat Berat",
    "Pelanggaran OB Removal"             : "Pengoperasian Tambang & Alat Berat",
    "Pelanggaran Coal Getting"           : "Pengoperasian Tambang & Alat Berat",
    "Pemuatan & Penyimpanan Tidak Sesuai": "Pengoperasian Tambang & Alat Berat",
    "Pengangkatan Tidak Sesuai"          : "Pengoperasian Tambang & Alat Berat",

    # Pengelolaan Lingkungan & Limbah
    "House Keeping (Perilaku)"   : "Pengelolaan Lingkungan & Limbah",
    "Lingkungan Kerja (Perilaku)": "Pengelolaan Lingkungan & Limbah",
    "Limbah/Sampah B3 (Perilaku)": "Pengelolaan Lingkungan & Limbah",
    "Sampah Organik (Perilaku)"  : "Pengelolaan Lingkungan & Limbah",
    "Sampah Anorganik (Perilaku)": "Pengelolaan Lingkungan & Limbah",

    # Pemenuhan Infrastruktur & Geoteknik
    "Standar & Perawatan Jalan (Perilaku)": "Pemenuhan Infrastruktur & Geoteknik",
    "Geotek & Hidrologi (Perilaku)"       : "Pemenuhan Infrastruktur & Geoteknik",
    "Area Parkir (Perilaku)"              : "Pemenuhan Infrastruktur & Geoteknik",
    "Rambu (Perilaku)"                    : "Pemenuhan Infrastruktur & Geoteknik",

    # Pelaksanaan SOP & Pengawasan
    "Izin Kerja"                 : "Pelaksanaan SOP & Pengawasan",
    "Pengawasan"                 : "Pelaksanaan SOP & Pengawasan",
    "Tanggap Darurat (Perilaku)" : "Pelaksanaan SOP & Pengawasan",
    "External Issue (Perilaku)"  : "Pelaksanaan SOP & Pengawasan",

    # Penanganan Bahaya Spesifik (K3)
    "Bahaya Biologi (Perilaku)"   : "Penanganan Bahaya Spesifik (K3)",
    "Bahaya Elektrikal (Perilaku)": "Penanganan Bahaya Spesifik (K3)",
    "Bahaya Ergonomi"             : "Penanganan Bahaya Spesifik (K3)",
}

TTA_KATEGORI_ORDER = [
    "Pengelolaan Lingkungan & Limbah", "Pemakaian APD", "Pengoperasian Tambang & Alat Berat",
    "Perilaku & Kedisiplinan", "Pemenuhan Infrastruktur & Geoteknik",
    "Pelanggaran Prosedur & Pemeriksaan", "Penanganan Bahaya Spesifik (K3)",
    "Pelaksanaan SOP & Pengawasan", "Penyalahgunaan Alat Pengaman",
]


def normalisasi_tta_sub_kategori(raw: str) -> str:
    """Raw sub_kategori dari sheet (ppa-dmp.net) -> nama baku Supabase/dashboard.
    Kalau raw tidak dikenali, dikembalikan apa adanya (jatuh ke 'Lain-Lain')."""
    return TTA_SUB_KATEGORI_NORMALISASI.get(str(raw).replace("\xa0", " ").strip(), raw)
