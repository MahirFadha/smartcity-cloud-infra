#!/usr/bin/env python3
"""Generator Laporan Akhir Tugas Besar Cloud Computing (Pertemuan 9-16).

Mengikuti struktur dan format Dokumen Proyek Pertemuan 1 Kelompok 6:
  - Kertas A4 (21.0 x 29.7 cm), Margin Atas/Bawah/Kanan 3,0 cm, Kiri 4,0 cm
  - Font Times New Roman 12 pt (isi), 14 pt (Heading 1), Consolas 8,5 pt (kode)
  - Menyatukan seluruh soal/persoalan dan luaran Pertemuan 9-16 (SOAL 1 s/d SOAL 13)
  - Menggunakan foto diagram arsitektur aktual: Dokumentasi/Diagram Arsitektur.png
  - Menghasilkan diagram topologi 5 subnet: docs_assets/diagram_topologi_jaringan.png
  - Output: Laporan_Akhir_SmartCity_Kelompok6.docx
"""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from PIL import Image as PILImage

PILImage.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "docs_assets"
DOK_DIR = ROOT / "Dokumentasi"
OUT_DOCX = ROOT / "Laporan_Akhir_SmartCity_Kelompok6.docx"

NAVY_HEX = "1B365D"
ACCENT_HEX = "2B6CB0"
SLATE_HEX = "F1F5F9"
CODE_BG_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
ACCENT = RGBColor(0x2B, 0x6C, 0xB0)
DARK_TEXT = RGBColor(0x00, 0x00, 0x00)
MUTED_TEXT = RGBColor(0x47, 0x55, 0x69)

CONTENT_WIDTH_CM = 14.0  # 21.0 cm - 4.0 cm (kiri) - 3.0 cm (kanan)


# ==============================================================================
# 1. DIAGRAM TOPOLOGI JARINGAN (300 DPI)
# ==============================================================================
def _box(ax, x, y, w, h, title, subtitle="", fc="#FFFFFF", ec="#1B365D",
         lw=1.4, title_color="#0F172A", sub_color="#334155",
         title_size=8.2, sub_size=6.8, radius=0.18, zorder=3):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.04,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder
    )
    ax.add_patch(patch)
    cx = x + w / 2.0
    if subtitle:
        ax.text(cx, y + h * 0.65, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color,
                family="DejaVu Sans", zorder=zorder + 1)
        ax.text(cx, y + h * 0.30, subtitle, ha="center", va="center",
                fontsize=sub_size, color=sub_color,
                family="DejaVu Sans", zorder=zorder + 1)
    else:
        ax.text(cx, y + h * 0.50, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color,
                family="DejaVu Sans", zorder=zorder + 1)
    return patch


def _zone(ax, x, y, w, h, label, fc="#F8FAFC", ec="#94A3B8", label_color="#1B365D", ls="--"):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.04,rounding_size=0.22",
        facecolor=fc, edgecolor=ec, linewidth=1.2, linestyle=ls, zorder=1
    )
    ax.add_patch(patch)
    ax.text(x + 0.18, y + h - 0.16, label, ha="left", va="top",
            fontsize=8.2, fontweight="bold", color=label_color,
            family="DejaVu Sans", zorder=2)


def _arrow(ax, x1, y1, x2, y2, color="#2B6CB0", lw=1.4, style="-|>", ls="-", rad=0.0, label=None, lx=None, ly=None):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style, mutation_scale=11,
        color=color, linewidth=lw, linestyle=ls,
        connectionstyle=f"arc3,rad={rad}", zorder=4
    )
    ax.add_patch(arr)
    if label:
        tx = (x1 + x2) / 2.0 if lx is None else lx
        ty = (y1 + y2) / 2.0 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=6.5,
                fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.90),
                zorder=5)


def generate_network_topology_diagram(out_path: Path):
    fig, ax = plt.subplots(figsize=(15.5, 9.8), dpi=300)
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 9.8)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(7.75, 9.48, "TOPOLOGI SEGMENTASI 5 JARINGAN DOCKER TERISOLASI",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color="#1B365D", family="DejaVu Sans")
    ax.text(7.75, 9.16, "Prinsip Minimal Exposure: Hanya WAF (:80/:443) terbuka publik; Backend & Database bersifat internal: true (Zero External Route)",
            ha="center", va="center", fontsize=8.8, color="#475569", family="DejaVu Sans")

    _zone(ax, 0.30, 7.65, 14.90, 1.25, "HOST / WORKSTATION BOUNDARY (WINDOWS 11 + WSL2 UBUNTU)", fc="#FFFBEB", ec="#D97706", label_color="#92400E")
    _box(ax, 0.65, 7.85, 4.40, 0.72, "Akses Publik Eksternal (WAF Only)", "0.0.0.0:80 (HTTP) & 0.0.0.0:443 (HTTPS)", fc="#DBEAFE", ec="#1D4ED8")
    _box(ax, 5.55, 7.85, 4.40, 0.72, "Akses Observability Lokal (Loopback)", "127.0.0.1:3000 (Grafana) | 127.0.0.1:9090 (Prometheus)", fc="#DCFCE7", ec="#16A34A")
    _box(ax, 10.45, 7.85, 4.40, 0.72, "Port DB / Cache / Queue / Storage", "TERTUTUP TOTAL ke Host (0 Port Exposed)", fc="#FEE2E2", ec="#DC2626", title_color="#991B1B")

    _zone(ax, 0.30, 5.05, 4.50, 2.25, "1. smartcity_honeypot_net (172.20.10.0/24)", fc="#FEF2F2", ec="#DC2626", label_color="#991B1B")
    _box(ax, 0.55, 6.00, 1.85, 0.65, "waf", "172.20.10.2", fc="#FFFFFF", ec="#DC2626")
    _box(ax, 2.65, 6.00, 1.90, 0.65, "honeypot", "172.20.10.10\n:8080 & SSH :2222", fc="#FEE2E2", ec="#DC2626")
    _box(ax, 0.55, 5.20, 4.00, 0.58, "prometheus (scrape metrics)", "172.20.10.20 -> :8080/metrics", fc="#DCFCE7", ec="#16A34A")

    _zone(ax, 5.10, 5.05, 10.10, 2.25, "2. smartcity_frontend_net | CIDR: 172.20.20.0/24 (Public-Facing Bridge)", fc="#EFF6FF", ec="#2B6CB0", label_color="#1B365D")
    _box(ax, 5.35, 6.05, 2.10, 0.65, "waf", "172.20.20.10\nPorts: 80, 443", fc="#DBEAFE", ec="#1D4ED8")
    _box(ax, 7.70, 6.05, 2.20, 0.65, "keepalived-vip", "172.20.20.20\nVIP .20.25", fc="#FFFFFF", ec="#2B6CB0")
    _box(ax, 10.15, 6.05, 2.35, 0.65, "haproxy-1 / haproxy-2", "172.20.20.21 / .22\n:8080 & :8404", fc="#FFFFFF", ec="#2B6CB0")
    _box(ax, 12.75, 6.05, 2.20, 0.65, "kong-1 / kong-2", "172.20.20.31 / .32\n:8000 & :8100", fc="#E0E7FF", ec="#4338CA")
    _box(ax, 5.35, 5.20, 3.05, 0.62, "cdn-edge", "172.20.20.40:80", fc="#ECFEFF", ec="#0891B2")
    _box(ax, 8.65, 5.20, 3.05, 0.62, "cdn-origin", "172.20.20.41:80", fc="#ECFEFF", ec="#0891B2")
    _box(ax, 11.95, 5.20, 3.00, 0.62, "prometheus (scrape)", "172.20.20.50", fc="#DCFCE7", ec="#16A34A")

    _zone(ax, 0.30, 2.65, 7.30, 2.15, "3. smartcity_backend_net | CIDR: 172.20.30.0/24 (internal: true)", fc="#F8FAFC", ec="#334155", label_color="#0F172A")
    _box(ax, 0.50, 3.65, 2.15, 0.62, "Redis HA + Sentinel", ".30.11 / .12 / .13", fc="#FEE2E2", ec="#DC2626", title_size=7.4)
    _box(ax, 2.85, 3.65, 2.15, 0.62, "RabbitMQ 3.13", "172.20.30.20:5672", fc="#FFEDD5", ec="#EA580C", title_size=7.4)
    _box(ax, 5.20, 3.65, 2.20, 0.62, "MinIO 4-Node + LB", ".30.30 & .30.31-.34", fc="#FEF3C7", ec="#D97706", title_size=7.4)
    _box(ax, 0.50, 2.82, 2.65, 0.62, "auth / kep / pajak-svc", "Dynamic IP (2-4 pods/svc)", fc="#FFFFFF", ec="#0284C7", title_size=7.4)
    _box(ax, 3.35, 2.82, 2.00, 0.62, "kong-1/2 & cdn-origin", ".30.51-.52 | .30.41", fc="#E0E7FF", ec="#4338CA", title_size=7.4)
    _box(ax, 5.55, 2.82, 1.85, 0.62, "prometheus", "172.20.30.60", fc="#DCFCE7", ec="#16A34A", title_size=7.4)

    _zone(ax, 7.90, 2.65, 7.30, 2.15, "4. smartcity_db_net | CIDR: 172.20.40.0/24 (internal: true)", fc="#F1F5F9", ec="#1B365D", label_color="#1B365D")
    _box(ax, 8.10, 3.65, 2.10, 0.62, "etcd (+ etcd-init)", "172.20.40.10:2379", fc="#EDE9FE", ec="#6D28D9", title_size=7.4)
    _box(ax, 10.40, 3.65, 2.25, 0.62, "pgbouncer-s1..s3", ".40.21 / .22 / .23:6432", fc="#E0F2FE", ec="#0284C7", title_size=7.4)
    _box(ax, 12.85, 3.65, 2.15, 0.62, "pgpool-s1..s3", ".40.31 / .32 / .33:5432", fc="#E0F2FE", ec="#0284C7", title_size=7.4)
    _box(ax, 8.10, 2.82, 3.45, 0.62, "Patroni Shard 1, 2, 3 (Primary & Standby)", "172.20.40.41 .. 172.20.40.46 :5432/:8008", fc="#DBEAFE", ec="#1D4ED8", title_size=7.3)
    _box(ax, 11.75, 2.82, 3.25, 0.62, "auth / kep / pajak-svc (DB Interface)", "Least Privilege -> PgBouncer", fc="#FFFFFF", ec="#0284C7", title_size=7.3)

    _zone(ax, 0.30, 0.40, 14.90, 1.95, "5. smartcity_monitoring_net | CIDR: 172.20.50.0/24 (Observability Plane)", fc="#F0FDF4", ec="#15803D", label_color="#166534")
    _box(ax, 0.65, 0.65, 4.30, 1.05, "Prometheus Server", "172.20.50.10:9090 (Host 127.0.0.1:9090)\nMulti-homed ke honeypot, frontend, backend, monitoring", fc="#FFFFFF", ec="#16A34A")
    _box(ax, 5.60, 0.65, 4.30, 1.05, "Grafana Dashboard", "172.20.50.20:3000 (Host 127.0.0.1:3000)\nAuto-provisioned Live Overview (6 Panels)", fc="#FFFFFF", ec="#16A34A")
    _box(ax, 10.55, 0.65, 4.30, 1.05, "cAdvisor Container Metrics", "172.20.50.30:8080 (Internal Only)\nDocker CPU / Memory / Network I/O Metrics", fc="#FFFFFF", ec="#16A34A")

    _arrow(ax, 2.85, 7.85, 6.40, 6.70, color="#1D4ED8", lw=1.6, label="Public :80 / :443")
    ax.plot([7.75, 7.75, 15.32, 15.32, 7.75, 7.75], [7.85, 7.45, 7.45, 2.48, 2.48, 1.70],
            color="#16A34A", lw=1.2, ls=":", zorder=4)
    _arrow(ax, 7.75, 2.48, 7.75, 1.70, color="#16A34A", lw=1.2, ls=":", label="Loopback 127.0.0.1:3000 & :9090", lx=10.50, ly=2.48)
    _arrow(ax, 7.60, 3.13, 8.10, 3.13, color="#1B365D", lw=1.4, style="<->", label="Dual-Homed Services", lx=7.75, ly=4.90)

    plt.tight_layout(pad=0.35)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


# ==============================================================================
# 2. DOCX STYLING HELPERS (Selaras Dokumen Proyek Pertemuan 1)
# ==============================================================================
def set_cell_shading(cell, fill_hex):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=75, bottom=75, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color=BORDER_HEX):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_field(run, field_name):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_name))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_bagian_heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{NAVY_HEX}"/></w:pBdr>'))
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = NAVY
    return p


def add_soal_heading(doc, soal_title, instruksi_text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(soal_title)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12.5)
    r.font.bold = True
    r.font.color.rgb = ACCENT

    pi = doc.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pi.paragraph_format.line_spacing = 1.15
    pi.paragraph_format.space_before = Pt(0)
    pi.paragraph_format.space_after = Pt(4)
    ri1 = pi.add_run("Instruksi Soal: ")
    ri1.font.name = "Times New Roman"
    ri1.font.size = Pt(11.5)
    ri1.font.bold = True
    ri1.font.color.rgb = DARK_TEXT
    ri2 = pi.add_run(instruksi_text)
    ri2.font.name = "Times New Roman"
    ri2.font.size = Pt(11.5)
    ri2.font.italic = True
    ri2.font.color.rgb = DARK_TEXT

    pj = doc.add_paragraph()
    pj.paragraph_format.space_before = Pt(2)
    pj.paragraph_format.space_after = Pt(4)
    pj.paragraph_format.keep_with_next = True
    rj = pj.add_run("Jawaban & Luaran:")
    rj.font.name = "Times New Roman"
    rj.font.size = Pt(12)
    rj.font.bold = True
    rj.font.color.rgb = NAVY


def add_p(doc, text, bold_prefix=None, space_after=5, justify=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(12)
        rb.font.bold = True
        rb.font.color.rgb = DARK_TEXT
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.color.rgb = DARK_TEXT
    return p


def add_bullet(doc, bold_prefix, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(12)
        rb.font.bold = True
        rb.font.color.rgb = DARK_TEXT
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.color.rgb = DARK_TEXT
    return p


def add_code_block(doc, title, code_text):
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(title)
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(10.5)
    rc.font.bold = True
    rc.font.color.rgb = ACCENT

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Cm(CONTENT_WIDTH_CM)
    cell = tbl.cell(0, 0)
    cell.width = Cm(CONTENT_WIDTH_CM)
    set_cell_shading(cell, CODE_BG_HEX)
    set_cell_margins(cell, top=90, bottom=90, left=120, right=120)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'</w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(code_text.strip())
    r.font.name = "Consolas"
    r.font.size = Pt(8.5)
    r.font.color.rgb = DARK_TEXT

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(doc, headers, rows, col_widths_cm, font_size=9.5):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    hdr_trPr = hdr_row._tr.get_or_add_trPr()
    hdr_trPr.append(OxmlElement("w:tblHeader"))
    hdr_trPr.append(OxmlElement("w:cantSplit"))

    for j, h in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, top=75, bottom=75, left=85, right=85)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for i, row_data in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        bg = SLATE_HEX if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=60, bottom=60, left=85, right=85)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK_TEXT
            if j == 0 and str(val).startswith("TOTAL"):
                r.font.bold = True

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def add_figure(doc, img_path: Path, caption_text: str, max_width_cm=14.0, max_height_cm=11.0):
    if not img_path.exists():
        raise FileNotFoundError(f"Gambar tidak ditemukan: {img_path}")
    with PILImage.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / float(w_px)
    width_cm = max_width_cm
    height_cm = width_cm * aspect
    if height_cm > max_height_cm:
        height_cm = max_height_cm
        width_cm = height_cm / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption_text)
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(10)
    rc.font.italic = True
    rc.font.color.rgb = MUTED_TEXT


# ==============================================================================
# 3. BUILD WORD DOCUMENT (MENYATUKAN PERTEMUAN 9-16 DALAM FORMAT PERTEMUAN 1)
# ==============================================================================
def build_document(diag_arch: Path, diag_net: Path):
    doc = Document()

    # A4, Margin mengikuti Dokumen Proyek Pertemuan 1: Atas 3 cm, Bawah 3 cm, Kiri 4 cm, Kanan 3 cm
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(3.0)
    sec.bottom_margin = Cm(3.0)
    sec.left_margin = Cm(4.0)
    sec.right_margin = Cm(3.0)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = DARK_TEXT

    # Header & Footer Halaman 2+
    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rh = hdr.add_run("Laporan Akhir Tugas Besar Cloud Computing — Kelompok 6 (Smart City Infrastructure)")
    rh.font.name = "Times New Roman"
    rh.font.size = Pt(9)
    rh.font.italic = True
    rh.font.color.rgb = MUTED_TEXT

    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for txt, fld in [("Halaman ", None), (None, "PAGE"), (" dari ", None), (None, "NUMPAGES")]:
        r = ftr.add_run(txt or "")
        r.font.name = "Times New Roman"
        r.font.size = Pt(9)
        r.font.color.rgb = MUTED_TEXT
        if fld:
            add_field(r, fld)

    # --------------------------------------------------------------------------
    # COVER / HALAMAN JUDUL (Mengikuti Identitas Dokumen Proyek Pertemuan 1)
    # --------------------------------------------------------------------------
    def cover_center(text, size=12, bold=False, color=DARK_TEXT, sb=0, sa=4):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(sb)
        p.paragraph_format.space_after = Pt(sa)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        return p

    cover_center("TUGAS BESAR SIMULASI CLOUD COMPUTING BERBASIS DOCKER (3 SKS)", size=14, bold=True, color=NAVY, sb=6, sa=4)
    cover_center("DOKUMEN LUARAN TERPADU PERTEMUAN 9–16 (LAPORAN AKHIR)", size=13, bold=True, color=ACCENT, sb=0, sa=18)

    cover_center("Mata Kuliah:", size=12, bold=True, sa=2)
    cover_center("Cloud Computing (Kelas Kamis Pagi)", size=12, sa=8)

    cover_center("Dosen Pengampu:", size=12, bold=True, sa=2)
    cover_center("Dr. Moch Yasin, S.Kom., M.Kom., M.B.A., CDCP", size=12, sa=8)

    cover_center("Program Studi:", size=12, bold=True, sa=2)
    cover_center("Sistem Informasi, Fakultas Sains dan Teknologi, UIN Sunan Ampel Surabaya", size=12, sa=8)

    cover_center("Studi Kasus:", size=12, bold=True, sa=2)
    cover_center("API Gateway Portal Layanan Publik Smart City", size=12, sa=8)

    cover_center("Judul Proyek:", size=12, bold=True, sa=2)
    cover_center(
        "Portal Satu Pintu Smart City — Elastic API Gateway dengan Traffic Rate Limiting,\n"
        "Circuit Breaker, Multi-Shard High Availability, dan Edge Security",
        size=12, bold=True, color=NAVY, sa=14
    )

    cover_center("Disusun Oleh KELOMPOK 6:", size=12, bold=True, color=NAVY, sb=4, sa=4)
    cover_center("1. M. Sulthan Mahir Fadha — 09020623035", size=12, sa=2)
    cover_center("2. Irfan Daffayudha — 09010623006", size=12, sa=2)
    cover_center("3. Ahmad Ghozi Darmawan — 09020623017", size=12, sa=2)
    cover_center("4. Ade Erhans Nasution — 09040623052", size=12, sa=14)

    cover_center("Tautan Repositori GitHub Resmi:", size=12, bold=True, sa=2)
    cover_center("https://github.com/MahirFadha/smartcity-cloud-infra", size=11.5, bold=True, color=ACCENT, sa=2)
    cover_center("(Branch main: Implementasi Final 40/46 Container | Branch arsip-pertemuan-1: Desain Awal 16 Container)", size=10, color=MUTED_TEXT, sa=18)

    cover_center("SURABAYA\n2026", size=12, bold=True, color=NAVY, sb=8, sa=0)
    doc.add_page_break()

    # --------------------------------------------------------------------------
    # RINGKASAN PENCAPAIAN PERTEMUAN 9-16
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "RINGKASAN EKSEKUTIF: MATRIKS PENCAPAIAN PERTEMUAN 9–16")
    add_p(
        doc,
        "Dokumen ini menyatukan seluruh persoalan, instruksi tugas, serta jawaban luaran dari Pertemuan 9 hingga Pertemuan 16 ke dalam satu berkas terpadu. Proyek Portal Satu Pintu Smart City berkembang dari desain awal 16 container pada Pertemuan 1 menjadi klaster enterprise modular 40 container aktif pada kondisi baseline (34 container infrastruktur tetap + 6 pod microservices) hingga 46 container pada beban puncak (12 pod microservices), ditambah 2 container inisialisasi one-shot (etcd-init dan minio-init)."
    )

    add_styled_table(
        doc,
        ["Pertemuan", "Persoalan / Target Utama", "Hasil Aktual Terverifikasi", "Status"],
        [
            ["Pertemuan 9\n(Soal 1–4)", "Diagram arsitektur, skema jaringan terisolasi, spesifikasi Docker Compose + resource limits, & repo Git", "5 isolated networks, 6 zona pertahanan (40/46 container), 5 modul Compose, repo GitHub main & arsip-pertemuan-1", "Tercapai 100%"],
            ["Pertemuan 10\n(Soal 5–6)", "Deploy container inti, batas 0,25 CPU / 256M, & verifikasi database HA", "40 container baseline healthy; 3 shard Patroni Leader running & Standby streaming Lag = 0", "Tercapai 100%"],
            ["Pertemuan 11\n(Soal 7–8)", "Load test bertahap 1–1.000 VU (P95 < 200 ms, error < 1%) & Rate Limiting HTTP 429", "k6 3 menit (10->1000 VU, 12 pod): 21.201 req, P95 = 130,83 ms, error = 0,00%; burst 80 req: 56 HTTP 200 & 24 HTTP 429", "Lulus SLA 100%"],
            ["Pertemuan 12\n(Soal 9–10)", "Circuit Breaker, mitigasi cascading failure, simulasi outage, & ukur RTO", "Kill pajak-svc -> HTTP 503 fail-fast (4,1–5,3 ms), kep-svc tetap 200 OK (71–79 ms); RTO = 5,68 detik", "Tercapai 100%"],
            ["Pertemuan 13\n(Soal 11–12)", "Monitoring Prometheus, Grafana, cAdvisor, & analisis docker stats", "7/7 target Prometheus UP; Grafana 6 panel live; evaluasi RAM/CPU baseline & peak", "Tercapai 100%"],
            ["Pertemuan 14–16\n(Soal 13)", "Project Extension fitur enterprise & antarmuka aplikasi", "Auth + Redis Sentinel, WAF + Honeypot, Etcd 12-Logical Shards, RabbitMQ 202 + MinIO EC:2 + Dual-Edge CDN + Dual-UI", "Tercapai 100%"],
        ],
        col_widths_cm=[2.6, 3.8, 5.6, 2.0],
        font_size=8.8,
    )

    # --------------------------------------------------------------------------
    # BAGIAN I — PERTEMUAN 9: PLANNING & ARCHITECTURE DESIGN (SOAL 1-4)
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN I — PERTEMUAN 9: PLANNING & ARCHITECTURE DESIGN")

    # SOAL 1
    add_soal_heading(
        doc,
        "SOAL 1: DIAGRAM ARSITEKTUR SISTEM",
        "Rancang diagram arsitektur sistem berbasis Docker yang menggambarkan integrasi API Gateway, State Storage (Redis), WAF, CDN/Object Storage, Message Buffer, dan backend microservices serta klaster database HA, beserta alur penanganan trafik dan mekanisme mitigasi kegagalan (fault tolerance)."
    )
    add_p(
        doc,
        "Dari desain awal 16 container pada branch arsip-pertemuan-1, sistem dikembangkan pada branch main menjadi arsitektur enterprise berdaya tahan tinggi yang terdiri atas 40 container aktif pada kondisi baseline (dapat diskalakan menjadi 46 container pada beban puncak 1.000 VU) ditambah 2 container one-shot (etcd-init dan minio-init), yang tetap beroperasi aman di dalam batas memori WSL2 sebesar 12 GB (~9,59 GiB puncak)."
    )
    add_figure(
        doc,
        diag_arch,
        "Gambar 1.1 Diagram Arsitektur High Availability Portal Satu Pintu Smart City (Dokumentasi/Diagram Arsitektur.png).",
        max_width_cm=14.0,
        max_height_cm=21.0,
    )
    add_p(doc, "Penjelasan Enam Zona Pertahanan dan Komponen Arsitektur:")
    add_bullet(doc, "1. Perimeter Security Layer (WAF Nginx + Isolated Honeypot): ", "Container waf menjadi satu-satunya gerbang publik pada port 80/443 (TLS 1.2/1.3). Payload serangan OWASP (SQL Injection, XSS, LFI/.env probe, dan scanner) langsung dialihkan satu arah ke container honeypot pada subnet terisolasi (172.20.10.10:8080 dan SSH decoy :2222) dengan respons decoy HTTP 403.")
    add_bullet(doc, "2. Dual-Edge CDN & MinIO 4-Node EC:2: ", "Konten statis (/ dan /demo.html) serta bukti pembayaran (/bukti/*) diarahkan WAF ke cdn-edge (cache 5 menit) -> cdn-origin (cache 10–15 menit) -> minio-lb -> klaster 4-node MinIO Erasure Coding (EC:2) pada minio-1 s/d minio-4.")
    add_bullet(doc, "3. Ingress L4 High Availability (Keepalived VIP + HAProxy 1/2): ", "Permintaan /api/* diteruskan WAF ke keepalived-vip (172.20.20.20, VRRP VIP 172.20.20.25) yang mendistribusikan trafik secara Active-Backup ke haproxy-1 dan haproxy-2.")
    add_bullet(doc, "4. API Gateway Cluster (Kong Active-Active DB-less): ", "kong-1 dan kong-2 menegakkan Rate Limiting (25 req/detik & 300 req/menit per IP dengan kebijakan Fail-Open), Active & Passive Circuit Breaker, round-robin load balancing, dan eksposur metrik Prometheus.")
    add_bullet(doc, "5. Microservices, Cache HA, & Async Buffer: ", "Layanan auth-svc, kep-svc, dan pajak-svc (masing-masing 2–4 pod) berintegrasi dengan Redis Sentinel HA (master + replica + sentinel), RabbitMQ 3.13 (antrean asinkron pajak_payment_queue untuk peak shaving), serta etcd untuk peta shard dinamis.")
    add_bullet(doc, "6. 3-Shard PostgreSQL HA & Observability: ", "Basis data db_smartcity dibagi rata menjadi 12 logical shards (BigInt(NIK) % 12) pada 3 Uniform Physical Shards (masing-masing terdiri atas PgBouncer -> Pgpool-II -> Patroni Primary + Streaming Standby). Seluruh metrik dipantau oleh cAdvisor, Prometheus, dan Grafana.")

    # SOAL 2
    add_soal_heading(
        doc,
        "SOAL 2: SKEMA JARINGAN DOCKER & ISOLASI KEAMANAN",
        "Rancang topologi jaringan internal Docker yang menjamin isolasi keamanan (least privilege) dan jelaskan pemetaan akses port antara publik dan internal."
    )
    add_p(
        doc,
        "Untuk menegakkan isolasi keamanan Zero Trust dan Minimal Host Exposure, docker-compose.yml memisahkan kontainer ke dalam 5 jaringan Docker terisolasi. Jaringan backend_net dan db_net bersifat internal: true sehingga tidak memiliki rute keluar maupun akses langsung dari host. Hanya container waf yang mengekspos port publik (80 dan 443)."
    )
    add_figure(
        doc,
        diag_net,
        "Gambar 1.2 Topologi Segmentasi 5 Jaringan Docker Terisolasi pada docker-compose.yml.",
        max_width_cm=14.0,
        max_height_cm=9.5,
    )

    add_styled_table(
        doc,
        ["Nama Network", "CIDR Subnet", "Sifat Isolasi", "Container Terhubung", "Port Host"],
        [
            ["smartcity_honeypot_net", "172.20.10.0/24", "Bridge Terisolasi", "waf (.10.2), honeypot (.10.10), prometheus (.10.20)", "Tidak ada"],
            ["smartcity_frontend_net", "172.20.20.0/24", "Public-Facing Bridge", "waf (.20.10), keepalived-vip (.20.20), haproxy-1/2 (.20.21-.22), kong-1/2 (.20.31-.32), cdn-edge (.20.40), cdn-origin (.20.41), prometheus (.20.50)", "Hanya WAF:\n80:80 & 443:443"],
            ["smartcity_backend_net", "172.20.30.0/24", "Internal Only (internal: true)", "redis-master/replica/sentinel (.30.11-.13), rabbitmq (.30.20), minio-lb (.30.30), minio-1..4 (.30.31-.34), cdn-origin (.30.41), kong-1/2 (.30.51-.52), prometheus (.30.60), auth/kep/pajak-svc, minio-init", "0 Port\n(Tertutup)"],
            ["smartcity_db_net", "172.20.40.0/24", "Internal Only (internal: true)", "etcd (.40.10), etcd-init, pgbouncer-s1..s3 (.40.21-.23), pgpool-s1..s3 (.40.31-.33), pg-s1..s3 primary/standby (.40.41-.46), auth/kep/pajak-svc", "0 Port\n(Tertutup)"],
            ["smartcity_monitoring_net", "172.20.50.0/24", "Observability Plane", "prometheus (.50.10), grafana (.50.20), cadvisor (.50.30)", "Loopback Only:\n127.0.0.1:9090\n127.0.0.1:3000"],
        ],
        col_widths_cm=[2.6, 2.2, 2.2, 4.8, 2.2],
        font_size=8.3,
    )

    add_p(
        doc,
        "Prinsip Least Privilege juga diterapkan pada tingkat hak akses pengguna PostgreSQL di config/postgres/init-shard.sql: svc_auth_ro hanya diberi hak SELECT pada tabel users; svc_kep_rw hanya diberi SELECT, INSERT, UPDATE pada tabel penduduk dan users; svc_pajak_rw hanya diberi SELECT, INSERT, UPDATE pada tagihan_pajak dan pembayaran_pajak (tanpa hak DROP/DELETE); serta pgpool_check hanya memiliki peran pg_monitor."
    )

    # SOAL 3
    add_soal_heading(
        doc,
        "SOAL 3: SPESIFIKASI docker-compose.yml MODULAR & RESOURCE LIMITS",
        "Tentukan spesifikasi berkas deklaratif docker-compose.yml yang memuat seluruh dependensi layanan dan menerapkan batasan sumber daya (resource limits) ketat: maksimal CPU 0.25 dan RAM 256 MB pada microservices."
    )
    add_p(
        doc,
        "Konfigurasi disusun secara modular ke dalam file induk docker-compose.yml (mendefinisikan 5 isolated networks) dan 5 modul di direktori compose/ yang digabung otomatis melalui variabel COMPOSE_FILE di berkas .env."
    )
    add_styled_table(
        doc,
        ["Berkas Konfigurasi", "Lapisan Infrastruktur", "Komponen Layanan"],
        [
            ["docker-compose.yml", "Network Segmentation", "5 isolated networks (honeypot_net, frontend_net, backend_net, db_net, monitoring_net)"],
            ["compose/01-database.yml", "Database & Consensus", "etcd, etcd-init, pg-s1..s3-primary/standby, pgpool-s1..s3, pgbouncer-s1..s3"],
            ["compose/02-cache-queue-storage.yml", "Cache, Queue, Storage, CDN", "redis-master/replica/sentinel, rabbitmq, minio-1..4, minio-lb, minio-init, cdn-origin, cdn-edge"],
            ["compose/03-microservices.yml", "Application Tier (Elastic)", "auth-svc (:3001), kep-svc (:3002), pajak-svc (:3003) — tanpa container_name/static IP agar bebas --scale"],
            ["compose/04-gateway-ingress-waf.yml", "Gateway, Ingress & Edge", "kong-1, kong-2, haproxy-1, haproxy-2, keepalived-vip, honeypot, waf (:80/:443)"],
            ["compose/05-monitoring.yml", "Observability Stack", "prometheus (:9090), grafana (:3000), cadvisor (:8080)"],
        ],
        col_widths_cm=[3.8, 3.2, 7.0],
        font_size=8.6,
    )

    add_code_block(
        doc,
        "Cuplikan Spesifikasi Microservices & Batas Resource Ketat (compose/03-microservices.yml)",
        """  auth-svc:
    build:
      context: ./services
      dockerfile: Dockerfile
    image: smartcity/microservices:1
    restart: unless-stopped
    command: ["node", "auth/index.js"]
    environment:
      PORT: "3001"
      NODE_OPTIONS: "--max-old-space-size=160"
      MOCK_DELAY_MIN: "50"
      MOCK_DELAY_MAX: "100"
      ETCD_URL: "http://etcd:2379"
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: "0.25"
          memory: 256M"""
    )

    add_styled_table(
        doc,
        ["Layanan / Kelompok Container", "Jml", "CPU / Unit", "RAM / Unit", "Total CPU", "Total RAM"],
        [
            ["etcd", "1", "0.15", "128 MB", "0.15", "128 MB"],
            ["pg-s1..s3-primary & standby (Patroni)", "6", "0.35", "320 MB", "2.10", "1.920 MB"],
            ["pgpool-s1..s3 (Tuned 192M)", "3", "0.15", "192 MB", "0.45", "576 MB"],
            ["pgbouncer-s1..s3", "3", "0.10", "64 MB", "0.30", "192 MB"],
            ["redis-master / replica / sentinel", "3", "0.25/0.20/0.10", "256/256/64 MB", "0.55", "576 MB"],
            ["rabbitmq", "1", "0.35", "384 MB", "0.35", "384 MB"],
            ["minio-1..4 (EC:2) + minio-lb", "5", "4x0.20 + 0.10", "4x192 + 64 MB", "0.90", "832 MB"],
            ["cdn-edge + cdn-origin", "2", "0.15", "128 MB", "0.30", "256 MB"],
            ["kong-1 + kong-2 (Tuned 1 Worker)", "2", "0.45", "384 MB", "0.90", "768 MB"],
            ["haproxy-1/2 + keepalived-vip", "3", "2x0.15 + 0.10", "2x128 + 64 MB", "0.40", "320 MB"],
            ["waf + honeypot", "2", "0.25 + 0.10", "192 + 64 MB", "0.35", "256 MB"],
            ["prometheus + grafana + cadvisor", "3", "0.25/0.20/0.15", "256/192/96 MB", "0.60", "544 MB"],
            ["Subtotal Infrastruktur Tetap", "34*", "-", "-", "7.35 vCPU", "6.752 MB"],
            ["Microservices Baseline (2 pod x 3 svc)", "6", "0.25", "256 MB", "1.50 vCPU", "1.536 MB"],
            ["TOTAL BASELINE (Normal)", "40", "-", "-", "8.85 vCPU", "8.288 MB"],
            ["Microservices Peak (4 pod x 3 svc)", "12", "0.25", "256 MB", "3.00 vCPU", "3.072 MB"],
            ["TOTAL PEAK (1.000 VU Scale-Out)", "46", "-", "-", "10.35 vCPU", "9.824 MB"],
        ],
        col_widths_cm=[4.9, 0.9, 2.2, 2.3, 1.8, 1.9],
        font_size=8.2,
    )
    add_p(doc, "*Catatan: Terdapat 2 container inisialisasi one-shot tambahan (etcd-init dan minio-init) yang otomatis berhenti (Exited 0) setelah proses seeding selesai.", space_after=6)

    # SOAL 4
    add_soal_heading(
        doc,
        "SOAL 4: REPOSITORI GIT KELOMPOK",
        "Cantumkan tautan repositori Git kelompok yang memuat seluruh kode konfigurasi, diagram arsitektur, dan petunjuk eksekusi yang tertata rapi."
    )
    add_bullet(doc, "Tautan Repositori GitHub Resmi: ", "https://github.com/MahirFadha/smartcity-cloud-infra")
    add_bullet(doc, "Struktur Branch: ", "Branch main memuat implementasi final 40/46 container modular; branch arsip-pertemuan-1 menyimpan desain awal 16 container sebagai dokumentasi evolusi proyek.")
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 072640.png",
        "Gambar 1.3 Tampilan Repositori GitHub smartcity-cloud-infra (Branch main & arsip-pertemuan-1).",
        max_width_cm=14.0,
        max_height_cm=9.0,
    )

    # --------------------------------------------------------------------------
    # BAGIAN II — PERTEMUAN 10: ENVIRONMENT SETUP & CORE DEPLOYMENT (SOAL 5-6)
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN II — PERTEMUAN 10: ENVIRONMENT SETUP & CORE DEPLOYMENT")

    # SOAL 5
    add_soal_heading(
        doc,
        "SOAL 5: DEPLOYMENT KONTAINER INTI & TUNING RESOURCE",
        "Siapkan lingkungan Docker Compose, terapkan resource limits ketat (0,25 CPU / 256M pada microservices), jalankan seluruh layanan inti (Gateway, Redis HA, Auth, Kependudukan, Pajak, Storage, Monitoring), dan buktikan seluruh container berstatus healthy."
    )
    add_p(
        doc,
        "Lingkungan dijalankan pada host Windows 11 WSL2 (alokasi memori 12 GB) dengan skrip baris akhir seragam LF (Unix) dan build image lokal untuk Patroni PostgreSQL 16, Pgpool-II, PgBouncer, MinIO + mc, Node.js Microservices, Keepalived VIP, WAF, dan Honeypot. Untuk menghindari OOM pada pengujian beban tinggi, Kong dituning ke 1 worker Nginx dengan limit 0.45 CPU / 384M, sedangkan Pgpool-II dituning ke 192M dengan num_init_children = 16, memory_cache_enabled = off, dan enable_shared_relcache = off."
    )
    add_p(
        doc,
        "Setelah eksekusi docker compose up -d, seluruh 40 container aktif melewati pemeriksaan dependensi healthcheck dan berstatus Up (healthy), sementara container one-shot etcd-init dan minio-init selesai dengan Exited (0)."
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 072713.png",
        "Gambar 2.1 Verifikasi Status Healthy Seluruh 40 Container Baseline melalui docker compose ps.",
        max_width_cm=14.0,
        max_height_cm=9.0,
    )

    # SOAL 6
    add_soal_heading(
        doc,
        "SOAL 6: VERIFIKASI KLASTER DATABASE HIGH AVAILABILITY (3 SHARDS PATRONI)",
        "Buktikan bahwa seluruh klaster basis data terdistribusi berjalan dalam mode High Availability (Leader aktif + Replica streaming sinkron) dan tersinkronisasi dengan etcd."
    )
    add_p(
        doc,
        "Pengujian menggunakan perintah patronictl list di dalam container utama pada masing-masing physical shard (pg-s1-primary, pg-s2-primary, dan pg-s3-primary). Hasilnya membuktikan ketiga klaster (cluster-shard-1, cluster-shard-2, cluster-shard-3) masing-masing memiliki satu node Leader berstatus running dan satu node Replica berstatus streaming dengan Lag in MB = 0."
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 072806.png",
        "Gambar 2.2 Verifikasi Status Klaster Patroni 3 Physical Shards (Leader Running & Streaming Replica Lag = 0).",
        max_width_cm=13.5,
        max_height_cm=8.5,
    )

    # --------------------------------------------------------------------------
    # BAGIAN III — PERTEMUAN 11: SCALABILITY & LOAD TESTING (SOAL 7-8)
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN III — PERTEMUAN 11: SCALABILITY & LOAD TESTING (1–1.000 CLIENTS)")

    # SOAL 7
    add_soal_heading(
        doc,
        "SOAL 7: PENGUJIAN BEBAN BERTAHAP 1–1.000 VIRTUAL USERS & SKALABILITAS HORIZONTAL",
        "Lakukan load testing bertahap mulai 1 hingga 1.000 Virtual Users menggunakan k6 (target SLA P95 < 200 ms, error rate < 1%), dokumentasikan penskalalan horizontal microservices, dan bandingkan performa sebelum serta sesudah tuning."
    )
    add_p(
        doc,
        "Sebelum pengujian puncak 1.000 VU, klaster microservices diskalakan menjadi 12 pod aktif (total 46 container) via docker compose up -d --scale auth-svc=4 --scale kep-svc=4 --scale pajak-svc=4 diikuti reload Kong agar upstream DNS menyegarkan daftar IP seluruh pod. Pengujian dijalankan selama tepat 3 menit (180 detik) menggunakan skrip tests/load-test-3min.js dengan profil stage 10 -> 100 -> 500 -> 1.000 VU dan THINK_TIME = 3,5 detik."
    )
    add_code_block(
        doc,
        "Skrip Pengujian Beban Bertahap 3 Menit (tests/load-test-3min.js)",
        """import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://waf';
const THINK_TIME = parseFloat(__ENV.THINK_TIME || '3.5');

export const options = {
  stages: [
    { duration: '30s', target: 10 },
    { duration: '30s', target: 100 },
    { duration: '45s', target: 500 },
    { duration: '45s', target: 1000 },
    { duration: '20s', target: 1000 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<200'],
    http_req_failed: ['rate<0.01'],
  },
};"""
    )

    add_p(
        doc,
        "Hasil eksekusi k6 bertahap 3 menit mencatat total 21.201 HTTP request dengan throughput 115,63 req/s dan error rate 0,00% (seluruh 21.201 check berhasil). Latensi tercatat rata-rata 73,44 ms, median 77,66 ms, P90 = 105,53 ms, dan P95 = 130,83 ms (jauh di bawah target SLA 200 ms), dengan latensi maksimum 372,15 ms dan total data diterima 135 MB."
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073019.png",
        "Gambar 3.1 Output Terminal k6 3 Menit (10 -> 1.000 VU): 21.201 Request, Throughput 115,63 req/s, P95 = 130,83 ms, Error = 0,00%.",
        max_width_cm=14.0,
        max_height_cm=9.5,
    )

    add_styled_table(
        doc,
        ["Tahap Uji Beban", "Konfigurasi", "Total Req", "P95 Latency", "Error", "Hasil SLA"],
        [
            ["1. Baseline 200 VU (Pra-Tuning)", "6 pod; Kong 2 worker (320M)", "6.322", "195,63 ms", "0,00%", "Mepet SLA; RAM Kong 94,3%"],
            ["2. Peak 1.000 VU (Pra-Tuning)", "DNS Kong belum refresh; RAM kritis", "7.410", "10,44 s", "0,02%", "GAGAL SLA (kemacetan worker)"],
            ["3. Baseline 200 VU (Pasca-Tuning Kong)", "6 pod; Kong 1 worker (0.45C/384M)", "6.415", "158,37 ms", "0,00%", "Lulus; RAM Kong turun ke 45,4%"],
            ["4. Peak 1.000 VU (55s, Tuning Pgpool)", "12 pod; Pgpool 192M (16 children)", "12.387", "143,87 ms", "0,00%", "Lulus; beban 3 shard merata"],
            ["5. Peak 1.000 VU 3 Menit (Final)", "12 pod (46 container); Tuning penuh", "21.201", "130,83 ms", "0,00%", "LULUS SLA 100% (115,63 req/s)"],
        ],
        col_widths_cm=[3.2, 3.5, 1.4, 1.7, 1.3, 2.9],
        font_size=8.2,
    )

    add_p(
        doc,
        "Pemantauan NET I/O container selama uji beban membuktikan penyeimbangan trafik merata: kong-1 vs kong-2 tepat 50:50 (11,4 MB vs 11,4 MB), 4 pod kep-svc seragam (2,65–2,69 MB per pod), 4 pod pajak-svc seragam (1,55–1,59 MB per pod), serta 3 router pgpool-s1..s3 seimbang (1,89–1,92 MB per shard)."
    )

    # SOAL 8
    add_soal_heading(
        doc,
        "SOAL 8: VERIFIKASI TRAFFIC RATE LIMITING (HTTP 429 TOO MANY REQUESTS)",
        "Buktikan mekanisme pembatasan trafik (Rate Limiting) pada Kong API Gateway dapat menolak kelebihan permintaan per IP klien dengan status HTTP 429."
    )
    add_p(
        doc,
        "Plugin rate-limiting pada config/kong/kong.yml diatur pada 25 request/detik dan 300 request/menit per node Kong (policy: local, limit_by: ip, fault_tolerant: true). Saat diuji dengan burst 80 request paralel menggunakan curl.exe -Z --parallel-max 40, tepat 56 request lolos dengan HTTP 200 OK dan 24 request ditolak dengan HTTP 429 Too Many Requests."
    )
    add_code_block(
        doc,
        "Konfigurasi Plugin Rate Limiting (config/kong/kong.yml)",
        """plugins:
  - name: rate-limiting
    config:
      second: 25
      minute: 300
      policy: local
      limit_by: ip
      fault_tolerant: true
      hide_client_headers: false"""
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073033.png",
        "Gambar 3.2 Verifikasi Traffic Rate Limiting Kong: 56 Request HTTP 200 dan 24 Request HTTP 429.",
        max_width_cm=13.5,
        max_height_cm=6.0,
    )

    # --------------------------------------------------------------------------
    # BAGIAN IV — PERTEMUAN 12: DISASTER RECOVERY & CIRCUIT BREAKER (SOAL 9-10)
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN IV — PERTEMUAN 12: DISASTER RECOVERY & CIRCUIT BREAKER EXECUTION")

    # SOAL 9
    add_soal_heading(
        doc,
        "SOAL 9: KONFIGURASI CIRCUIT BREAKER & PENANGANAN CASCADING FAILURE",
        "Konfigurasikan Active & Passive Circuit Breaker pada Kong API Gateway dan jelaskan perbaikan arsitektur untuk mencegah cascading failure antar-lapisan proxy."
    )
    add_p(
        doc,
        "Setiap upstream pada config/kong/kong.yml dilengkapi passive healthcheck (membuka sirkuit saat 3 kali HTTP 500/502/503/504, TCP failure, atau timeout) dan active healthcheck ke endpoint /health (interval 2 detik saat unhealthy, 3 detik saat healthy). Pada pengujian awal ditemukan bahwa direktif proxy_next_upstream error timeout http_502 http_503 http_504; pada config/keepalived/nginx.conf menyebabkan status 503 dari matinya pajak-svc ikut memicu failover palsu di HAProxy sehingga menimbulkan cascading 502 ke kep-svc. Setelah diubah menjadi proxy_next_upstream error timeout;, isolasi kegagalan menjadi bersih 100%."
    )
    add_code_block(
        doc,
        "Konfigurasi Active & Passive Healthchecks Kong (config/kong/kong.yml) & Perbaikan Keepalived Nginx",
        """# config/kong/kong.yml (upstream pajak-upstream)
    healthchecks:
      active:
        http_path: /health
        timeout: 2
        healthy:   { interval: 3, successes: 1, http_statuses: [200] }
        unhealthy: { interval: 2, http_failures: 2, tcp_failures: 2, timeouts: 2 }
      passive:
        healthy:   { successes: 2, http_statuses: [200, 201, 202, 204, 400, 401, 404, 409] }
        unhealthy: { http_failures: 3, tcp_failures: 3, timeouts: 3, http_statuses: [500, 502, 503, 504] }

# config/keepalived/nginx.conf (pencegahan cascading failure)
            proxy_next_upstream error timeout;
            proxy_next_upstream_tries 2;"""
    )

    # SOAL 10
    add_soal_heading(
        doc,
        "SOAL 10: EKSEKUSI SIMULASI OUTAGE, ISOLASI KEGAGALAN, & PENGUKURAN RTO",
        "Eksekusi simulasi penghentian paksa (stop/kill) service Pajak, buktikan service Kependudukan tetap beroperasi normal tanpa terdampak, dan ukur Recovery Time Objective (RTO) pemulihan otomatis."
    )
    add_p(
        doc,
        "Ketika seluruh pod pajak-svc dihentikan (docker compose stop pajak-svc), permintaan pertama ke /api/pajak/* memicu pembukaan sirkuit (HTTP 503 dalam 6,01 detik), lalu permintaan ke-2 hingga ke-4 langsung diputus fail-fast dalam 4,1–5,3 ms, sementara endpoint /api/kependudukan/* tetap menjawab HTTP 200 OK dalam 71–107 ms. Saat pajak-svc dinyalakan kembali (docker compose start pajak-svc), active healthcheck Kong otomatis menutup sirkuit dan memulihkan layanan menjadi HTTP 200 OK tepat pada RTO = 5,68 detik tanpa restart Kong."
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073136.png",
        "Gambar 4.1 Hasil Uji Disaster Recovery: Isolasi Kegagalan Fail-Fast 4,1–5,3 ms & RTO Pemulihan 5,68 Detik.",
        max_width_cm=14.0,
        max_height_cm=7.5,
    )

    add_styled_table(
        doc,
        ["Fase Pengujian", "Respons /api/pajak/*", "Respons /api/kependudukan/*", "Status Mekanisme"],
        [
            ["Req #1 (pajak-svc stop)", "HTTP 503 (6,01 s)", "HTTP 200 OK (107 ms)", "Deteksi outage & sirkuit dibuka (OPEN)"],
            ["Req #2–#4 (Sirkuit OPEN)", "HTTP 503 (4,1–5,3 ms)", "HTTP 200 OK (71–79 ms)", "Fail-fast aktif; isolasi kep-svc 100%"],
            ["Pemulihan t = 3,9s .. 5,0s", "HTTP 503", "HTTP 200 OK", "Proses startup container & probe awal"],
            ["Pemulihan t = 5,6s (RTO 5,68 s)", "HTTP 200 OK", "HTTP 200 OK", "Active probe sukses; sirkuit CLOSED otomatis"],
        ],
        col_widths_cm=[3.3, 2.9, 3.0, 4.8],
        font_size=8.6,
    )

    # --------------------------------------------------------------------------
    # BAGIAN V — PERTEMUAN 13: MONITORING & RESOURCE ANALYSIS (SOAL 11-12)
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN V — PERTEMUAN 13: MONITORING, OBSERVABILITY & RESOURCE ANALYSIS")

    # SOAL 11
    add_soal_heading(
        doc,
        "SOAL 11: IMPLEMENTASI OBSERVABILITY STACK & VERIFIKASI TARGET PROMETHEUS",
        "Deploy stack monitoring (Prometheus, Grafana, cAdvisor) dan buktikan seluruh target scraping (termasuk pod microservices dinamis) terdeteksi dalam keadaan UP."
    )
    add_p(
        doc,
        "Stack monitoring di compose/05-monitoring.yml mengintegrasikan cAdvisor (metrik container), Prometheus v2.55.1 (scrape interval 10 detik, retensi 24 jam), dan Grafana 11.3.0 (auto-provisioned). Melalui dns_sd_configs pada config/prometheus/prometheus.yml, Prometheus otomatis melacak perubahan jumlah pod ketika layanan di-scale 2 <-> 4 pod. Seluruh 7 grup target pada Prometheus (auth-svc 2/2, cadvisor 1/1, haproxy 2/2, honeypot 1/1, kep-svc 2/2, kong 2/2, pajak-svc 2/2) terverifikasi UP."
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073152.png",
        "Gambar 5.1 Halaman Targets Prometheus: Seluruh 7 Grup Target Scraping Berstatus UP.",
        max_width_cm=14.0,
        max_height_cm=9.5,
    )

    # SOAL 12
    add_soal_heading(
        doc,
        "SOAL 12: VISUALISASI DASHBOARD GRAFANA & ANALISIS UTILISASI RESOURCE",
        "Tampilkan visualisasi metrik pada dashboard Grafana serta analisis konsumsi aktual CPU dan memori (docker stats) terhadap batas resource yang ditetapkan."
    )
    add_p(
        doc,
        "Dashboard Grafana Smart City Cloud Infrastructure — Live Overview memvisualisasikan enam panel real-time: (1) Microservices Throughput (req/s), (2) P95 Latency di bawah ambang 200 ms, (3) Kong HTTP Status Codes (2xx/429/5xx), (4) WAF -> Honeypot Trapped Attacks, (5) Active Microservice Pods (dinamika 6 -> 12 -> 6 pod), dan (6) Microservice Memory Usage RSS."
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 072858.png",
        "Gambar 5.2 Visualisasi 6 Panel Live Overview pada Dashboard Grafana.",
        max_width_cm=14.0,
        max_height_cm=9.0,
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073315.png",
        "Gambar 5.3 Hasil Pemantauan Utilisasi CPU, Memori, dan NET I/O Aktual melalui docker stats --no-stream.",
        max_width_cm=14.0,
        max_height_cm=9.0,
    )

    add_styled_table(
        doc,
        ["Kelompok Container", "Limit Memori", "Utilisasi Aktual (Baseline)", "Evaluasi Efisiensi"],
        [
            ["Kong Gateway (kong-1 & kong-2)", "384 MiB / node", "~47% (~180 MiB)", "Lega pasca-tuning 1 worker Nginx (turun dari 94,3% di 320 MiB)"],
            ["Pgpool-II (pgpool-s1..s3)", "192 MiB / node", "~82–85% (~158–163 MiB)", "Stabil pasca-kenaikan limit ke 192 MiB & cache off"],
            ["Microservices (auth/kep/pajak-svc)", "256 MiB / pod", "~8–15% (~22–38 MiB)", "Efisien berkat --max-old-space-size=160"],
            ["Edge WAF (waf)", "192 MiB", "~6,8% (~13 MiB)", "Ringan untuk terminasi TLS & inspeksi OWASP"],
            ["Ingress HAProxy (haproxy-1/2)", "128 MiB / node", "~9–17% (~12–22 MiB)", "Overhead rendah untuk load balancing L4/L7"],
        ],
        col_widths_cm=[4.0, 2.3, 3.1, 4.6],
        font_size=8.6,
    )

    # --------------------------------------------------------------------------
    # BAGIAN VI — PERTEMUAN 14–16: PROJECT EXTENSION (SOAL 13)
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN VI — PERTEMUAN 14–16: PROJECT EXTENSION (FITUR ENTERPRISE)")

    add_soal_heading(
        doc,
        "SOAL 13: PENGEMBANGAN FITUR LANJUTAN & IMPLEMENTASI ANTARMUKA PORTAL",
        "Rancang dan implementasikan fitur ekstensi berstandar enterprise di luar spesifikasi dasar API Gateway untuk meningkatkan keamanan, skalabilitas data, keandalan transaksi asinkron, serta pengalaman pengguna."
    )
    add_bullet(doc, "1. Autentikasi Warga & Session Management Terdistribusi (auth-svc + Redis Sentinel): ", "Login NIK tervalidasi melalui user read-only svc_auth_ro ke shard DB yang sesuai, lalu menyimpan token sesi UUID secara terdistribusi pada Redis Sentinel HA (TTL 3.600 detik) untuk verifikasi (/api/auth/verify) dan logout terpusat.")
    add_bullet(doc, "2. Edge Security (WAF HTTPS/443 + Isolated Honeypot): ", "Inspeksi regex OWASP (SQLi, XSS, LFI/.env, scanner) di lapisan WAF yang mengalihkan penyerang ke container honeypot pada subnet terisolasi (172.20.10.10) dengan balasan decoy HTTP 403, SSH decoy port 2222, serta ekspor metrik smartcity_honeypot_attacks_total.")
    add_bullet(doc, "3. Logical Sharding Dinamis via Etcd, Async Peak-Shaving RabbitMQ, & Dual-Edge CDN + MinIO EC:2: ", "LogicalShardRouter memetakan NIK ke 12 logical shards (BigInt(NIK) % 12) dengan sinkronisasi /smartcity/shard_map dari etcd setiap 10 detik. Pembayaran pajak diproses asinkron via RabbitMQ (HTTP 202 + distributed lock anti double-payment), lalu bukti bayar disimpan di 4-node MinIO EC:2 dan dilayani melalui Dual-Edge CDN.")
    add_bullet(doc, "4. Pemisahan Antarmuka Dual-UI (Portal Warga & Console DevOps): ", "Antarmuka dibagi menjadi Portal Layanan Publik Kota Surabaya (http://localhost/ — frontend/index.html) dengan login sessionStorage, tab Kependudukan, tab Pajak Daerah lengkap dengan polling status & modal cetak bukti bayar, serta graceful degradation untuk HTTP 429/5xx; dan Console Testing DevOps (http://localhost/demo.html — frontend/demo.html) untuk pengujian multi-shard, WAF/Honeypot, burst 429, serta Live Request Trace.")

    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073336.png",
        "Gambar 6.1 Halaman Login Portal Warga Real (http://localhost/) dengan Akun Uji Cepat.",
        max_width_cm=13.0,
        max_height_cm=9.0,
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073351.png",
        "Gambar 6.2 Dashboard Layanan Kependudukan & Pajak Daerah pada Portal Warga Real.",
        max_width_cm=14.0,
        max_height_cm=9.0,
    )
    add_figure(
        doc,
        DOK_DIR / "Screenshot 2026-12-03 073403.png",
        "Gambar 6.3 Console Demo/Testing DevOps (http://localhost/demo.html) Membuktikan Auth Redis Session, 3 Physical Shards, SQLi -> Honeypot 403, dan Live Request Trace.",
        max_width_cm=14.0,
        max_height_cm=9.0,
    )

    # --------------------------------------------------------------------------
    # BAGIAN VII — KESIMPULAN & REKOMENDASI
    # --------------------------------------------------------------------------
    add_bagian_heading(doc, "BAGIAN VII — KESIMPULAN & REKOMENDASI PENGEMBANGAN")
    add_p(
        doc,
        "Seluruh target Pertemuan 9 hingga Pertemuan 16 telah berhasil diselesaikan, diuji, dan diverifikasi secara kuantitatif. Infrastruktur Portal Satu Pintu Smart City beroperasi stabil pada 40 container baseline hingga 46 container peak (10,35 vCPU / 9.824 MB), lulus uji beban k6 3 menit hingga 1.000 VU dengan 21.201 request (115,63 req/s, latensi P95 = 130,83 ms < 200 ms SLA, error rate 0,00%), menegakkan Rate Limiting (56 HTTP 200 & 24 HTTP 429), memutus kegagalan parsial via Circuit Breaker dengan isolasi 100% dan RTO = 5,68 detik, serta terpantau penuh oleh Prometheus (7/7 UP) dan Grafana."
    )
    add_p(doc, "Rekomendasi Pengembangan Skala Produksi:", bold_prefix=None, space_after=3)
    add_bullet(doc, "1. Orkestrasi Kubernetes & Horizontal Pod Autoscaler (HPA): ", "Mengotomatiskan scale-out pod microservices berdasarkan metrik CPU dan RPS Prometheus.")
    add_bullet(doc, "2. Kong Rate Limiting Terpusat via Redis Sentinel: ", "Mengubah policy: local menjadi policy: redis agar kuota per IP sinkron secara global di seluruh node Kong.")
    add_bullet(doc, "3. Sertifikat TLS Publik ACME/Let's Encrypt & Backup WAL Terjadwal: ", "Mengganti sertifikat self-signed WAF dengan CA publik tepercaya serta mengaktifkan pengarsipan WAL Patroni ke object storage eksternal.")

    doc.save(OUT_DOCX)


def main():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    diag_arch = DOK_DIR / "Diagram Arsitektur.png"
    diag_net = ASSETS_DIR / "diagram_topologi_jaringan.png"

    print("Generating network topology diagram...")
    generate_network_topology_diagram(diag_net)
    print("Building Word document using Dokumentasi/Diagram Arsitektur.png...")
    build_document(diag_arch, diag_net)
    print(f"Done: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
