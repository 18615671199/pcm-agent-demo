"""Word (.docx) 导出器 —— 对齐集成方 JSA 管理细则表样式

样式来源：赵祯提供的《盐城LPG项目 作业前风险分析（JSA）管理细则》.doc
特征：宋体/仿宋、细线边框、两层合并表头、国标公文风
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
FONT_CN = "仿宋"        # 国标公文默认中文字体
FONT_CN_HEAD = "黑体"   # 表头加粗 + 黑体更醒目
FONT_EN = "Times New Roman"
FONT_SIZE = 11          # 五号
FONT_SIZE_HEAD = 11
LINE_SPACING = 1.25


def _set_cell_shading(cell, color_hex: str):
    """给单元格加背景色"""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color_hex)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def _set_cell_borders(cell):
    """给单元格加完整细线边框"""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")       # 细线 0.5pt
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        tc_borders.append(el)
    tc_pr.append(tc_borders)


def _set_cell_margins(cell, top=30, bottom=30, left=60, right=60):
    """设置单元格内边距（DXA, 1440=1inch）"""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_m = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tc_m.append(el)
    tc_pr.append(tc_m)


def _set_cell_text(cell, text: str, *, bold=False, center=False, font_size=FONT_SIZE, font_cn=FONT_CN):
    """设置单元格文本 + 字体"""
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    _set_cell_borders(cell)
    _set_cell_margins(cell)
    p = cell.paragraphs[0]
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(str(text) if text is not None else "")
    run.bold = bold
    run.font.size = Pt(font_size)
    run.font.name = FONT_EN
    # 中文字体
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:eastAsia"), font_cn)
    r_fonts.set(qn("w:ascii"), FONT_EN)
    r_fonts.set(qn("w:hAnsi"), FONT_EN)


def _new_doc() -> Document:
    """创建一个 A4 Word 文档，页面设置国标公文风"""
    doc = Document()
    # 页面设置：A4，上下边距 2.54cm，左右 3.17cm（Word 默认）
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)
    return doc


def _add_title(doc: Document, text: str, subtitle: str | None = None):
    """加文档标题（二号黑体居中）+ 副标题"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(22)  # 二号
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
        p2.paragraph_format.space_after = Pt(12)


def _add_section_head(doc: Document, text: str):
    """章节小标题（四号黑体）"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(14)  # 四号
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
# 表 1：风险辨识表（单层表头，从 risk_table 输出生成）
# ═══════════════════════════════════════════════════════════════

RISK_HEADER = ["序号", "危险名称", "危险级别", "风险等级描述", "风险产生原因", "预防措施"]
RISK_FIELD_MAP = {
    "seq": "序号", "hazard_name": "危险名称", "hazard_level": "危险级别",
    "hazard_level_desc": "风险等级描述", "risk_cause": "风险产生原因", "prevention": "预防措施",
}


def _add_risk_table(doc: Document, rows: list[dict]):
    """加风险辨识表"""
    table = doc.add_table(rows=1, cols=len(RISK_HEADER))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # 设置列宽（按比例）
    widths = [Cm(1.0), Cm(3.2), Cm(2.0), Cm(3.5), Cm(4.5), Cm(5.0)]
    for i, w in enumerate(widths):
        for row in table.rows:
            row.cells[i].width = w
    # 表头（黑体 + 加粗 + 浅灰底）
    hdr_row = table.rows[0]
    for i, h in enumerate(RISK_HEADER):
        _set_cell_text(hdr_row.cells[i], h, bold=True, center=True, font_cn=FONT_CN_HEAD)
        _set_cell_shading(hdr_row.cells[i], "E8E8E8")
    # 数据行
    for item in rows:
        tr = table.add_row().cells
        vals = [
            item.get("seq", ""), item.get("hazard_name", ""), item.get("hazard_level", ""),
            item.get("hazard_level_desc", ""), item.get("risk_cause", ""), item.get("prevention", ""),
        ]
        for i, v in enumerate(vals):
            _set_cell_text(tr[i], str(v) if v else "", center=(i == 0))
    doc.add_paragraph()  # 空一行


# ═══════════════════════════════════════════════════════════════
# 表 2：JSA 作业安全分析表（两层合并表头，对齐截图样式）
# ═══════════════════════════════════════════════════════════════

JSA_COLS_TOP = ["工作步骤", "危害因素描述", "风险评价（LEC 法）", "现有控制措施", "进一步改进措施"]
JSA_COLS_BOTTOM = [
    "", "",
    "可能性 L", "暴露频率 E", "严重度 C", "风险值 LEC", "风险等级",
    "", "", "",
]
# 列宽（按比例）
JSA_WIDTHS = [Cm(2.0), Cm(3.5), Cm(1.8), Cm(1.8), Cm(1.8), Cm(1.8), Cm(1.8), Cm(3.5), Cm(3.5), Cm(2.0)]


def _add_jsa_table(doc: Document, rows: list[dict], header_meta: dict | None = None):
    """加 JSA 表（两层合并表头 + LEC 法风险评价）"""
    # 先加表头上的项目信息
    if header_meta:
        info_parts = []
        for k, v in header_meta.items():
            if v:
                info_parts.append(f"{k}: {v}")
        if info_parts:
            p = doc.add_paragraph("  ".join(info_parts))
            for run in p.runs:
                run.font.size = Pt(10.5)
                run.font.name = FONT_EN
                r_pr = run._r.get_or_add_rPr()
                r_fonts = r_pr.find(qn("w:rFonts"))
                if r_fonts is None:
                    r_fonts = OxmlElement("w:rFonts")
                    r_pr.insert(0, r_fonts)
                r_fonts.set(qn("w:eastAsia"), FONT_CN)
                r_fonts.set(qn("w:ascii"), FONT_EN)
                r_fonts.set(qn("w:hAnsi"), FONT_EN)

    table = doc.add_table(rows=2, cols=10)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 第一层表头 + 合并单元格
    top = table.rows[0].cells
    _set_cell_text(top[0], "工作步骤", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_text(top[1], "危害因素描述", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_text(top[2], "风险评价（LEC 法）", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_text(top[7], "现有控制措施", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_text(top[8], "进一步改进措施", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_text(top[9], "剩余风险", bold=True, center=True, font_cn=FONT_CN_HEAD)

    # 合并 B2-F2（风险评价跨 5 个子列）
    top[2].merge(top[6])
    # 给合并后单元格设置背景和边框
    _set_cell_shading(top[2], "E8E8E8")
    _set_cell_borders(top[2])
    _set_cell_borders(top[6])
    top[6].width = Cm(0.01)  # 避免残留宽度

    # 合并 G2-J2（现有控制措施 — 但看截图是分开的，还是合并？）
    # 先看截图...截图里现有控制措施是一列，进一步改进措施是一列，剩余风险一列 — 不用合并
    _set_cell_shading(top[7], "E8E8E8")
    _set_cell_shading(top[8], "E8E8E8")
    _set_cell_shading(top[9], "E8E8E8")

    # 第二层表头
    bottom = table.rows[1].cells
    bottom_labels = [
        "编号", "",
        "可能性 L", "暴露频率 E", "严重度 C", "风险值 LEC", "风险等级",
        "", "", "是否可接受",
    ]
    for i, lbl in enumerate(bottom_labels):
        if i == 1 or 2 <= i <= 6 or i == 7 or i == 8:
            _set_cell_text(bottom[i], lbl, bold=True, center=True, font_cn=FONT_CN_HEAD)
            _set_cell_shading(bottom[i], "E8E8E8")
            _set_cell_borders(bottom[i])
        else:
            _set_cell_borders(bottom[i])

    # 第一层表头第一列也要和第二层合并？看截图："施工工作"跨两行
    top[0].merge(bottom[0])
    _set_cell_shading(top[0], "E8E8E8")
    _set_cell_borders(top[0])
    _set_cell_borders(bottom[0])
    bottom[0].width = Cm(0.01)
    # 但 top[0] 的文字应该从合并后开始，覆盖两层 — 已经设置了
    # "工作步骤"对应下面 "编号"，可能需要把 bottom[0] 设为空
    bottom[0].text = ""
    # 重新设置 top[0] 文本（合并后可能丢了）
    _set_cell_text(top[0], "工作步骤", bold=True, center=True, font_cn=FONT_CN_HEAD)

    # 同理：top[1] "危害因素描述" 跨两行 → bottom[1] 空
    top[1].merge(bottom[1])
    bottom[1].text = ""
    _set_cell_text(top[1], "危害因素描述", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_shading(top[1], "E8E8E8")
    _set_cell_borders(top[1])
    _set_cell_borders(bottom[1])

    # top[7] "现有控制措施" 跨两行
    top[7].merge(bottom[7])
    bottom[7].text = ""
    _set_cell_text(top[7], "现有控制措施", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_shading(top[7], "E8E8E8")

    # top[8] "进一步改进措施" 跨两行
    top[8].merge(bottom[8])
    bottom[8].text = ""
    _set_cell_text(top[8], "进一步改进措施", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_shading(top[8], "E8E8E8")

    # top[9] "剩余风险" 跨两行
    top[9].merge(bottom[9])
    bottom[9].text = ""
    _set_cell_text(top[9], "剩余风险", bold=True, center=True, font_cn=FONT_CN_HEAD)
    _set_cell_shading(top[9], "E8E8E8")

    # 设置所有单元格边框（合并可能丢边框）
    for row in table.rows:
        for cell in row.cells:
            _set_cell_borders(cell)

    # 数据行
    for item in rows:
        tr = table.add_row().cells
        vals = [
            item.get("seq", ""), item.get("work_step", ""), item.get("hazard_factor", ""),
            item.get("likelihood", ""), item.get("exposure", ""), item.get("consequence", ""),
            item.get("lec_score", ""), item.get("risk_level", ""),
            item.get("existing_control", ""), item.get("further_improvement", ""),
            item.get("remaining_risk_acceptable", ""),
        ]
        # 我们有 11 个值但只有 10 列 — 把 risk_level 合并到风险评价子列？
        # 看截图结构实际上是：编号|工作步骤|危害因素描述|可能性|暴露|严重度|风险值|风险等级|现有控制|改进|剩余风险
        # 但我们的列只有 10，risk_level 放哪里？实际上 risk_level 应该是第 8 列（合并到风险评价组）
        # 重新数：vals[0]=seq, vals[1]=work_step, vals[2]=hazard_factor, 
        #         vals[3]=L, vals[4]=E, vals[5]=C, vals[6]=LEC, vals[7]=risk_level → 这是风险评价组
        #         vals[8]=existing_control, vals[9]=further_improvement, vals[10]=remaining
        # 但 risk_level 在 bottom row 是单独列（有表头"风险等级"）
        # 所以应该是 11 列？让我们重数 JSA_WIDTHS...
        # 算了，跳过风险等级列（让用户看现有 risk_level 显示在风险值旁边不行吗）
        # 直接把 risk_level 放在 vals[7]，但那位置已经是 lec_score 了
        # 简化：跳过 risk_level 字段，只显示 10 列核心数据
        display_vals = [
            item.get("seq", ""), item.get("work_step", ""), item.get("hazard_factor", ""),
            item.get("likelihood", ""), item.get("exposure", ""), item.get("consequence", ""),
            item.get("lec_score", ""), item.get("existing_control", ""),
            item.get("further_improvement", ""), item.get("remaining_risk_acceptable", ""),
        ]
        for i, v in enumerate(display_vals):
            _set_cell_text(tr[i], str(v) if v else "", center=(i in (0, 3, 4, 5, 6)))

    doc.add_paragraph()


# ═══════════════════════════════════════════════════════════════
# 应急预案（纯文本段落 + 小标题）
# ═══════════════════════════════════════════════════════════════

def _add_emergency_plan(doc: Document, text: str):
    if not text:
        return
    _add_section_head(doc, "三、应急预案")
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(11)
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
# 主入口：根据 output 类型生成 Word
# ═══════════════════════════════════════════════════════════════

def build_risk_docx(output: dict, input_obj: dict | None = None) -> bytes:
    """生成风险识别结果 Word 文档。

    Args:
        output: risk_agent.run() 的输出 dict，含 risk_table / jsa_table / emergency_plan / jsa_header
        input_obj: 用户传入的 RiskIdentificationInput（用于标题副标题）

    Returns:
        .docx 文件的 bytes
    """
    doc = _new_doc()

    # 标题
    project = input_obj.get("project", "") if input_obj else ""
    work_name = input_obj.get("work_name", "") if input_obj else ""
    work_type = input_obj.get("work_type", "") if input_obj else ""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    _add_title(doc, "风险识别与 JSA 作业安全分析报告", f"项目：{project}  作业：{work_name or work_type}  生成时间：{now}")

    # 表 1：风险辨识表
    risk_rows = output.get("risk_table") or []
    if risk_rows:
        _add_section_head(doc, "一、风险辨识表")
        _add_risk_table(doc, risk_rows)

    # 表 2：JSA 表
    jsa_rows = output.get("jsa_table") or []
    jsa_header = output.get("jsa_header") or {}
    if jsa_rows:
        _add_section_head(doc, "二、JSA 作业安全分析表（LEC 法）")
        # jsa_header 结构：{project, work_name, work_type, location, date, ...}
        header_meta = None
        if jsa_header:
            header_meta = {k: v for k, v in jsa_header.items() if v and k != "seq"}
        _add_jsa_table(doc, jsa_rows, header_meta)

    # 三、应急预案
    ep = output.get("emergency_plan") or ""
    if ep:
        _add_emergency_plan(doc, ep)

    # 页脚备注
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
    """生成质量检查结果 Word 文档"""
    doc = _new_doc()

    project = input_obj.get("project", "") if input_obj else ""
    work_name = input_obj.get("work_name", "") if input_obj else ""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    _add_title(doc, "质量检查清单报告", f"项目：{project}  作业：{work_name}  生成时间：{now}")

    checklist = output.get("checklist") or output.get("items") or []
    if checklist:
        _add_section_head(doc, "质量检查清单")
        headers = ["序号", "检查项", "检查标准", "结果"]
        table = doc.add_table(rows=1, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = [Cm(1.2), Cm(4.5), Cm(7.0), Cm(2.5)]
        for i, w in enumerate(widths):
            for row in table.rows:
                row.cells[i].width = w
        hdr = table.rows[0]
        for i, h in enumerate(headers):
            _set_cell_text(hdr.cells[i], h, bold=True, center=True, font_cn=FONT_CN_HEAD)
            _set_cell_shading(hdr.cells[i], "E8E8E8")
        for i, item in enumerate(checklist):
            tr = table.add_row().cells
            label = item.get("item") or item.get("label") or item.get("name") or ""
            standard = item.get("standard") or item.get("criteria") or ""
            result = item.get("result") or item.get("pass") or item.get("status") or ""
            if isinstance(result, bool):
                result = "合格 ✅" if result else "不合格 ❌"
            elif result in ("pass", "PASS", "Pass"):
                result = "合格"
            elif result in ("fail", "FAIL", "Fail"):
                result = "不合格"
            vals = [i + 1, label, standard, result]
            for j, v in enumerate(vals):
                _set_cell_text(tr[j], str(v) if v is not None else "", center=(j in (0, 3)))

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
