"""核对 BITFig plot 的 TikZ 工程中每张独立 PDF 的折线顶点与 CSV 采样点。

仅支持线性轴、单页单轴框、每个系列一种颜色且每条折线保留全部顶点的
panels/panel-xx.pdf。轴限取自 config.json 的首末刻度。只核对几何位置，
不核对刻度文字、图例、遮挡或线型。需要 PyMuPDF，无需 TeX 或绘图环境。
"""
import argparse
import csv
import json
import math
from pathlib import Path

try:
    import fitz
except ImportError:
    raise SystemExit("核验 PDF 需要 PyMuPDF，请先运行 python -m pip install PyMuPDF。")

MM_PER_PT = 25.4 / 72


def limits(cfg, key):
    if not isinstance(cfg[key], list):
        raise ValueError(f"{key} 应为刻度数组。")
    values = list(map(float, cfg[key]))
    if (len(values) < 2 or not all(map(math.isfinite, values))
            or not all(a < b for a, b in zip(values, values[1:]))
            or not math.isfinite(values[-1] - values[0])):
        raise ValueError(f"{key} 需要至少两个严格递增的有限刻度和有限轴跨度。")
    return values[0], values[-1]


def read_csv(path, columns):
    samples = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader, [])
        if len(header) != columns or not all(name.strip() for name in header):
            raise ValueError(f"data.csv 应有 {columns} 列非空表头，含公共横轴列。")
        for row in reader:
            if not row:
                continue
            try:
                values = list(map(float, row))
                if len(values) != columns or not all(map(math.isfinite, values)):
                    raise ValueError
            except ValueError:
                raise ValueError(f"data.csv 第 {reader.line_num} 行应有 {columns} 个有限数值。") from None
            samples.append((reader.line_num, values))
    if len(samples) < 2:
        raise ValueError("data.csv 至少需要两个采样点。")
    return samples


def rectangle(drawing):
    """兼容 PDF 矩形指令和 XeLaTeX 常见的四条相连直线。"""
    items, rect = drawing["items"], drawing["rect"]
    if rect.is_empty or rect.is_infinite:
        return False
    if len(items) == 1 and items[0][0] == "re":
        return True
    if len(items) != 4 or any(item[0] != "l" for item in items):
        return False
    corners = {(x, y) for x in (rect.x0, rect.x1) for y in (rect.y0, rect.y1)}
    return ({tuple(item[1]) for item in items} == corners
            and all(a == items[i-1][2] and (a.x == b.x or a.y == b.y)
                    for i, (_, a, b) in enumerate(items)))


def read_panel(path, colors):
    if not path.is_file():
        raise ValueError("缺少子图 PDF。")
    with fitz.open(path) as doc:
        if not doc.is_pdf or len(doc) != 1 or doc[0].rotation:
            raise ValueError("需要未旋转的单页 PDF。")
        drawings = doc[0].get_drawings()
    frames, series = [], {}
    for drawing in drawings:
        if drawing["type"] != "s":  # 忽略填色的点标记
            continue
        rgb = drawing["color"]
        if not rgb or len(rgb) != 3:
            raise ValueError("需要可识别 RGB 描边的矢量 PDF。")
        color = "#" + "".join(f"{round(v * 255):02X}" for v in rgb)
        if color == "#000000":
            if rectangle(drawing):
                frames.append(drawing["rect"])
            continue
        if color not in colors or color in series:
            raise ValueError(f"发现未配置或重复的曲线颜色 {color}，请检查配色或分段绘制。")
        items = drawing["items"]
        if not items or any(item[0] != "l" for item in items) or drawing.get("closePath"):
            raise ValueError(f"{color} 不是支持的折线，无法逐点核验。")
        if any(a[2] != b[1] for a, b in zip(items, items[1:])):
            raise ValueError(f"{color} 路径不连续，无法确定采样点顺序。")
        series[color] = [items[0][1]] + [item[2] for item in items]
    if len(frames) != 1:
        raise ValueError(f"需要唯一的黑色矩形轴框，实际识别到 {len(frames)} 个。")
    missing = set(colors) - series.keys()
    if missing:
        raise ValueError("缺少曲线 " + "、".join(sorted(missing)))
    return frames[0], [series[color] for color in colors]


def check_panel(path, index, samples, colors, xlim, ylim):
    frame, curves = read_panel(path, colors)
    xmin, xmax = xlim
    ymin, ymax = ylim
    worst = (-1, 0, 0)
    for j, points in enumerate(curves):
        column = 1 + index * len(colors) + j
        if len(points) != len(samples):
            raise ValueError(f"系列 {j+1} 点数不符，PDF {len(points)} 点，CSV {len(samples)} 点。")
        for (line, row), point in zip(samples, points):
            x, y = row[0], row[column]
            if not xmin <= x <= xmax or not ymin <= y <= ymax:
                raise ValueError(f"CSV 第 {line} 行系列 {j+1} 的 ({x:g}, {y:g}) 超出配置轴限。")
            # PyMuPDF 的页面坐标向下为正。位置只取决于轴框与配置，不能用折线的极值。
            px = frame.x0 + frame.width * ((x - xmin) / (xmax - xmin))
            py = frame.y1 - frame.height * ((y - ymin) / (ymax - ymin))
            distance = math.hypot(px - point.x, py - point.y) * MM_PER_PT
            if not math.isfinite(distance):
                raise ValueError("PDF 存在非有限坐标。")
            if distance > worst[0]:
                worst = distance, line, column + 1
    return worst


def check_project(root, tolerance):
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    style = json.loads((root / "style.json").read_text(encoding="utf-8-sig"))
    if not all(isinstance(cfg[key], list) for key in ("titles", "series")):
        raise ValueError("config.json 中的 titles 和 series 应为数组。")
    n, k = len(cfg["titles"]), len(cfg["series"])
    if not 1 <= n <= 26 or not 1 <= k <= 8:
        raise ValueError("工程应有 1–26 幅子图，每幅 1–8 个系列。")
    palette = style["palettes"][cfg["palette"]]
    if not isinstance(palette, list) or not all(isinstance(c, str) for c in palette[:k]):
        raise ValueError("style.json 中的配色应为十六进制色值数组。")
    colors = [c.upper() for c in palette[:k]]
    if len(set(colors)) != k or "#000000" in colors:
        raise ValueError("每个系列都需要独立的非黑色配色。")
    xlim, ylim = limits(cfg, "xticks"), limits(cfg, "yticks")
    samples = read_csv(root / "data.csv", 1 + n*k)
    paths = [root / "panels" / f"panel-{i+1:02}.pdf" for i in range(n)]
    extra = set((root / "panels").glob("panel-*.pdf")) - set(paths)
    if extra:
        print("  异常  发现多余子图 " + "、".join(sorted(p.name for p in extra)))
    passed = not extra
    for i, path in enumerate(paths):
        try:
            error, line, column = check_panel(path, i, samples, colors, xlim, ylim)
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"  异常  {path.name}  {exc}")
            passed = False
            continue
        ok = error <= tolerance
        passed &= ok
        print(f"  {'通过' if ok else '超差'}  {path.name}  {k} 条曲线，共 {k*len(samples)} 点，"
              f"最大偏差 {error:.6g} mm（CSV 第 {line} 行，横轴第 1 列，纵轴第 {column} 列）")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", type=Path, nargs="+", help="一个或多个 BITFig TikZ 数据工程目录")
    parser.add_argument("--tolerance-mm", type=float, default=0.01, help="纸面欧氏距离上限，默认 0.01 mm")
    args = parser.parse_args()
    if not math.isfinite(args.tolerance_mm) or args.tolerance_mm < 0:
        parser.error("--tolerance-mm 应为非负有限数。")
    failed = 0
    for root in args.projects:
        print(f"{root}  容差 {args.tolerance_mm:g} mm")
        try:
            failed += not check_project(root, args.tolerance_mm)
        except (OSError, ValueError, KeyError, TypeError, OverflowError, csv.Error) as exc:
            print(f"  异常  请检查工程文件和配置项，{exc}")
            failed += 1
    print(f"核验 {len(args.projects)} 个工程，{failed} 个未通过。")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
