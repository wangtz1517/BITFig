"""每张子图各生成一份独立 TikZ 源码。子图编号和题名由论文编排。"""
import argparse
import csv
import shutil
import subprocess
import json
import math
from pathlib import Path

NAMES = "one two three four five six seven eight".split()
ESCAPE = {char: "\\" + char for char in "#$%&_{}"}
ESCAPE.update({"\\": r"\textbackslash{}", "^": r"\textasciicircum{}",
               "~": r"\textasciitilde{}", "\n": " ", "\r": " "})


def literal(text):
    return "".join(ESCAPE.get(c, c) for c in str(text))


def mm(n):
    return f"{n:.6f}".rstrip("0").rstrip(".")


def project(root):
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    style = json.loads((root / "style.json").read_text(encoding="utf-8-sig"))
    width, height, gap = map(float, (cfg["width_mm"], cfg["height_mm"], style["gap_mm"]))
    cols, rows = int(cfg["cols"]), int(cfg["rows"])
    names, titles = cfg["series"], cfg["titles"]
    k, n = len(names), len(titles)
    if (not 1 <= k <= 8 or not 1 <= n <= 26 or cols < 1 or rows != math.ceil(n / cols)
            or cfg["palette"] not in list("ABCDEFGHIJ")):
        raise ValueError("请检查配色、子图数量、行列及系列数。")
    with (root / "data.csv").open(encoding="utf-8-sig", newline="") as f:
        data = csv.reader(f)
        header = next(data, [])
        points = [list(map(float, row)) for row in data if row]
    if len(header) != 1 + n * k or len(points) < 2 or any(len(row) != len(header) for row in points):
        raise ValueError("CSV 需要表头、公共 x 列和每个子图的各系列，至少两行数据。")
    xt, yt = ([float(x) for x in cfg[name]] for name in ("xticks", "yticks"))
    for ticks in (xt, yt):
        if (len(ticks) < 2 or not all(map(math.isfinite, ticks))
                or not all(a < b for a, b in zip(ticks, ticks[1:]))):
            raise ValueError("每个轴至少要有两个严格递增的有限刻度。")
    cell = (width - (cols - 1) * gap) / cols
    total = height + 14
    if not all(math.isfinite(v) and 0 < v for v in (cell, height, total)):
        raise ValueError("请检查图幅和轴框尺寸。")
    for key in ("y_label_gap_mm", "y_tick_gap_mm"):
        if not math.isfinite(style[key]) or style[key] < 0:
            raise ValueError(f"{key} 应为非负的毫米数。")

    def scale(value, ticks, length):
        if not ticks[0] <= value <= ticks[-1]:
            raise ValueError(f"{value} 超出刻度范围，请检查非有限值或增大轴限。")
        return mm((value - ticks[0]) / (ticks[-1] - ticks[0]) * length)

    def canvas(w, h, setup=()):
        return [
            "% !TeX program = xelatex",
            "% 从项目根目录编译，修改数据后再运行生成脚本会重写本文件。",
            r"\input{styles/standalone.tex}",
            r"\standaloneconfig{border=0pt}",
            *([r"\input{styles/axis-layout.tex}"] if setup else []),
            r"\begin{document}",
            r"\begin{bitfigpanel}{%s}{%s}" % (mm(w), cfg["palette"]),
            *setup,
            r"\begin{tikzpicture}[pt canvas]",
            r"\path[use as bounding box] (0,0) rectangle (%s,%s);" % (mm(w), mm(h)),
        ]

    def save(stem, lines):
        lines += [r"\end{tikzpicture}", r"\end{bitfigpanel}", r"\end{document}"]
        (root / "tikz" / (stem + ".tex")).write_text("\n".join(lines) + "\n", encoding="utf8")

    # 在 TikZ 画布外测量字体。每个刻度只定义一次，修改后重新编译也会重排。
    setup = [
        r"\renewcommand{\ptNameGap}{%s}" % mm(style["y_label_gap_mm"]),
        r"\renewcommand{\ptTickGap}{%s}" % mm(style["y_tick_gap_mm"]),
        r"\renewcommand{\ptAxisWidth}{%s}" % mm(style["axis_width"]),
        r"\def\BITFigTickLength{%sbp}" % mm(style["tick_length"]),
        r"\newcommand{\BITFigYTicks}[1]{%",
    ]
    for y in yt:
        setup.append("  #1{%s}{%s}%%" % (scale(y, yt, height), f"{y:.13g}".replace("-", "−")))
    setup.extend(["}", r"\BITFigLayout{%s}" % literal(cfg["ylabel"])])
    for idx in range(n):
        lines = canvas(cell, total, setup)
        lines.extend([
            r"\node[rotate=90,anchor=north] at (.9,%s) {\usebox{\BITFigYLabel}};" % mm(11+height/2),
            r"\begin{scope}[shift={(\BITFigLeft,11mm)},x=\BITFigWidth]",
            r"\node[font=\ptAxisLabel] at (.5,-8.2) {%s};" % literal(cfg["xlabel"]),
            r"\draw[pt axis] (0,0) rectangle (1,%s);" % mm(height),
        ])
        for x in xt:
            lines.append(r"\draw[pt axis] (%s,0) node[below=1mm,font=\ptTick] {%s}--++(0,\BITFigTickLength);"
                         % (scale(x, xt, 1), f"{x:.13g}".replace("-", "−")))
        lines.append(r"\BITFigYTicks{\BITFigDrawTick}")
        lines.append(r"\clip (0,0) rectangle (1,%s);" % mm(height))
        for j in range(k):
            lines.append(r"\draw[pt %s] plot coordinates {" % NAMES[j])
            for p in points:
                lines.append("  (%s,%s)" % (scale(p[0], xt, 1), scale(p[1 + idx*k + j], yt, height)))
            lines.append("};")
        lines.append(r"\end{scope}")
        save(f"panel-{idx+1:02}", lines)

    if k > 1:
        w, h = min(width, 32 * min(k, 4)), 9 * math.ceil(k / 4)
        lines = canvas(w, h)
        for idx, label in enumerate(names):
            r, c = divmod(idx, 4)
            used = min(4, k-4*r)
            cx = w/2 + (c-(used-1)/2) * min(32, w/used)
            cy = h - 9 * (r + 0.5)
            lines.append(r"\node[font=\ptTick] at (%s,%s) {\tikz[baseline=-.5ex]{"
                         r"\draw[pt %s] plot coordinates {(0,0) (4mm,0) (8mm,0)};}"
                         r"\hspace{1.2mm}%s};" % (mm(cx), mm(cy), NAMES[idx], literal(label)))
        save("legend", lines)


def compile_sources(root):
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    engine = shutil.which("xelatex")
    if not engine:
        raise SystemExit("未找到 xelatex，已保留独立的 TikZ 源码。")
    out = root / "out"
    out.mkdir(exist_ok=True)
    (root / "panels").mkdir(exist_ok=True)
    jobs = [f"panel-{i+1:02}" for i in range(len(cfg["titles"]))]
    if len(cfg["series"]) > 1:
        jobs.append("legend")
    for stem in jobs:
        proc = subprocess.run([engine, "-no-shell-escape", "-halt-on-error", "-interaction=batchmode",
                               "-output-directory=out", f"tikz/{stem}.tex"], cwd=root)
        log = out / (stem + ".log")
        if proc.returncode or not log.is_file() or not (out / (stem + ".pdf")).is_file():
            raise SystemExit(f"编译失败，请查看 {log}")
        text = log.read_text(encoding="utf8", errors="replace")
        if any(w in text for w in ("Overfull ", "Missing character:", "Panel exceeds linewidth")):
            raise SystemExit(f"发现缺字或图形越界，请查看 {log}")
        folder = root if stem == "legend" else root / "panels"
        shutil.copyfile(out / (stem + ".pdf"), folder / (stem + ".pdf"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true", help="重新生成每幅 TeX 并编译")
    mode.add_argument("--compile-only", action="store_true", help="编译已编辑的源码，不重新生成")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not args.compile_only:
        project(root)
    if args.build or args.compile_only:
        compile_sources(root)
