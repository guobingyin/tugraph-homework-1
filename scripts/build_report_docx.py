# -*- coding: utf-8 -*-
"""把 README.md 渲染为排版良好的 Word 实验报告 report.docx（之后可用 Word/LibreOffice 转 PDF）。"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "README.md"
OUT_PATH = ROOT / "report.docx"

FONT_CN = "Microsoft YaHei"
FONT_EN = "Microsoft YaHei"
FONT_CODE = "Consolas"
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BLUE = RGBColor(0x1F, 0x5C, 0x99)
GRAY = RGBColor(0x59, 0x59, 0x59)
LIGHT = "F4F7FB"
CODE_BG = "F3F5F7"


def set_run_font(run, name=FONT_CN, size=None, bold=None, color=None, italic=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_CN)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def shade(element_pr, fill):
    """给段落/单元格的 pPr 或 tcPr 加底纹。"""
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def shade_paragraph(paragraph, fill):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_margins(cell, top=70, bottom=70, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for tag, value in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(value))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def add_hyperlink(paragraph, text, url, size=10):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), FONT_EN)
    rFonts.set(qn("w:hAnsi"), FONT_EN)
    rFonts.set(qn("w:eastAsia"), FONT_CN)
    rPr.append(rFonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\[[^\]\n]+\]\([^)\n]+\)|<https?://[^>]+>)")


def add_inline(paragraph, text, size=10.5, color=None, bold_all=False):
    pos = 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            set_run_font(r, size=size, color=color, bold=bold_all or None)
        token = m.group(0)
        if token.startswith("**") and token.endswith("**"):
            # 粗体内部可能还嵌套了 `代码`，递归解析，避免把反引号原样排出来
            add_inline(paragraph, token[2:-2], size=size, color=color, bold_all=True)
        elif token.startswith("`") and token.endswith("`"):
            r = paragraph.add_run(token[1:-1])
            set_run_font(r, name=FONT_CODE, size=max(size - 1.0, 8), color=RGBColor(0x8A, 0x1E, 0x4B))
            r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_CN)
            if bold_all:
                r.bold = True
        elif token.startswith("["):
            mm = re.match(r"\[([^\]]+)\]\(([^)]+)\)", token)
            add_hyperlink(paragraph, mm.group(1), mm.group(2), size=size)
        elif token.startswith("<http"):
            url = token[1:-1]
            add_hyperlink(paragraph, url, url, size=size)
        else:
            r = paragraph.add_run(token)
            set_run_font(r, size=size, color=color)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        set_run_font(r, size=size, color=color, bold=bold_all or None)


def set_cell_text(cell, text, size=9.5, bold=False, color=None):
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    add_inline(p, text, size=size, color=color, bold_all=bold)


def style_paragraph_common(p, before=0, after=4, line=1.25):
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line


def add_code_block(doc, lines):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.left_indent = Cm(0.35)
    p.paragraph_format.right_indent = Cm(0.2)
    p.paragraph_format.line_spacing = 1.05
    shade_paragraph(p, CODE_BG)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "5")
        b.set(qn("w:color"), "D7DEE6")
        pBdr.append(b)
    pPr.append(pBdr)
    for idx, line in enumerate(lines):
        r = p.add_run(line)
        r.font.name = FONT_CODE
        r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_CN)
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(0x1F, 0x2A, 0x36)
        if idx != len(lines) - 1:
            r.add_break()
    return p


def add_figure(doc, alt, rel_path):
    img_path = (ROOT / rel_path).resolve()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(img_path), width=Cm(15.9))
    # 给图片段落加浅边框，方便黑白打印时仍能区分截图范围
    return p


def add_caption(doc, text):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.keep_together = True
    add_inline(p, text, size=9, color=GRAY)
    return p


def add_table(doc, header, sep, rows):
    cols = len(header)
    table = doc.add_table(rows=1, cols=cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    align = []
    for c in sep:
        c = c.strip()
        if c.startswith(":") and c.endswith(":"):
            align.append(WD_ALIGN_PARAGRAPH.CENTER)
        elif c.endswith(":"):
            align.append(WD_ALIGN_PARAGRAPH.RIGHT)
        else:
            align.append(WD_ALIGN_PARAGRAPH.LEFT)
    for j, h in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        shade_cell(cell, "1F3A5F")
        set_cell_margins(cell)
        set_cell_text(cell, h, size=9.2, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    # 重复表头
    trPr = table.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    for i, row in enumerate(rows):
        cells = table.add_row().cells
        for j in range(cols):
            txt = row[j] if j < len(row) else ""
            cell = cells[j]
            set_cell_margins(cell)
            set_cell_text(cell, txt, size=9.2, color=RGBColor(0x22, 0x22, 0x22))
            cell.paragraphs[0].alignment = align[j] if j < len(align) else WD_ALIGN_PARAGRAPH.LEFT
            if i % 2 == 1:
                shade_cell(cell, LIGHT)
    # 按表格内容给列设置更合适的宽度（A4 正文宽度约 17.3 cm）
    widths = {
        ("项目", "配置"): [3.4, 13.8],
        ("实验要求", "本次实际完成情况"): [6.2, 11.0],
        ("属性", "数据类型", "约束/说明"): [3.2, 3.0, 10.9],
        ("属性", "数据类型", "说明"): [3.2, 3.0, 10.9],
        ("文件", "标签", "起始行（0 起）", "有效记录", "列映射"): [2.7, 2.3, 1.9, 1.5, 8.8],
        ("制片人（producer）", "去重电影数（movie_count）"): [9.0, 6.2],
        ("分级 rated", "电影数 movie_count", "平均时长 avg_duration（分钟，四舍五入到两位）"): [3.0, 3.8, 10.5],
        ("现象", "原因与处理"): [6.2, 11.0],
        ("路径", "内容"): [7.7, 9.4],
    }
    w = widths.get(tuple(header))
    if w and len(w) == cols:
        table.autofit = False
        for row in table.rows:
            for idx, width in enumerate(w):
                row.cells[idx].width = Cm(width)
    # Small result/data tables read better as a unit; avoid leaving one orphan row on the next page.
    if len(rows) <= 10:
        for row in table.rows[:-1]:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_hr(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "1F5C99")
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TuGraph 实验1 · 电影制作关系图谱 · 第 ")
    set_run_font(r, size=8, color=GRAY)
    fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
    r2 = p.add_run(); set_run_font(r2, size=8, color=GRAY)
    r2._r.append(fld_begin); r2._r.append(instr); r2._r.append(fld_end)
    r3 = p.add_run(" 页"); set_run_font(r3, size=8, color=GRAY)


def main():
    md = MD_PATH.read_text(encoding="utf-8")
    lines = md.splitlines()

    doc = Document()
    # 页面：A4，适中页边距
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.75)
    sec.bottom_margin = Cm(1.6)
    sec.left_margin = Cm(1.85)
    sec.right_margin = Cm(1.85)
    sec.header_distance = Cm(0.8)
    sec.footer_distance = Cm(0.8)

    # 全局样式
    normal = doc.styles["Normal"]
    normal.font.name = FONT_EN
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(4)

    for sname, size, color, before, after in [
        ("Heading 1", 20, NAVY, 8, 10),
        ("Heading 2", 15, NAVY, 14, 6),
        ("Heading 3", 12, BLUE, 10, 4),
    ]:
        st = doc.styles[sname]
        st.font.name = FONT_EN
        st._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True

    cap = doc.styles["Caption"]
    cap.font.name = FONT_EN
    cap._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
    cap.font.size = Pt(9)
    cap.font.color.rgb = GRAY

    # 页眉
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rr = hp.add_run("实验报告 · TuGraph 4.5.0 · 公开脱敏版")
    set_run_font(rr, size=8, color=GRAY)
    add_page_number_footer(sec)

    # 读取标题
    title_idx = next(i for i, l in enumerate(lines) if l.startswith("# "))
    title = lines[title_idx][2:].strip()
    doc.core_properties.title = title
    doc.core_properties.subject = "阿里云 ECS 上部署 TuGraph，基于教师提供的电影数据完成建模、导入、CRUD 与聚合查询"
    doc.core_properties.author = "（公开版隐去作者个人信息）"
    doc.core_properties.keywords = "TuGraph, 图数据库, 阿里云, ECS, Cypher, 实验1, 电影制作关系图谱"

    # 封面：标题、副标题、信息与安全说明
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("实验1 实验报告")
    set_run_font(r, size=16, bold=True, color=BLUE)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("图数据库 TuGraph 基础实验")
    set_run_font(r, size=26, bold=True, color=NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("—— 基于阿里云 ECS 的电影制作关系图谱")
    set_run_font(r, size=13, color=GRAY)
    add_hr(doc)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(24)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TuGraph 4.5.0　｜　阿里云 ECS　｜　Ubuntu 22.04　｜　Docker")
    set_run_font(r, size=11, bold=True, color=BLUE)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("图项目：movie_graph　｜　公开脱敏版")
    set_run_font(r, size=11, color=GRAY)

    # 从 README 抽取顶部引用块作为封面说明
    quote_lines = []
    i = title_idx + 1
    while i < len(lines) and not lines[i].startswith("## "):
        if lines[i].startswith("> "):
            quote_lines.append(lines[i][2:].strip())
        elif lines[i].strip() == "" and quote_lines:
            quote_lines.append("")
        i += 1
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(34)
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.right_indent = Cm(0.4)
    p.paragraph_format.line_spacing = 1.35
    shade_paragraph(p, "F1F5FA")
    for k, line in enumerate([q for q in quote_lines if q]):
        if k:
            p.add_run().add_break()
        # 封面引用中的 Markdown 链接/粗体用简化渲染
        add_inline(p, line.replace("`movie_graph`", "movie_graph"), size=10.5, color=RGBColor(0x2D, 0x3B, 0x4A))
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(40)
    r = p.add_run("2026 年 12 月 25 日")
    set_run_font(r, size=11, color=GRAY)

    # 目录页（手工章节目录；正文从新页开始）
    doc.add_page_break()
    h = doc.add_heading("目录", level=1)
    toc = [
        "1. 实验目的与总体结果",
        "2. 实验环境与 TuGraph 部署",
        "3. 图模型设计与数据导入",
        "4. 增删改查（CRUD）",
        "5. 自设计聚合查询",
        "6. 问题、总结与复现材料",
    ]
    for t in toc:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(t)
        set_run_font(r, size=12, bold=True, color=NAVY)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.left_indent = Cm(0.4)
    r = p.add_run("阅读提示：报告共 21 幅截图，来自本次在阿里云 ECS 的 TuGraph 4.5.0 中实际执行的结果；云账号、实例 ID、主机名、IP、云盘 ID 等关键信息已作裁剪或色块遮挡，口令和密钥未进入仓库。")
    set_run_font(r, size=10, color=GRAY)

    # 正文：跳过 README 顶部内容，直到 "## 1."
    start = next(i for i, l in enumerate(lines) if l.startswith("## 1."))
    series = lines[start:]
    i = 0
    first_h2 = True
    while i < len(series):
        raw = series[i]
        line = raw.strip()
        if not line:
            i += 1
            continue
        if line.startswith("```"):
            i += 1
            buf = []
            while i < len(series) and not series[i].strip().startswith("```"):
                buf.append(series[i].rstrip())
                i += 1
            i += 1
            add_code_block(doc, buf)
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", line)
        if m:
            add_figure(doc, m.group(1), m.group(2))
            i += 1
            continue
        if line.startswith("### "):
            level, txt = 3, line[4:].strip()
            h3 = doc.add_heading("", level=level)
            add_inline(h3, txt, size=12, color=BLUE, bold_all=True)
            i += 1
            continue
        if line.startswith("## "):
            txt = line[3:].strip()
            h = doc.add_heading("", level=2)
            add_inline(h, txt, size=15, color=NAVY, bold_all=True)
            # 正文连续排版，避免截图后的章节强行换页留下大片空白。
            first_h2 = False
            i += 1
            continue
        if line == "---":
            # README 中的分隔线在 Word 中省略（标题样式已足够区分）
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(series) and re.match(r"^\|\s*:?-+", series[i + 1].strip()):
            def split_row(s):
                return [c.strip() for c in s.strip().strip("|").split("|")]
            header = split_row(line)
            sep = split_row(series[i + 1])
            i += 2
            rows = []
            while i < len(series) and series[i].strip().startswith("|"):
                rows.append(split_row(series[i]))
                i += 1
            add_table(doc, header, sep, rows)
            continue
        if line.startswith(">"):
            # 连续引用合并为一段（图注、说明框）
            buf = []
            while i < len(series) and series[i].strip().startswith(">"):
                s = series[i].strip()[1:].strip()
                if s:
                    buf.append(s)
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.25)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.2
            add_inline(p, " ".join(buf), size=9.2, color=GRAY)
            continue
        if line.startswith("- "):
            # Markdown bullet
            p = doc.add_paragraph(style="List Bullet")
            style_paragraph_common(p, before=0, after=4, line=1.23)
            add_inline(p, line[2:].strip(), size=10.5)
            i += 1
            continue
        mnum = re.match(r"^(\d+)\.\s+(.*)$", line)
        if mnum:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.55)
            p.paragraph_format.first_line_indent = Cm(-0.55)
            style_paragraph_common(p, before=0, after=4, line=1.25)
            add_inline(p, line, size=10.5)
            i += 1
            continue
        # 普通段落：合并直到空行/块级元素
        buf = [line]
        i += 1
        while i < len(series):
            nxt = series[i].strip()
            if not nxt or nxt.startswith(("#", "```", "![", "|", ">", "- ", "---")) or re.match(r"^\d+\.\s", nxt):
                break
            buf.append(nxt)
            i += 1
        p = doc.add_paragraph()
        style_paragraph_common(p, before=0, after=5, line=1.3)
        add_inline(p, "".join(buf), size=10.5)
        joined = "".join(buf)
        if joined.endswith(("：", ":")) or (joined.startswith("**") and joined.endswith("**")):
            # 冒号段落后接表格/图片时，避免提示语孤零零留在页尾
            p.paragraph_format.keep_with_next = True

    doc.save(str(OUT_PATH))
    print("saved", OUT_PATH, OUT_PATH.stat().st_size)


if __name__ == "__main__":
    main()
