# -*- coding: utf-8 -*-
"""核验独立样册。基础检查只需 Python 3.9+，PDF 检查需要 PyMuPDF。"""
import argparse
import csv
import io
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

# 只读检查不应在模板目录生成 __pycache__。
sys.dont_write_bytecode = True
from catalog import build_catalog

root = Path(__file__).resolve().parents[1]
index_dir = root / "index"
arg = argparse.ArgumentParser(description=__doc__)
mode = arg.add_mutually_exclusive_group()
mode.add_argument("--index", action="store_true", help="通过检查后重建 index 下的图表定位、图形目录、配色速查及旧版编号对照")
mode.add_argument("--check-index", action="store_true", help="只读核对 index 下四份索引是否与本次编译结果同步")
arg.add_argument("--job", default="中文学位论文通用绘图模板", help="编译产物的文件名主干")
arg.add_argument("--min-ppi", type=float, default=300, help="位图建议最低有效分辨率")
opt = arg.parse_args()
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

errors, notes = [], []
def require(test, msg):
    if not test:
        errors.append(msg)

def read(p):
    return p.read_text(encoding="utf-8-sig", errors="replace")

def end():
    for msg in notes:
        print("提示  " + msg)
    for msg in errors:
        print("错误  " + msg)
    print("检查结束，发现 %d 项错误，%d 项提示。" % (len(errors), len(notes)))
    raise SystemExit(int(bool(errors)))

files = {}
locations = defaultdict(list)
def scan(p):
    if p in files:
        return
    if not p.is_file():
        errors.append("工程文件不存在  " + str(p))
        return
    source = read(p)
    files[p] = source
    start = None
    for i, raw in enumerate(source.splitlines(), 1):
        line = re.split(r"(?<!\\)%", raw)[0]
        for file in re.findall(r"\\input\{([^}]+)\}", line):
            if "\\" not in file and "#" not in file:
                scan(root / (file if Path(file).suffix else file + ".tex"))
        if re.search(r"\\begin\{(?:figure|table)\}", line):
            start = i
        for lab in re.findall(r"\\(?:begin\{tplfigure\}|label)\{([^}]+)\}", line):
            if "#" not in lab and "\\" not in lab:
                locations[lab].append((p.relative_to(root).as_posix(), start or i))
        if re.search(r"\\end\{(?:figure|table)\}", line):
            start = None
        for img in re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}", line):
            if "\\" not in img and "#" not in img:
                require((root / img).is_file(), "图片缺失  " + img)

scan(root / "绘图模板.tex")
for f in ("bithesis.cls", "styles/bilingual.tex", "styles/plot-panels.tex",
          "assets/niulai-views.png", "assets/lab.png", "latexmkrc"):
    require((root / f).is_file(), "必要文件缺失  " + f)
for key, hits in locations.items():
    require(len(hits) == 1, "重复标签  %s %s" % (key, hits))
print("已读取 %d 个 TeX 文件，发现 %d 个源标签。" % (len(files), len(locations)))

# 检查色号和声明，避免误删某个色值而造成后续角色全部错位。
slot_ids = "ABCDEFGHIJ"
palettes = {}
for code, name, data in re.findall(r"\\tplDeclare\{([A-Z])\}\{([^{}]+)\}\{([A-Fa-f0-9,]+)\}",
                                    files.get(root / "styles/palettes.tex", "")):
    colors = data.upper().split(",")
    require(code not in palettes, "方案重复  " + code)
    require(len(colors)==12 and len(set(colors))==12 and
            all(re.fullmatch(r"[0-9A-F]{6}", c) for c in colors), "请核对十二色值  " + code)
    palettes[code] = (name, colors)
require("".join(palettes) == slot_ids, "方案声明应从 A 排到 J")
if len(palettes) == 10:
    print("已核对 10 套方案，每套 12 个色号。")
def newest(ext):
    paths = [dir_ / (opt.job + ext) for dir_ in (root / "out", root)]
    return max((p for p in paths if p.exists()), key=lambda p: p.stat().st_mtime, default=None)

log, aux, pdf = [newest(ext) for ext in (".log", ".aux", ".pdf")]
if not (log and aux and pdf):
    errors.append("找不到完整的 log、aux 和 PDF。请先在工程根目录编译到引用稳定。")
    end()
print("核对日志  " + log.relative_to(root).as_posix())
if any(p.stat().st_mtime > pdf.stat().st_mtime + 2 for p in files):
    notes.append("源文件比 PDF 新，建议重新编译。")
log_text = read(log)
require("Output written on" in log_text, "编译未完成")
for line in log_text.splitlines():
    if re.search(r"^! |Overfull \\[hv]box|Missing character:|undefined references|multiply defined|multiply-defined|LaTeX Warning: .*undefined|Rerun to get cross-references|Label\(s\) may have changed|Panel exceeds linewidth|Float too large|Fatal error", line):
        errors.append(line.strip())
    if "Underfull " in line or "Font shape" in line or ("substituted" in line and "xcolor Info" not in line):
        notes.append(line.strip())

# 封面占一页，前置目录与快速索引另用罗马数字。正文页码从 1 重新起算。
# 物理页从 1 起算，不能直接把 \pageref 的印刷页码传给 PDF 阅读器。
def roman_page(value):
    value = value.upper()
    if not value or not re.fullmatch(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", value):
        return None
    digits = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)
    return sum(-digits[a] if digits[a] < digits[b] else digits[a]
               for a, b in zip(value, value[1:] + "I"))

aux_text = read(aux)
front = re.findall(r"^\\newlabel\{tpl:front-end\}\{\{[^\n]*?\}\{([ivxlcdmIVXLCDM]+)\}\{", aux_text, re.M)
has_front = "tpl:front-end" in locations or r"\newlabel{tpl:front-end}" in aux_text
offset = 0
if has_front:
    front_count = roman_page(front[0]) if len(front) == 1 else None
    require(front_count is not None, "未读到唯一的快速索引罗马页码 tpl:front-end，请重新编译。")
    cover_src = files.get(root / "parts/front/cover.tex", "")
    def cover_field(name):
        match = re.search(r"(?m)^\s*\\newcommand\s*\{\s*\\TplBook" + name + r"\s*\}\s*\{([^{}]*)\}", cover_src)
        value = match[1].strip() if match else ""
        require(bool(value), r"请在 parts/front/cover.tex 中设置 \TplBook" + name)
        return value
    cover_author = re.sub(r"\s+", "", cover_field("Author"))
    cover_title = cover_field("Title")
    github, email = cover_field("GitHub"), cover_field("Email")
    if front_count:
        offset = 1 + front_count
        print("前置部分为封面 1 页、目录和快速索引 %d 页，正文第 1 页对应 PDF 第 %d 页。" %
              (front_count, offset + 1))

def physical(printed):
    return int(printed) + offset

# 通过 hyperref 的目标类型区分图、表、章。一组续图只对首幅计数。
labels, records, chapter_pages = {}, [], {}
first_anchor = None
for line in aux_text.splitlines():
    m = re.match(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}\{([^}]*)\}\{(.*)\}\{(figure\.caption|table\.caption|chapter)\.(\d+)\}\{.*\}\}", line)
    if not m:
        continue
    key, num, page, title, kind, seq = m.groups()
    if key == "tpl:front-end":
        continue
    require(key not in labels, "aux 重复标签  " + key)
    labels[key] = (num, page)
    if not page.isdigit():
        errors.append("正文标签的印刷页码不是阿拉伯数字  " + key)
        continue
    if kind == "chapter":
        if num.isdigit():
            chapter_pages[int(num)] = int(page)
        if key == "chap:plot_template":
            first_anchor = "chapter." + seq
        continue
    kind = "图" if kind.startswith("figure") else "表"
    require(key in locations, "无法定位图表源文件  " + key)
    path, pos = locations.get(key, [("?", 0)])[0]
    records.append((kind, num, page, title, path, pos, key))
chapters = list(chapter_pages.values())
require(bool(chapters) and bool(records), "未解析出章或图表，请确认工程启用了 hyperref。")
require(list(chapter_pages) == list(range(1, 13)), "全书应按顺序包含第 1 至 12 章")
require(first_anchor and labels["chap:plot_template"][0] == "1", "缺少第 1 章锚点 chap:plot_template")
if has_front:
    require(chapter_pages.get(1) == 1, "正文第 1 章的印刷页码应从 1 开始")
elif chapter_pages.get(1) == 1:
    errors.append("正文从第 1 页起算，但缺少快速索引页末的 tpl:front-end，无法定位前置页。")
else:
    notes.append("使用旧版连续页码，快速索引为第 1 页。")
gallery = {}
for code in slot_ids:
    for group in ("diagrams", "data"):
        require("gal:"+group+":"+code in labels, "对照组图缺失  " + code+" "+group)
    first = labels.get("gal:diagrams:"+code, (None, ""))[1]
    second = labels.get("gal:data:"+code, (None, ""))[1]
    if first.isdigit() and second.isdigit():
        gallery[code] = (physical(first), physical(second))
        require(int(second) == int(first) + 1, "方案 %s 两页未相邻" % code)
require(len({a for a, b in gallery.values()}) == 10, "十套对照方案应有 10 个不同的首页")
counts = defaultdict(int)
for kind, num, page, title, path, pos, key in records:
    m = re.fullmatch(r"([0-9]+)[.\-]([0-9]+)", num)
    if not m:
        notes.append("自定义编号需人工检查  " + num)
        continue
    chap, n = map(int, m.groups())
    counts[(kind, chap)] += 1
    require(n == counts[(kind, chap)], kind + num + " 编号跳号或重复")
    require(bool(title) and r"\tplZH" not in title, kind + num + " 题名未写入辅助文件")
print("核对到 %d 章、%d 个图号、%d 张表。" % (len(chapters), sum(r[0] == "图" for r in records), sum(r[0] == "表" for r in records)))

try:
    import fitz
except ImportError:
    notes.append("未安装 PyMuPDF，已跳过 PDF 页面、图像分辨率和索引跳转检查。")
else:
    doc = fitz.open(pdf)
    # 校验 aux 页数与 PDF 命名目标。旧版 PyMuPDF 没有 resolve_names，仍可按前置页标签定位。
    total = re.search(r"\\gdef\s*\\@abspage@last\{(\d+)\}", aux_text)
    if total:
        require(len(doc) == int(total[1]), "PDF 总页数与 aux 不符，请检查编译产物是否为同一版。")
    anchors = doc.resolve_names() if hasattr(doc, "resolve_names") else {}
    if first_anchor in anchors and 1 in chapter_pages:
        pdf_first = anchors[first_anchor]["page"] + 1
        require(pdf_first == physical(chapter_pages[1]),
                "第 1 章实际位于 PDF 第 %d 页，与前置页标签计算结果不符。" % pdf_first)
    guide_page = offset if has_front else 1
    if not 1 <= guide_page <= len(doc):
        errors.append("快速索引页超出 PDF 范围，请检查 tpl:front-end 和正文起始页。")
        doc.close()
        end()
    dest = {link["page"] + 1 for link in doc[guide_page-1].get_links()
            if isinstance(link.get("page"), int) and link["page"] >= 0}
    chapter_targets = {physical(pg) for pg in chapters}
    require(len(chapter_targets) == 12 and chapter_targets <= dest,
            "快速索引跳转未覆盖所有章，缺失 PDF 页 " + str(sorted(chapter_targets - dest)))
    landscape, pixel, page_text = [], [], {}
    for i, page in enumerate(doc, 1):
        text = page.get_text()
        page_text[i] = re.sub(r"\s+", "", text)
        require("??" not in text, "第 %d 页存在问号引用" % i)
        if len(text.strip()) < 26 and not page.get_images() and not page.get_drawings():
            errors.append("第 %d 页疑似空白" % i)
        if page.rect.width > page.rect.height:
            landscape.append(i)
        for im in page.get_image_info():
            a, b, c, d, _, _ = im["transform"]
            if math.hypot(a, b) and math.hypot(c, d):
                density = min(im["width"]*72/math.hypot(a, b), im["height"]*72/math.hypot(c, d))
                pixel.append(density)
                if density < opt.min_ppi - 0.5:
                    notes.append("第 %d 页位图仅 %.1f ppi" % (i, density))
    if has_front and cover_author:
        require(cover_title == doc.metadata.get("title") and re.sub(r"\s+", "", cover_title) in page_text[1],
                "PDF 标题或封面书名不一致。")
        urls = {item.get("uri") for item in doc[0].get_links()}
        for dest_url, visible in [(github, github), ("mailto:" + email, email)]:
            require(dest_url in urls and visible in page_text[1], "封面联系信息或链接不一致  " + visible)
        require(cover_author == re.sub(r"\s+", "", doc.metadata.get("author") or ""), "PDF 属性与封面署名不一致。")
        require(guide_page in [link.get("page", -1) + 1 for link in doc[0].get_links() if isinstance(link.get("page"), int)],
                "封面书名未指向快速索引。")
        toc_targets = {link["page"] + 1 for i in range(1, guide_page - 1) for link in doc[i].get_links()
                       if isinstance(link.get("page"), int) and link["page"] >= 0}
        require(chapter_targets | {guide_page} <= toc_targets, "目录未覆盖快速索引及全部章首页。")
        require(cover_author in page_text[1], r"PDF 封面作者与 parts/front/cover.tex 的 \TplBookAuthor 不符。")
    for kind, num, page, *_ in records:
        where = physical(page)
        require(kind + num in page_text.get(where, ""),
                "成稿页码与编号不符  %s%s PDF 第 %d 页，正文第 %s 页" % (kind, num, where, page))
    targets = set()
    for code, (name, colors) in palettes.items():
        if code not in gallery:
            continue
        first, second = gallery[code]
        targets.add(first)
        for where in (first, second):
            require(name in page_text.get(where,""), "方案 %s 与第 %s 页标题不一致" % (code,where))
        for color in colors:
            require(color in page_text.get(first, "").upper(), "色卡缺失  %s %s" % (code,color))
    require(targets <= dest, "请检查快速索引 A 至 J 的配色跳转，缺失 PDF 页 " + str(sorted(targets - dest)))
    print("PDF 共 %d 页，横向页 %s。快速索引位于 PDF 第 %d 页，链接覆盖 %d 个章首页和 %d 个配色样例。" %
          (len(doc), landscape, guide_page, len(dest.intersection(chapter_targets)), len(dest.intersection(targets))))
    if pixel:
        print("位图最低有效分辨率 %.1f ppi。" % min(pixel))
    doc.close()


def csv_bytes(rows):
    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def legacy_csv():
    """上一版的编号、题名与标签是历史输入，其余各列由标签关联当前样册。"""
    current = {row[-1]: row for row in records}
    rows = [["原编号", "现编号", "现 PDF 物理页", "现正文印刷页", "原题名", "现题名", "标签", "源文件与行号"]]
    seen = set()
    with (index_dir / "旧版编号对照.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if not {"原编号", "原题名", "标签"}.issubset(reader.fieldnames or []):
            raise ValueError("旧版编号对照.csv 缺少原编号、原题名或标签，无法恢复历史映射。")
        for row in reader:
            key, old_num, old_title = row["标签"], row["原编号"], row["原题名"]
            if not (key and old_num and old_title) or key in seen or key not in current:
                raise ValueError(f"旧版编号对照.csv 第 {reader.line_num} 行历史信息不全、标签重复或不存在  {key}")
            seen.add(key)
            kind, num, page, title, path, pos, _ = current[key]
            rows.append([old_num, f"{kind} {num}", physical(page), page,
                         old_title, title, key, f"{path}#L{pos}"])
    if len(seen) != 97:
        raise ValueError(f"旧版编号对照.csv 应有 97 条历史记录，实际 {len(seen)} 条。")
    return csv_bytes(rows)


def render_indexes(catalog):
    lines = [
        "# 图表定位", "",
        "PDF 物理页从封面起算，正文印刷页对应页脚。点击图形源码可直接编辑图形，"
        "点击章节源码可定位图题、标签或表格。续图沿用首幅的图号。", "",
        "| 图表 | PDF 物理页 | 正文印刷页 | 题名 | 图形源码 | 章节源码与行号 | 标签 |",
        "|---|---:|---:|---|---|---|---|",
    ]
    for kind, num, page, title, path, pos, key in records:
        body = "、".join(f"[{p}](../{p})" for p in catalog[key]["files"]) if kind == "图" else "—"
        source = f"[{path} 第 {pos} 行](../{path}#L{pos})"
        title = title.replace("|", r"\|")
        lines.append(f"| {kind} {num} | {physical(page)} | {page} | {title} | {body} | {source} | {key} |")
    colors = [["方案", "名称"] + [f"C{i:02d}" for i in range(1, 13)]
              + ["对照首页（PDF 物理页）", "对照首页（正文印刷页）"]]
    for code, (name, swatches) in palettes.items():
        first = gallery[code][0]
        colors.append([code, name] + ["#" + c for c in swatches] + [first, first - offset])
    return {
        "figures.json": (json.dumps(catalog, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        "图表定位.md": ("\n".join(lines) + "\n").encode("utf-8"),
        "配色速查.csv": csv_bytes(colors),
        "旧版编号对照.csv": legacy_csv(),
    }


def update_indexes(outputs):
    # 先在同一文件系统内完成四份文件的写入。若某个目标被锁定，回滚已替换的文件。
    with TemporaryDirectory(dir=index_dir) as work:
        stage = Path(work)
        replaced = []
        for name, data in outputs.items():
            (stage / name).write_bytes(data)
            dest = index_dir / name
            if dest.exists():
                (stage / (name + ".old")).write_bytes(dest.read_bytes())
        try:
            for name in outputs:
                (stage / name).replace(index_dir / name)
                replaced.append(name)
        except OSError:
            for name in reversed(replaced):
                backup = stage / (name + ".old")
                if backup.exists():
                    backup.replace(index_dir / name)
                else:
                    (index_dir / name).unlink()
            raise


if not errors:
    try:
        catalog = build_catalog(root, records, offset)
        if set(catalog) != {r[-1] for r in records if r[0] == "图"}:
            raise ValueError("图形目录与样册图标签不一致。")
        print(f"已核对 {len(catalog)} 个图号对应的图形源码。")
        if opt.index:
            update_indexes(render_indexes(catalog))
            print("已更新 index 下的 figures.json、图表定位.md、配色速查.csv、旧版编号对照.csv。")
        elif opt.check_index:
            for name, expected in render_indexes(catalog).items():
                path = index_dir / name
                require(path.is_file() and path.read_bytes().replace(b"\r\n", b"\n") == expected.replace(b"\r\n", b"\n"),
                        f"index/{name} 缺失或过期，请核对编译结果后用 --index 重建。")
            if not errors:
                print("四份索引与本次编译结果一致。")
    except (ValueError, OSError, csv.Error) as exc:
        errors.append(f"图形目录或索引处理失败  {exc}")
end()
