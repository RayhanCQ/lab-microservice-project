from pathlib import Path
from datetime import date

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "Laporan_Arsitektur_Microservices_Laboratorium.docx"
ASSETS = ROOT / "report_assets"
ASSETS.mkdir(exist_ok=True)

BLUE = "#1F4E78"
LIGHT_BLUE = "#D9EAF7"
PALE_BLUE = "#EFF6FC"
GRID = "#D9D9D9"
TEXT = "#1F1F1F"
GREEN = "#2E7D32"
RED = "#C62828"


def color(value):
    return value if value.startswith("#") else "#" + value


def ooxml_color(value):
    return value.replace("#", "")


def font(size, bold=False):
    candidates = [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def rounded_box(draw, box, fill, outline=BLUE, radius=28, width=4):
    draw.rounded_rectangle(box, radius=radius, fill=color(fill), outline=color(outline), width=width)


def centered(draw, box, text, font_obj, fill=TEXT, spacing=6):
    left, top, right, bottom = box
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font_obj)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total = sum(heights) + spacing * (len(lines) - 1)
    y = top + ((bottom - top) - total) / 2
    for line, w, h in zip(lines, widths, heights):
        draw.text((left + ((right - left) - w) / 2, y), line, font=font_obj, fill=color(fill))
        y += h + spacing


def arrow(draw, start, end, fill=BLUE, width=7, label=None, label_at=None):
    fill = color(fill)
    draw.line([start, end], fill=fill, width=width)
    x1, y1 = start
    x2, y2 = end
    if abs(x2 - x1) >= abs(y2 - y1):
        points = [(x2, y2), (x2 - 18 if x2 > x1 else x2 + 18, y2 - 11), (x2 - 18 if x2 > x1 else x2 + 18, y2 + 11)]
    else:
        points = [(x2, y2), (x2 - 11, y2 - 18 if y2 > y1 else y2 + 18), (x2 + 11, y2 - 18 if y2 > y1 else y2 + 18)]
    draw.polygon(points, fill=fill)
    if label:
        x, y = label_at or ((x1 + x2) / 2, (y1 + y2) / 2)
        f = font(28, True)
        bbox = draw.textbbox((0, 0), label, font=f)
        draw.rounded_rectangle((x - (bbox[2]-bbox[0])/2 - 10, y - 26, x + (bbox[2]-bbox[0])/2 + 10, y + 28), radius=8, fill="white")
        draw.text((x - (bbox[2]-bbox[0])/2, y - 18), label, font=f, fill=fill)


def make_architecture():
    image = Image.new("RGB", (2200, 1280), "white")
    draw = ImageDraw.Draw(image)
    title = font(52, True)
    label = font(34, True)
    body = font(28)
    draw.text((80, 54), "Arsitektur Sistem Peminjaman dan Inventaris Laboratorium", font=title, fill=TEXT)
    draw.rounded_rectangle((70, 145, 2130, 1160), radius=36, outline="#B7C9D8", width=4, fill="#FAFCFE")
    rounded_box(draw, (140, 370, 610, 760), "EAF5EA", GREEN)
    centered(draw, (170, 410, 580, 695), "ESP32 Wokwi\nTombol pinjam dan kembali\nLED status stok", label)
    draw.text((185, 835), "Perangkat simulasi", font=body, fill=TEXT)

    rounded_box(draw, (810, 310, 1350, 510), "FFF4DD", "A56A00")
    centered(draw, (840, 340, 1320, 480), "Broker MQTT\nPublik atau milik kampus", label)
    draw.text((895, 550), "Topik event dan status", font=body, fill=TEXT)

    rounded_box(draw, (1530, 190, 2050, 530), "EAF2F8", BLUE)
    centered(draw, (1560, 235, 2020, 440), "Service A Cloud\nInventaris Alat\nFlask dan SQLite", label)
    rounded_box(draw, (1635, 610, 1945, 770), "FFFFFF", BLUE, radius=18, width=3)
    centered(draw, (1655, 635, 1925, 745), "Database Inventaris\nAlat stok kondisi lokasi", body)
    arrow(draw, (1790, 530), (1790, 610), BLUE, label="SQL", label_at=(1845, 567))

    rounded_box(draw, (1450, 770, 2050, 1035), "EDF7F6", "26766E")
    centered(draw, (1480, 805, 2020, 980), "Service B Lokal\nPeminjaman dan Pengembalian\nFlask dan SQLite", label)
    rounded_box(draw, (1580, 1060, 1920, 1140), "FFFFFF", "26766E", radius=18, width=3)
    centered(draw, (1600, 1070, 1900, 1130), "Database Peminjaman", body)
    arrow(draw, (1750, 1035), (1750, 1060), "26766E", label="SQL", label_at=(1810, 1048))

    arrow(draw, (610, 470), (810, 405), "A56A00", label="MQTT scan", label_at=(700, 365))
    arrow(draw, (810, 455), (610, 570), "A56A00", label="MQTT hasil status", label_at=(705, 635))
    arrow(draw, (1350, 405), (1530, 360), "A56A00", label="MQTT status", label_at=(1450, 285))
    arrow(draw, (1350, 455), (1450, 900), "A56A00", label="MQTT scan", label_at=(1350, 720))
    arrow(draw, (1450, 825), (1530, 500), BLUE, label="REST API", label_at=(1440, 650))
    image.save(ASSETS / "architecture.png")


def make_circuit():
    image = Image.new("RGB", (2200, 1280), "white")
    draw = ImageDraw.Draw(image)
    title = font(52, True)
    label = font(32, True)
    small = font(27)
    draw.text((80, 54), "Skema Rangkaian Simulasi ESP32 Wokwi", font=title, fill=TEXT)
    rounded_box(draw, (760, 180, 1440, 1050), "EAF2F8", BLUE)
    centered(draw, (820, 250, 1380, 390), "ESP32 DevKit V4", font(44, True))
    pins = [("GPIO 2", 500), ("GPIO 15", 650), ("GPIO 4", 800), ("GPIO 5", 950)]
    for pin, y in pins:
        draw.ellipse((1290, y-16, 1322, y+16), fill=BLUE)
        draw.text((970, y-18), pin, font=label, fill=TEXT)
    components = [
        ((1580, 430, 2040, 570), "LED Hijau\nStok tersedia", "DFF2DF", GREEN),
        ((1580, 580, 2040, 720), "LED Merah\nStok habis", "FCE4E4", RED),
        ((1580, 730, 2040, 870), "Tombol Hijau\nPINJAM", "EAF5EA", GREEN),
        ((1580, 880, 2040, 1020), "Tombol Kuning\nKEMBALI", "FFF4DD", "#A56A00"),
    ]
    for (box, text, fill, outline), (_, y) in zip(components, pins):
        rounded_box(draw, box, fill, outline, radius=22)
        centered(draw, box, text, label)
        draw.line((1322, y, 1580, (box[1]+box[3])//2), fill=color(outline), width=7)
        draw.polygon([(1580, (box[1]+box[3])//2), (1558, (box[1]+box[3])//2 - 12), (1558, (box[1]+box[3])//2 + 12)], fill=color(outline))
    draw.line((1550, 1110, 2050, 1110), fill=TEXT, width=4)
    draw.text((1750, 1135), "GND bersama", font=label, fill=TEXT)
    draw.text((140, 250), "Koneksi utama", font=font(40, True), fill=TEXT)
    notes = [
        "GPIO 2  -> anoda LED hijau; katoda -> GND",
        "GPIO 15 -> anoda LED merah; katoda -> GND",
        "GPIO 4  -> tombol pinjam; terminal lain -> GND",
        "GPIO 5  -> tombol kembali; terminal lain -> GND",
        "Tombol memakai INPUT_PULLUP sehingga aktif saat LOW.",
    ]
    y = 350
    for note in notes:
        draw.ellipse((145, y+8, 160, y+23), fill=BLUE)
        draw.text((185, y), note, font=small, fill=TEXT)
        y += 95
    image.save(ASSETS / "circuit.png")


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), ooxml_color(fill))


def set_cell_border(cell, color=GRID):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = qn(f"w:{edge}")
        element = borders.find(tag)
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:color"), ooxml_color(color))


def set_cell_margin(cell, top=100, start=130, bottom=100, end=130):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    element = OxmlElement("w:tblHeader")
    element.set(qn("w:val"), "true")
    tr_pr.append(element)


def set_cell_text(cell, text, bold=False, color=TEXT, size=9.5, alignment=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = alignment
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.name = "Arial"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Arial")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(ooxml_color(color))
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margin(cell)
    set_cell_border(cell)


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    header = table.rows[0]
    set_repeat_table_header(header)
    for index, heading in enumerate(headers):
        if widths:
            header.cells[index].width = widths[index]
        set_cell_shading(header.cells[index], BLUE)
        set_cell_text(header.cells[index], heading, True, "FFFFFF", 9.5, WD_ALIGN_PARAGRAPH.CENTER)
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for index, value in enumerate(row):
            if widths:
                cells[index].width = widths[index]
            if row_index % 2:
                set_cell_shading(cells[index], PALE_BLUE)
            set_cell_text(cells[index], value, size=9.3, alignment=WD_ALIGN_PARAGRAPH.LEFT)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.78)
    section.right_margin = Inches(0.78)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Arial")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(ooxml_color(TEXT))
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.14
    for name, size in (("Title", 24), ("Heading 1", 15), ("Heading 2", 12), ("Heading 3", 10.8)):
        style = doc.styles[name]
        style.font.name = "Arial"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Arial")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(13 if name != "Heading 3" else 8)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run("Laporan Teknis Sistem Laboratorium")
    run.font.name = "Arial"
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(0, 0, 0)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Sistem Peminjaman dan Inventaris Laboratorium | ")
    run.font.name = "Arial"
    run.font.size = Pt(8.5)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)


def add_para(doc, text, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        run = p.add_run(bold_lead)
        run.bold = True
        p.add_run(text[len(bold_lead):])
    else:
        p.add_run(text)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.add_run(item)


def add_code(doc, code):
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F2F5F7")
    set_cell_border(cell, "C8D0D6")
    set_cell_margin(cell, 120, 160, 120, 160)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(code)
    run.font.name = "Consolas"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Consolas")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Consolas")
    run.font.size = Pt(8.4)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(9)
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(70, 70, 70)
    return p


def add_figure(doc, image_path, width, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(image_path), width=width)
    add_caption(doc, caption)


def build_report():
    make_architecture()
    make_circuit()
    doc = Document()
    configure_document(doc)

    # Cover
    doc.add_paragraph().paragraph_format.space_after = Pt(50)
    p = doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Perancangan dan Implementasi Arsitektur Microservices pada Sistem Peminjaman serta Inventaris Peralatan Laboratorium Berbasis REST API")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    r = p.add_run("Dokumentasi Teknis Implementasi Service Inventaris Cloud, Service Peminjaman Lokal, dan Integrasi MQTT Wokwi")
    r.italic = True
    r.font.size = Pt(13)
    doc.add_paragraph().paragraph_format.space_after = Pt(130)
    for text in ("Disusun untuk Proyek Sistem Laboratorium", f"Tanggal dokumen: {date.today().strftime('%d %B %Y')}"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(text).font.size = Pt(11)
    doc.add_page_break()

    doc.add_heading("Ringkasan", level=1)
    add_para(doc, "Dokumen ini menjelaskan rancangan dan implementasi sistem peminjaman serta inventaris peralatan laboratorium dengan pola microservices. Sistem dibagi menjadi Service A sebagai layanan inventaris yang dapat ditempatkan di cloud dan Service B sebagai layanan peminjaman dan pengembalian yang dapat dijalankan di lingkungan lokal kampus. Kedua layanan berkomunikasi melalui REST API, sedangkan ESP32 pada Wokwi berkomunikasi melalui broker MQTT untuk mengirim event pemindaian dan menerima status alat.")
    add_para(doc, "Pemisahan ini menjaga data stok, kondisi, dan lokasi alat tetap menjadi tanggung jawab Service A. Data mahasiswa, jatuh tempo, riwayat peminjaman, pengembalian, dan denda menjadi tanggung jawab Service B. Saat alat dipinjam, Service B meminta Service A melakukan checkout. Jika stok kosong atau kondisi alat tidak baik, Service A menolak transaksi. Dengan demikian, stok tidak diubah langsung oleh Service B.")

    doc.add_heading("Struktur Laporan", level=2)
    add_numbered(doc, [
        "Desain arsitektur sistem dan rangkaian ESP32 Wokwi.",
        "Implementasi Service A, Service B, serta komunikasi REST dan MQTT.",
        "Rancangan deployment berbasis Docker dan pemisahan cloud-lokal.",
        "Dokumentasi endpoint REST API, payload, status respons, dan topik MQTT.",
        "Skenario pengujian, caption screenshot, keamanan, dan pengembangan lanjutan.",
    ])

    doc.add_heading("1 Pendahuluan", level=1)
    doc.add_heading("1.1 Latar Belakang", level=2)
    add_para(doc, "Pengelolaan alat laboratorium membutuhkan pencatatan stok yang akurat dan proses peminjaman yang dapat ditelusuri. Pada sistem monolitik, fungsi inventaris dan transaksi peminjaman mudah saling bergantung. Perubahan pada salah satu bagian dapat mengganggu bagian lain. Arsitektur microservices membagi tanggung jawab tersebut ke layanan kecil yang independen, sehingga masing-masing layanan dapat dikembangkan dan ditempatkan sesuai kebutuhannya.")
    doc.add_heading("1.2 Tujuan", level=2)
    add_bullets(doc, [
        "Menyediakan inventaris alat yang memuat stok, kondisi, dan lokasi.",
        "Mencatat peminjaman dan pengembalian oleh mahasiswa serta menghitung denda keterlambatan.",
        "Menjaga konsistensi stok ketika terjadi peminjaman dari Service B.",
        "Menyediakan demonstrasi Internet of Things menggunakan ESP32 di Wokwi dan MQTT.",
    ])
    doc.add_heading("1.3 Batasan Implementasi", level=2)
    add_bullets(doc, [
        "Implementasi demonstrasi menggunakan Flask, SQLite, Docker Compose, dan broker MQTT publik.",
        "Satu peminjaman merepresentasikan satu unit alat dan dibuat melalui endpoint Service B.",
        "Identitas mahasiswa pada demonstrasi dikirim sebagai student_id; integrasi SSO belum diterapkan.",
        "Broker publik digunakan hanya pada simulasi Wokwi dan harus diganti pada penerapan nyata.",
    ])

    doc.add_heading("2 Desain Arsitektur Sistem", level=1)
    doc.add_heading("2.1 Komponen dan Batas Tanggung Jawab", level=2)
    add_table(doc, ["Komponen", "Lokasi", "Tanggung Jawab", "Penyimpanan"], [
        ["Service A Inventaris", "Cloud atau VPS", "Menyimpan alat, stok, kondisi, lokasi; memproses checkout dan checkin.", "SQLite inventory.db"],
        ["Service B Peminjaman", "Lokal kampus", "Menyimpan transaksi, mahasiswa, jatuh tempo, pengembalian, dan denda.", "SQLite loans.db"],
        ["Broker MQTT", "Publik atau cloud kampus", "Meneruskan event ESP32, hasil pemindaian, dan status alat.", "Tidak menyimpan data bisnis"],
        ["ESP32 Wokwi", "Simulasi", "Mengirim event tombol pinjam atau kembali dan menampilkan status stok melalui LED.", "Memori sementara"],
    ], [Cm(3.2), Cm(3.0), Cm(7.5), Cm(3.2)])
    add_figure(doc, ASSETS / "architecture.png", Inches(6.9), "Gambar 1. Arsitektur komunikasi antara ESP32 Wokwi, broker MQTT, Service A inventaris, dan Service B peminjaman.")
    add_para(doc, "Alur REST hanya terjadi antara Service B dan Service A. Service B adalah pemilik proses bisnis peminjaman, tetapi Service A tetap menjadi otoritas ketersediaan alat. MQTT tidak digunakan sebagai pengganti transaksi inventaris; MQTT digunakan untuk integrasi perangkat, notifikasi, dan observasi status secara ringan.")

    doc.add_heading("2.2 Alur Peminjaman", level=2)
    add_numbered(doc, [
        "Mahasiswa atau ESP32 meminta peminjaman ke Service B.",
        "Service B memvalidasi student_id, item_id, dan due_at. Untuk pemindaian ESP32, due_at dibuat dari DEFAULT_LOAN_HOURS.",
        "Service B membuat loan_id lalu meminta POST checkout ke Service A.",
        "Service A mengecek keberadaan alat, kondisi baik, dan stok tersedia. Jika valid, stok berkurang satu secara atomik.",
        "Service A menerbitkan status alat pada topik MQTT. Setelah checkout berhasil, Service B menyimpan transaksi dan menerbitkan event peminjaman.",
        "Service B mengirim hasil transaksi ke topik MQTT khusus perangkat agar ESP32 dapat menyimpan loan_id terakhir.",
    ])
    doc.add_heading("2.3 Alur Pengembalian dan Denda", level=2)
    add_numbered(doc, [
        "Service B mencari transaksi aktif berdasarkan loan_id.",
        "Service B menghitung keterlambatan dari due_at hingga waktu pengembalian. Pecahan hari dibulatkan ke atas.",
        "Service B meminta Service A menjalankan checkin agar stok bertambah kembali dan kondisi alat dapat diperbarui.",
        "Service B mengubah status transaksi menjadi returned, menyimpan returned_at dan fine, lalu menerbitkan event loan_returned.",
    ])

    doc.add_heading("2.4 Desain Rangkaian ESP32 Wokwi", level=2)
    add_figure(doc, ASSETS / "circuit.png", Inches(6.9), "Gambar 2. Skema koneksi ESP32 dengan dua LED status dan dua tombol simulasi transaksi.")
    add_para(doc, "LED hijau pada GPIO 2 menyala ketika nilai available lebih dari nol. LED merah pada GPIO 15 menyala ketika stok habis. Tombol PINJAM pada GPIO 4 dan tombol KEMBALI pada GPIO 5 memakai INPUT_PULLUP, sehingga tombol dianggap ditekan ketika pembacaan pin bernilai LOW.")

    doc.add_heading("3 Implementasi Dua Service dan Komunikasi", level=1)
    doc.add_heading("3.1 Implementasi Service A Inventaris", level=2)
    add_para(doc, "Service A dibuat dengan Flask dan database SQLite inventory.db. Tabel items menyimpan id, name, total, available, condition, location, dan updated_at. Data awal yang tersedia antara lain ALAT-001 sebagai Osiloskop Digital, ALAT-002 sebagai Multimeter, dan ALAT-003 sebagai Sensor Suhu.")
    add_table(doc, ["Fungsi", "Implementasi", "Tujuan"], [
        ["Daftar dan detail alat", "GET /items dan GET /items/{id}", "Menyediakan data stok, kondisi, lokasi, dan status tersedia/habis."],
        ["Checkout", "UPDATE items SET available = available - 1 WHERE available > 0", "Mengurangi stok hanya bila tersedia dan menjaga nilai stok tidak negatif."],
        ["Checkin", "available = MIN(total, available + 1)", "Menambah stok tanpa melewati total stok yang terdaftar."],
        ["Notifikasi", "Publish QoS 1 retained ke topik status alat", "Menyampaikan perubahan stok kepada perangkat atau dashboard."],
    ], [Cm(3.3), Cm(6.0), Cm(7.6)])
    add_para(doc, "Checkout memeriksa kondisi alat. Hanya alat dengan condition bernilai baik yang dapat dipinjam. Kondisi rusak atau perbaikan mengembalikan respons 409. Predikat available > 0 berada pada perintah UPDATE sehingga dua permintaan bersamaan tidak dapat mengurangi unit terakhir menjadi nilai negatif.")

    doc.add_heading("3.2 Implementasi Service B Peminjaman", level=2)
    add_para(doc, "Service B dibuat dengan Flask, SQLite loans.db, dan requests untuk memanggil API inventaris. Tabel loans menyimpan id, student_id, item_id, due_at, borrowed_at, returned_at, status, dan fine. ID transaksi dibentuk dengan awalan LOAN diikuti nilai UUID singkat.")
    add_table(doc, ["Fungsi", "Implementasi", "Tujuan"], [
        ["Membuat pinjaman", "POST /loans", "Memanggil checkout Service A sebelum menyimpan transaksi aktif."],
        ["Kompensasi kegagalan", "Checkin ke A ketika penyimpanan B gagal", "Mencegah stok berkurang tanpa transaksi peminjaman yang tercatat."],
        ["Pengembalian", "POST /loans/{id}/return", "Menyimpan pengembalian setelah checkin Service A berhasil."],
        ["Denda", "ceil(selisih detik / 86400) x FINE_PER_DAY", "Menghitung denda keterlambatan per hari yang dibulatkan ke atas."],
    ], [Cm(3.3), Cm(6.0), Cm(7.6)])
    add_para(doc, "Nilai FINE_PER_DAY secara default adalah Rp5.000. Contoh: keterlambatan 1 menit bernilai satu hari denda. Nilai ini dapat diubah dengan environment variable tanpa mengubah kode aplikasi.")

    doc.add_heading("3.3 Komunikasi REST Antarservice", level=2)
    add_para(doc, "Service B tidak mengakses database Service A. Saat pinjam, B menjalankan permintaan POST ke /items/{item_id}/checkout dengan loan_id. Saat kembali, B menjalankan POST ke /items/{item_id}/checkin dengan loan_id dan kondisi alat opsional. Jika Service A tidak dapat dihubungi, Service B mengembalikan 503. Jika Service A menolak permintaan karena stok atau kondisi alat, status kesalahan diteruskan ke pemanggil.")
    add_code(doc, 'POST http://inventory-service:8001/items/ALAT-001/checkout\nContent-Type: application/json\n\n{ "loan_id": "LOAN-A1B2C3D4" }')

    doc.add_heading("3.4 Komunikasi MQTT dan Wokwi", level=2)
    add_table(doc, ["Topik", "Pengirim ke Penerima", "Isi Pesan"], [
        ["lab/iot/scans", "ESP32 ke Service B", "scan_id, device_id, action, item_id, student_id atau loan_id."],
        ["lab/iot/scans/result/{device_id}", "Service B ke ESP32", "ok, action, loan_id, error, dan scan_id."],
        ["lab/inventory/items/{item_id}/status", "Service A ke ESP32 atau dashboard", "stok, kondisi, lokasi, event, status, dan loan_id."],
        ["lab/loans/events", "Service B ke dashboard", "event loan_created atau loan_returned beserta data transaksi."],
    ], [Cm(5.2), Cm(4.5), Cm(7.2)])
    add_code(doc, '{\n  "scan_id": "ESP32-01-10234",\n  "device_id": "ESP32-01",\n  "action": "checkout",\n  "item_id": "ALAT-001",\n  "student_id": "MHS-001"\n}')
    add_para(doc, "Pada Wokwi, tombol PINJAM menerbitkan payload checkout. Service B memberi due_at berdasarkan DEFAULT_LOAN_HOURS lalu meneruskan proses ke Service A. Setelah hasil diterima, ESP32 menyimpan loan_id sementara agar tombol KEMBALI dapat mengirim permintaan return pada transaksi yang sama.")

    doc.add_heading("4 Deployment Cloud dan Docker", level=1)
    doc.add_heading("4.1 Peran Docker", level=2)
    add_para(doc, "Docker bukan penyedia cloud. Docker mengemas aplikasi dan dependensinya ke dalam container sehingga cara menjalankan aplikasi konsisten di komputer pengembang, server lokal, atau virtual private server. Docker Compose pada proyek ini digunakan untuk menjalankan kedua service secara bersamaan pada lingkungan demonstrasi.")
    add_table(doc, ["Service", "Image dan Port", "Konfigurasi Penting", "Volume"], [
        ["inventory-service", "Python 3.13 slim, port 8001", "MQTT_HOST, MQTT_PORT", "inventory-data ke /data"],
        ["loans-service", "Python 3.13 slim, port 8002", "INVENTORY_URL, MQTT_HOST, FINE_PER_DAY, DEFAULT_LOAN_HOURS", "loans-data ke /data"],
    ], [Cm(3.3), Cm(4.6), Cm(7.3), Cm(2.0)])
    doc.add_heading("4.2 Menjalankan Demonstrasi", level=2)
    add_code(doc, 'cd "lab-microservices"\ndocker compose up --build')
    add_para(doc, "Compose membuat jaringan internal sehingga loans-service dapat memanggil inventory-service menggunakan alamat http://inventory-service:8001. Port 8001 dan 8002 diteruskan ke komputer host agar dapat diuji melalui browser atau PowerShell.")
    doc.add_heading("4.3 Rancangan Deployment Produksi", level=2)
    add_numbered(doc, [
        "Deploy Service A ke VPS atau layanan cloud yang memiliki URL HTTPS, misalnya inventory.lab-kampus.ac.id.",
        "Jalankan Service B pada komputer atau server lokal kampus dan atur INVENTORY_URL ke URL HTTPS Service A.",
        "Gunakan broker MQTT yang dapat diakses ESP32 dan Service B. Broker dapat berada di cloud atau jaringan kampus yang memiliki akses aman.",
        "Ganti SQLite dengan PostgreSQL bila aplikasi dijalankan oleh lebih dari satu instance atau membutuhkan backup terpusat.",
        "Pasang reverse proxy HTTPS, autentikasi API, dan pembatasan akses broker sebelum menerima data operasional.",
    ])
    add_table(doc, ["Environment Variable", "Nilai Contoh", "Kegunaan"], [
        ["INVENTORY_URL", "https://inventory.lab-kampus.ac.id", "Alamat Service A yang dipanggil Service B."],
        ["MQTT_HOST", "mqtt.lab-kampus.ac.id", "Alamat broker MQTT."],
        ["MQTT_PORT", "1883 atau 8883", "Port broker; 8883 digunakan untuk TLS."],
        ["FINE_PER_DAY", "5000", "Denda per hari dalam rupiah."],
        ["DEFAULT_LOAN_HOURS", "24", "Durasi awal transaksi dari ESP32."],
    ], [Cm(4.2), Cm(5.0), Cm(8.0)])

    doc.add_heading("5 Dokumentasi API", level=1)
    doc.add_heading("5.1 Konvensi Umum", level=2)
    add_bullets(doc, [
        "Semua request dan response menggunakan JSON kecuali endpoint GET tanpa body.",
        "Service A lokal demonstrasi berada di http://localhost:8001; Service B berada di http://localhost:8002.",
        "Format waktu yang digunakan adalah ISO 8601, contohnya 2026-12-07T10:00:00+07:00.",
        "Status 200 menunjukkan berhasil, 201 menunjukkan transaksi berhasil dibuat, 400 menunjukkan input tidak valid, 404 menunjukkan data tidak ada, 409 menunjukkan konflik bisnis, dan 503 menunjukkan service inventaris tidak dapat dijangkau.",
    ])
    doc.add_heading("5.2 Endpoint Service A Inventaris", level=2)
    add_table(doc, ["Method", "Endpoint", "Request", "Response Berhasil", "Kemungkinan Error"], [
        ["GET", "/health", "-", "200 service dan status", "-"],
        ["GET", "/items", "-", "200 daftar items", "-"],
        ["GET", "/items/{item_id}", "-", "200 item", "404 alat tidak ditemukan"],
        ["POST", "/items/{item_id}/checkout", "loan_id", "200 item setelah stok berkurang", "400 loan_id kosong; 404; 409 stok habis atau kondisi tidak baik"],
        ["POST", "/items/{item_id}/checkin", "loan_id, condition opsional", "200 item setelah stok bertambah", "400 condition tidak valid; 404"],
    ], [Cm(1.4), Cm(4.4), Cm(3.5), Cm(4.9), Cm(4.2)])
    add_code(doc, 'POST /items/ALAT-001/checkin\n{ "loan_id": "LOAN-A1B2C3D4", "condition": "baik" }\n\n200 OK\n{ "id": "ALAT-001", "name": "Osiloskop Digital", "total": 2, "available": 2, "condition": "baik", "location": "Lab Elektronika", "status": "tersedia" }')
    doc.add_heading("5.3 Endpoint Service B Peminjaman", level=2)
    add_table(doc, ["Method", "Endpoint", "Request", "Response Berhasil", "Kemungkinan Error"], [
        ["GET", "/health", "-", "200 service dan status", "-"],
        ["POST", "/loans", "student_id, item_id, due_at", "201 transaksi aktif", "400 input; 409 stok atau kondisi; 503 inventaris tidak tersedia"],
        ["GET", "/loans/{loan_id}", "-", "200 detail serta denda berjalan", "404 transaksi tidak ditemukan"],
        ["POST", "/loans/{loan_id}/return", "condition opsional", "200 transaksi returned", "404; 409 sudah dikembalikan; 503"],
        ["POST", "/iot/scan", "scan_id, device_id, action, item_id, student_id atau loan_id", "200 hasil pemindaian", "400 action tidak valid; 409 proses ditolak"],
    ], [Cm(1.4), Cm(4.4), Cm(4.5), Cm(4.2), Cm(3.9)])
    add_code(doc, 'POST /loans\n{\n  "student_id": "MHS-001",\n  "item_id": "ALAT-001",\n  "due_at": "2026-12-07T10:00:00+07:00"\n}\n\n201 Created\n{ "id": "LOAN-A1B2C3D4", "student_id": "MHS-001", "item_id": "ALAT-001", "status": "active", "current_fine": 0 }')
    doc.add_heading("5.4 Aturan Validasi", level=2)
    add_table(doc, ["Data", "Aturan"], [
        ["item_id", "Harus terdaftar di Service A."],
        ["loan_id", "Wajib untuk checkout dan checkin; dibuat oleh Service B."],
        ["condition", "Nilai yang diterima: baik, rusak, atau perbaikan."],
        ["due_at", "Wajib pada POST /loans, ISO 8601, dan harus berada di masa depan."],
        ["action MQTT", "Hanya checkout atau return."],
    ], [Cm(4.2), Cm(14.2)])

    doc.add_heading("6 Pengujian dan Bukti Visual", level=1)
    doc.add_heading("6.1 Skenario Uji Fungsional", level=2)
    add_table(doc, ["No", "Skenario", "Langkah Singkat", "Hasil yang Diharapkan"], [
        ["1", "Daftar inventaris", "Buka GET /items.", "Daftar alat dan stok tersedia tampil."],
        ["2", "Peminjaman REST", "Kirim POST /loans untuk ALAT-001.", "Transaksi aktif dibuat dan available berkurang satu."],
        ["3", "Stok habis", "Kirim checkout lebih banyak dari stok.", "Service A mengembalikan 409 stok alat habis."],
        ["4", "Alat rusak", "Coba pinjam item dengan condition rusak.", "Service A mengembalikan 409 dan transaksi B tidak dibuat."],
        ["5", "Pengembalian", "Kirim POST /loans/{id}/return.", "Status returned, denda tersimpan, dan stok bertambah."],
        ["6", "Wokwi MQTT", "Tekan tombol PINJAM lalu KEMBALI.", "Serial Monitor menampilkan hasil; LED mengikuti status stok."],
    ], [Cm(1.1), Cm(3.3), Cm(5.5), Cm(8.5)])
    doc.add_heading("6.2 Caption untuk Screenshot yang Dapat Ditambahkan", level=2)
    add_para(doc, "Bagian ini sengaja hanya menyediakan caption karena foto atau screenshot pengujian belum disediakan. Tempatkan gambar pada laporan akhir tepat sebelum caption yang sesuai.")
    add_table(doc, ["Nomor", "Caption Siap Pakai"], [
        ["Gambar 3", "Tampilan respons endpoint GET /items yang menunjukkan stok, kondisi, dan lokasi peralatan laboratorium."],
        ["Gambar 4", "Tampilan respons peminjaman berhasil dari endpoint POST /loans beserta ID transaksi yang dibuat."],
        ["Gambar 5", "Tampilan Serial Monitor Wokwi saat ESP32 mengirim event checkout melalui MQTT dan menerima hasil peminjaman."],
        ["Gambar 6", "Tampilan rangkaian ESP32 Wokwi setelah tombol PINJAM ditekan dan LED status stok diperbarui."],
        ["Gambar 7", "Tampilan respons pengembalian alat dan nilai denda keterlambatan dari endpoint POST /loans/{loan_id}/return."],
        ["Gambar 8", "Tampilan log Docker Compose yang menunjukkan inventory-service dan loans-service berjalan pada port 8001 dan 8002."],
    ], [Cm(3.0), Cm(15.4)])

    doc.add_heading("7 Keamanan dan Pengembangan Lanjutan", level=1)
    doc.add_heading("7.1 Rekomendasi Keamanan", level=2)
    add_bullets(doc, [
        "Gunakan HTTPS antara klien, Service B, dan Service A pada lingkungan produksi.",
        "Tambahkan API key atau JWT untuk komunikasi antarservice dan akses operator.",
        "Gunakan broker MQTT dengan username, password, TLS, serta access control list per topik dan perangkat.",
        "Jangan menempatkan data mahasiswa asli pada broker publik test.mosquitto.org.",
        "Lakukan backup database dan audit log untuk setiap perubahan kondisi alat.",
    ])
    doc.add_heading("7.2 Pengembangan Berikutnya", level=2)
    add_bullets(doc, [
        "Mengganti SQLite dengan PostgreSQL dan menjalankan migrasi database.",
        "Menambah autentikasi mahasiswa melalui SSO atau data akademik kampus.",
        "Menambahkan QR code atau RFID agar item_id dan student_id berasal dari hasil pemindaian nyata.",
        "Menyediakan dashboard web untuk inventaris, riwayat peminjaman, dan notifikasi denda.",
        "Menambah observabilitas seperti health check terpusat, log terstruktur, metrik, dan alert stok rendah.",
    ])

    doc.add_heading("8 Kesimpulan", level=1)
    add_para(doc, "Arsitektur microservices memisahkan inventaris dan proses peminjaman secara jelas. Service A menjaga konsistensi stok dan kondisi alat, sedangkan Service B menangani data transaksi mahasiswa, pengembalian, dan denda. REST API digunakan untuk proses bisnis yang memerlukan respons langsung dan MQTT digunakan untuk integrasi perangkat Wokwi serta publikasi status alat. Docker Compose memudahkan demonstrasi dua service, sementara deployment produksi dapat memindahkan Service A dan broker MQTT ke cloud tanpa mengubah batas tanggung jawab layanan.")

    doc.core_properties.title = "Laporan Arsitektur Microservices Laboratorium"
    doc.core_properties.subject = "Dokumentasi teknis Service Inventaris, Service Peminjaman, REST API, MQTT, Wokwi, dan Docker"
    doc.core_properties.author = "Proyek Sistem Laboratorium"
    doc.save(OUTPUT)


if __name__ == "__main__":
    build_report()
    print(OUTPUT)
