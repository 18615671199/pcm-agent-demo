"""Word (.docx) 导出器 —— 对齐集成方 JSA 管理细则表样式

样式来源：赵祯提供的《盐城LPG项目 作业前风险分析（JSA）管理细则》.doc
特征：仿宋/黑体、细线边框、两层合并表头、国标公文风
"""
from __future__ import annotations
import io
from datetime import datetime

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ── 样式常量 ──
FONT_CN = "仿宋"
FONT_CN_HEAD = "黑体"
FONT_EN = "Times New Roman"
FONT_SIZE = 11           # 五号
LINE_SPACING = 1.25


def _set_cell_shading(cell, color_hex: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color_hex)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def _set_cell_borders(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    # 先清掉旧的 borders（避免重复）
    for old in tc_pr.findall(qn("w:tcBorders")):
        tc_pr.remove(old)
    tc_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        tc_borders.append(el)
    tc_pr.append(tc_borders)


def _set_cell_text(cell, text, *, bold=False, center=False, font_cn=FONT_CN):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(str(text) if text is not None else "")
    run.bold = bold
    run.font.size = Pt(FONT_SIZE)
    run.font.name = FONT_EN
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), font_cn)
    r_fonts.set(qn("w:ascii"), FONT_EN)
    r_fonts.set(qn("w:hAnsi"), FONT_EN)


def _new_doc() -> Document:
    doc = Document()
    s = doc.sections[0]
    s.page_width = Cm(21.0)
    s.page_height = Cm(29.7)
    s.top_margin = Cm(2.54)
    s.bottom_margin = Cm(2.54)
    s.left_margin = Cm(3.17)
    s.right_margin = Cm(3.17)
    return doc


def _add_title(doc: Document, text: str, subtitle: str = ""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(22)
    run.font.name = FONT_EN
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), "黑体")
    r_fonts.set(qn("w:ascii"), FONT_EN)
    r_fonts.set(qn("w:hAnsi"), FONT_EN)
    p.paragraph_format.space_after = Pt(6)

    if subtitle:
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run2 = p2.add_run(subtitle)
        run2.font.size = Pt(11)
        run2.font.name = FONT_EN
        r_pr2 = run2._r.get_or_add_rPr()
        r_fonts2 = r_pr2.find(qn("w:rFonts"))
        if r_fonts2 is None:
            r_fonts2 = OxmlElement("w:rFonts")
            r_pr2.insert(0, r_fonts2)
        r_fonts2.set(qn("w:eastAsia"), FONT_CN)
        r_fonts2.set(qn("w:ascii"), FONT_EN)
        r_fonts2.set(qn("w:hAnsi"), FONT_EN)


def _add_section_head(doc: Document, text: str):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = FONT_EN
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), "黑体")
    r_fonts.set(qn("w:ascii"), FONT_EN)
    r_fonts.set(qn("w:hAnsi"), FONT_EN)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)


# ═══════════════════════════════════════════════════════════════
# 风险辨识表（单层表头）
# ═══════════════════════════════════════════════════════════════

RISK_HEADER = ["序号", "危险名称", "危险级别", "风险等级描述", "风险产生原因", "预防措施"]
RISK_WIDTHS = [Cm(1.0), Cm(3.2), Cm(2.0), Cm(3.5), Cm(4.5), Cm(5.0)]


def _add_risk_table(doc: Document, rows: list[dict]):
    table = doc.add_table(rows=1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, w in enumerate(RISK_WIDTHS):
        for row in table.rows:
            row.cells[i].width = w
    hdr = table.rows[0]
    for i, h in enumerate(RISK_HEADER):
        _set_cell_text(hdr.cells[i], h, bold=True, center=True, font_cn=FONT_CN_HEAD)
        _set_cell_shading(hdr.cells[i], "E8E8E8")
        _set_cell_borders(hdr.cells[i])
    for item in rows:
        tr = table.add_row().cells
        vals = [
            item.get("seq", ""), item.get("hazard_name", ""), item.get("hazard_level", ""),
            item.get("hazard_level_desc", ""), item.get("risk_cause", ""), item.get("prevention", ""),
        ]
        for i, v in enumerate(vals):
            _set_cell_text(tr[i], str(v) if v else "", center=(i == 0))
            _set_cell_borders(tr[i])
    doc.add_paragraph()


# ═══════════════════════════════════════════════════════════════
# JSA 作业安全分析表 —— 完全对齐赵祯提供的 JSA 管理细则截图
#
# 10 列 × 2 行表头：
# Row 1: 施工工作 | 危害因素描述 | 风险评价（LEC 法，跨 5 列） | 现有控制措施 | 进一步改进措施 | 剩余风险
# Row 2: (被merge) | (被merge)    | L | E | C | LEC | 风险等级 | (被merge)   | (被merge)   | 是否可接受
# 注：剩余风险列不 merge，保留独立子列标题
# ═══════════════════════════════════════════════════════════════

JSA_WIDTHS = [Cm(1.1), Cm(2.3), Cm(1.2), Cm(1.2), Cm(1.2), Cm(1.2), Cm(1.3), Cm(2.5), Cm(2.5), Cm(1.2)]


def _lec_to_level(score) -> str:
    """方案 B：国标 LEC 法经典阈值"""
    try:
        s = int(score)
    except (TypeError, ValueError):
        return ""
    if s >= 320:
        return "重大危险"
    elif s >= 160:
        return "高度危险"
    elif s >= 70:
        return "显著危险"
    elif s >= 20:
        return "一般危险"
    else:
        return "稍有危险"


def _add_jsa_table(doc: Document, rows: list[dict], header_meta: dict | None = None):
    # 表头上的项目信息
    if header_meta:
        parts = []
        for k, v in header_meta.items():
            if v and k in ("project", "work_name", "work_type", "location", "date"):
                label = {"project": "项目", "work_name": "作业名称", "work_type": "作业类型",
                         "location": "地点", "date": "日期"}.get(k, k)
                parts.append(f"{label}：{v}")
        if parts:
            p = doc.add_paragraph("    ".join(parts))
            if p.runs:
                p.runs[0].font.size = Pt(10.5)
                run = p.runs[0]
                r_pr = run._r.get_or_add_rPr()
                r_fonts = r_pr.find(qn("w:rFonts"))
                if r_fonts is None:
                    r_fonts = OxmlElement("w:rFonts")
                    r_pr.insert(0, r_fonts)
                r_fonts.set(qn("w:eastAsia"), FONT_CN)
                r_fonts.set(qn("w:ascii"), FONT_EN)
                r_fonts.set(qn("w:hAnsi"), FONT_EN)

    # 10 列 × 2 行表
    table = doc.add_table(rows=2, cols=10)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    top = table.rows[0].cells
    bot = table.rows[1].cells

    # ── 先 merge（必须在设文字之前！merge 会清空主单元格） ──
    # 1. 风险评价横向 merge col2-col6（span 5）
    top[2].merge(top[6])

    # 2. 纵向 merge top→bot：施工工作(0)、危害因素(1)、现有控制(7)、改进措施(8)
    #    剩余风险(9) 不 merge，bot[9] 保留独立子列 "是否可接受"
    for col in (0, 1, 7, 8):
        top[col].merge(bot[col])

    # ── merge 后再设所有文字（merge 会清掉之前设的） ──
    # top row 独立单元格
    top_text = ["施工工作", "危害因素描述", "风险评价（LEC 法）", "", "", "", "",
                "现有控制措施", "进一步改进措施", "剩余风险"]
    for i, lbl in enumerate(top_text):
        if lbl:
            _set_cell_text(top[i], lbl, bold=True, center=True, font_cn=FONT_CN_HEAD)
            _set_cell_shading(top[i], "E8E8E8")

    # bot row（被 merge 的 col 0,1,7,8 留空；独立的 col 2-6 和 col 9 设子列标题）
    bot_text = ["", "", "可能性 L", "暴露频率 E", "严重度 C", "风险值 LEC",
                "风险等级", "", "", "是否可接受"]
    for i, lbl in enumerate(bot_text):
        if lbl:
            _set_cell_text(bot[i], lbl, bold=True, center=True, font_cn=FONT_CN_HEAD)
            _set_cell_shading(bot[i], "E8E8E8")

    # ── 所有表头单元格补边框 ──
    for row in table.rows:
        for cell in row.cells:
            _set_cell_borders(cell)

    # ── 数据行：10 列 正确映射到两层合并表头 ──
    #  col0 施工工作(纵向merge) → seq + work_step
    #  col1 危害因素描述(纵向merge) → hazard_factor
    #  col2 可能性 L → likelihood
    #  col3 暴露频率 E → exposure
    #  col4 严重度 C → consequence
    #  col5 风险值 LEC → lec_score
    #  col6 风险等级 → risk_level (由方案 B 计算)
    #  col7 现有控制措施(纵向merge) → existing_control
    #  col8 进一步改进措施(纵向merge) → further_improvement
    #  col9 剩余风险/是否可接受 → remaining_risk_acceptable
    for item in rows:
        cells = table.add_row().cells
        risk_level = _lec_to_level(item.get("lec_score"))
        seq = str(item.get("seq", "") or "")
        work = str(item.get("work_step", "") or "")
        vals = [
            f"{seq}  {work}",                                  # col0 施工工作
            str(item.get("hazard_factor", "") or ""),         # col1 危害因素
            str(item.get("likelihood", "") or ""),             # col2 L
            str(item.get("exposure", "") or ""),                # col3 E
            str(item.get("consequence", "") or ""),             # col4 C
            str(item.get("lec_score", "") or ""),               # col5 LEC
            risk_level,                                          # col6 风险等级
            str(item.get("existing_control", "") or ""),        # col7 现有控制
            str(item.get("further_improvement", "") or ""),     # col8 改进措施
            str(item.get("remaining_risk_acceptable", "") or ""),  # col9 可接受
        ]
        for i, v in enumerate(vals):
            center = i in (2, 3, 4, 5, 6, 9)
            _set_cell_text(cells[i], str(v) if v else "", center=center)
            cells[i].width = JSA_WIDTHS[i]
            _set_cell_borders(cells[i])

    doc.add_paragraph()


# ═══════════════════════════════════════════════════════════════
# 应急预案（纯文本）
# ═══════════════════════════════════════════════════════════════

def _add_emergency_plan(doc: Document, text: str):
    if not text:
        return
    _add_section_head(doc, "三、应急预案")
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(FONT_SIZE)
    run.font.name = FONT_EN
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), FONT_CN)
    r_fonts.set(qn("w:ascii"), FONT_EN)
    r_fonts.set(qn("w:hAnsi"), FONT_EN)
    p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = LINE_SPACING


# ═══════════════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════════════

def build_risk_docx(output: dict, input_obj: dict | None = None) -> bytes:
    doc = _new_doc()

    project = input_obj.get("project", "") if input_obj else ""
    work_name = input_obj.get("work_name", "") if input_obj else ""
    work_type = input_obj.get("work_type", "") if input_obj else ""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    _add_title(doc, "风险识别与 JSA 作业安全分析报告",
               f"项目：{project}  作业：{work_name or work_type}  生成时间：{now}")

    risk_rows = output.get("risk_table") or []
    if risk_rows:
        _add_section_head(doc, "一、风险辨识表")
        _add_risk_table(doc, risk_rows)

    jsa_rows = output.get("jsa_table") or []
    jsa_header = output.get("jsa_header") or {}
    if jsa_rows:
        _add_section_head(doc, "二、JSA 作业安全分析表（LEC 法）")
        header_meta = {k: v for k, v in jsa_header.items() if v} if jsa_header else None
        _add_jsa_table(doc, jsa_rows, header_meta)

    ep = output.get("emergency_plan") or ""
    if ep:
        _add_emergency_plan(doc, ep)

    # 页脚
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(f"—— PCM Agent 自动生成  {now}")
    run.font.size = Pt(9)
    run.font.name = FONT_EN
    run.font.color.rgb = RGBColor(128, 128, 128)
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), FONT_CN)
    r_fonts.set(qn("w:ascii"), FONT_EN)
    r_fonts.set(qn("w:hAnsi"), FONT_EN)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_quality_docx(output: dict, input_obj: dict | None = None) -> bytes:
    doc = _new_doc()

    project = input_obj.get("project", "") if input_obj else ""
    work_name = input_obj.get("work_name", "") if input_obj else ""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    _add_title(doc, "质量检查清单报告", f"项目：{project}  作业：{work_name}  生成时间：{now}")

    checklist = output.get("checklist") or output.get("items") or []
    if checklist:
        _add_section_head(doc, "质量检查清单")
        headers = ["序号", "检查项", "检查标准", "结果"]
        widths = [Cm(1.2), Cm(4.5), Cm(7.0), Cm(2.5)]
        table = doc.add_table(rows=1, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, w in enumerate(widths):
            for row in table.rows:
                row.cells[i].width = w
        hdr = table.rows[0]
        for i, h in enumerate(headers):
            _set_cell_text(hdr.cells[i], h, bold=True, center=True, font_cn=FONT_CN_HEAD)
            _set_cell_shading(hdr.cells[i], "E8E8E8")
            _set_cell_borders(hdr.cells[i])
        for i, item in enumerate(checklist):
            tr = table.add_row().cells
            label = item.get("item") or item.get("label") or item.get("name") or ""
            standard = item.get("standard") or item.get("criteria") or ""
            result = item.get("result") or item.get("pass") or item.get("status") or ""
            if isinstance(result, bool):
                result = "合格" if result else "不合格"
            elif result in ("pass", "PASS", "Pass"):
                result = "合格"
            elif result in ("fail", "FAIL", "Fail"):
                result = "不合格"
            vals = [i + 1, label, standard, result]
            for j, v in enumerate(vals):
                _set_cell_text(tr[j], str(v) if v is not None else "", center=(j in (0, 3)))
                _set_cell_borders(tr[j])

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
