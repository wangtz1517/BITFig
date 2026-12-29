"""BITFig · 用 MATLAB、Python 或 TikZ 绘制数据曲线，按图号导出 TikZ 示例或整本样册。"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL / "assets" / "template"
BOOK = "中文学位论文通用绘图模板"
PALETTES = "ABCDEFGHIJ"
# 图题没有明说图型时，补充学术绘图中常用的搜索词。
TERMS = {
    "fig:pt_stats": "箱线图 箱须图 雷达图 boxplot radar",
    "fig:pt_arch": "研究思路图 技术路线图",
    "fig:pt_control": "控制框图 反馈回路 block diagram",
    "pr:iteration": "流程图 flowchart", "pr:lanes": "泳道图",
    "fig:pt_parts": "组成图 部件标注 装置标注 机械结构图 引线 指示线 侧边引线 三视图",
    "cmp:groups": "分组柱状图 条形图", "cmp:stack": "堆叠柱状图",
    "cmp:share": "饼图 环形图", "cmp:bubble": "气泡图 棒棒糖图",
    "cmp:fit": "回归 拟合 散点图", "ds:km": "生存分析 Kaplan-Meier",
    "ds:error": "误差棒 误差线", "ds:agree": "Bland-Altman",
    "cv:fft": "频谱图 FFT", "cv:zoom": "曲线图 局部放大图",
    "nw:gantt": "甘特图 Gantt", "nw:sankey": "桑基图 Sankey",
    "nw:sem": "结构方程模型", "nw:causal": "因果图 DAG",
    "space:polar": "玫瑰图 极坐标图", "space:map": "地图",
    "pl:roi": "显微图 比例尺", "pl:land": "横版 整页 连续帧",
}


def lookup(items, query):
    token = query.strip().casefold()
    number = re.sub(r"^图\s*", "", token).replace("-", ".")
    for key, item in items.items():
        if token == key.casefold() or number == item["number"].replace("-", "."):
            return [(key, item)]
    matches = []
    for key, item in items.items():
        texts = [key, item["title"], item["section"], item["source"], TERMS.get(key, "")]
        if item["source"].endswith("/matrix.tex"):
            texts.append("热力图 热图 heatmap")
        if item["source"].endswith("/signals.tex"):
            texts.append("曲线图 时序图")
        haystack = " ".join(texts).casefold()
        if all(word in haystack for word in token.split()):
            matches.append((key, item))
    return matches


def describe(matches):
    for key, item in matches:
        print(f"{item['number']:6} {key:21} {item['palette']}  "
              f"PDF {item['page']:2}  {item['title']}  {item['files'][0]}")


def source(name):
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"模板文件缺失或路径无效  {name}")
    return path


def export_figure(dest, key, item, palette):
    # 保留实际用到的图形资源。图形入口单独命名，后续可直接编辑。
    required = set(item["resources"])
    required.update("styles/" + s + ".tex" for s in
                    ("standalone", "libraries", "profile", "base", "layout", "palettes"))
    if any(name.startswith("assets/") for name in required):
        required.add("assets/图版素材说明.txt")
    files = item["files"]
    rename = {name: ("figure.tex" if i == 0 else f"figure-{i+1}.tex")
              for i, name in enumerate(files)}
    srcs = {name: source(name) for name in required}
    dest.mkdir(parents=True, exist_ok=False)
    for name, src in srcs.items():
        target = dest / rename.get(name, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
    lines = [
        "% !TeX program = xelatex",
        f"% BITFig 样图 {item['number']}  {key}  {item['title']}",
        "% 数据和图像仅用于演示。图题与图号由论文管理。每个面板输出一页。",
        r"\input{styles/standalone.tex}",
        r"\begin{document}",
    ]
    for name in files:
        lines.append(r"\begin{bitfigpanel}{%s}{%s}" % (item["width_mm"], palette or item["palette"]))
        for module in item["setup"] + [rename[name]]:
            lines.append(r"  \input{" + module + "}")
        lines.append(r"\end{bitfigpanel}")
    lines.append(r"\end{document}")
    (dest / "main.tex").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"入口 {dest / 'main.tex'}\n图形 {', '.join(rename.values())}")
    if item["setup"]:
        print("共用代码 " + ", ".join(item["setup"]))
    if key == "fig:pt_parts":
        print("牛来三视图仅作标注示例，对外发布前请核实素材权限或换图。")


def export_book(dest, palette, bilingual):
    # 保留索引作检索起点。自定义样册重新编译，避免旧 PDF 与新源码混淆。
    shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns(
        "out", "__pycache__", "*.synctex.gz", "*.log", "*.aux", "*.xdv", BOOK + ".pdf"))
    if palette:
        profile = dest / "styles/profile.tex"
        text = profile.read_text(encoding="utf8")
        new, count = re.subn(r"\\newcommand\{\\TplSeries\}\{[A-J]?\}",
                             lambda _: r"\newcommand{\TplSeries}{" + palette + "}", text)
        if count != 1:
            raise ValueError("请检查 styles/profile.tex 的 TplSeries 定义。")
        profile.write_text(new, encoding="utf8")
    if bilingual:
        main = dest / "绘图模板.tex"
        text = main.read_text(encoding="utf8")
        marker = r"\input{styles/bilingual.tex}"
        main.write_text(text.replace("% " + marker, marker), encoding="utf8")
    print(f"样册工程 {dest / '绘图模板.tex'}\n编译后运行 python tools/check.py --index 更新页码。")


def compile_project(dest, book):
    program = "latexmk" if book else "xelatex"
    engine = shutil.which(program)
    if engine is None:
        raise ValueError(f"未找到 {program}，已保留可编辑的工程。")
    out = dest / "out"
    out.mkdir(exist_ok=True)
    job = BOOK if book else "main"
    args = ["-interaction=nonstopmode", "-halt-on-error"]
    if book:
        args += ["-jobname=" + BOOK, "绘图模板.tex"]
    else:
        args += ["-no-shell-escape", "-output-directory=out", "main.tex"]
    transcript = out / "build.txt"
    with transcript.open("wb") as log:
        proc = subprocess.run([engine, *args], cwd=dest, stdout=log, stderr=subprocess.STDOUT)
    log = out / (job + ".log")
    pdf = out / (job + ".pdf")
    if proc.returncode or not pdf.is_file() or not log.is_file():
        raise ValueError(f"编译失败，请查看 {transcript} 和 TeX 日志。")
    warnings = re.findall(r"^.*(?:Overfull |Missing character:|Panel exceeds linewidth|undefined references).*$",
                          log.read_text(encoding="utf8", errors="replace"), re.M)
    if warnings:
        raise ValueError("需检查图形内容或边界\n" + "\n".join(warnings[:8]))
    if book:
        subprocess.run([sys.executable, "-X", "utf8", "tools/check.py", "--index"], cwd=dest, check=True)
    else:
        shutil.copyfile(pdf, dest / "main.pdf")
    print("成图 " + str(dest / (job + ".pdf")))


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "backends"))
    import plot
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plot.options(sub.add_parser("plot", help="从绘图数据 CSV 创建曲线图工程，默认 TikZ，可选 MATLAB 或 Python"))
    listing = sub.add_parser("list", help="按关键词、图号或标签查找")
    listing.add_argument("query", nargs="?", default="")
    new = sub.add_parser("new", help="导出单图工程")
    new.add_argument("query", help="图号、标签或能唯一匹配的搜索词")
    book = sub.add_parser("book", help="导出可独立编译的完整样册")
    book.add_argument("--bilingual", action="store_true", help="双语总图题与短横线编号")
    for command in (new, book):
        command.add_argument("dest", type=Path, help="要创建的新目录，不覆盖已有目录")
        command.add_argument("--palette", type=str.upper, choices=list(PALETTES))
        command.add_argument("--build", action="store_true", help="生成后编译、检查日志")
    args = parser.parse_args()
    try:
        if args.command == "plot":
            if args.dest.expanduser().resolve().is_relative_to(SKILL):
                parser.error("请选择 skill 外尚不存在的新目录。")
            plot.create(args)
            return
        if args.command != "book":
            items = json.loads(source("index/figures.json").read_text(encoding="utf8"))
            matches = lookup(items, args.query)
            if not matches:
                parser.error("没有找到匹配的图，请用 list 查看可用编号。")
            if args.command == "list" or len(matches) != 1:
                describe(matches)
                if args.command == "list":
                    return
                parser.error("匹配多幅图，请改用上面列出的编号或标签。")
        dest = args.dest.expanduser().resolve()
        if dest.exists() or dest.is_relative_to(SKILL):
            parser.error("请选择 skill 外尚不存在的新目录。")
        if args.command == "book":
            export_book(dest, args.palette, args.bilingual)
        else:
            export_figure(dest, *matches[0], args.palette)
        if args.build:
            compile_project(dest, args.command == "book")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"BITFig 提示  {exc}\n")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    main()
