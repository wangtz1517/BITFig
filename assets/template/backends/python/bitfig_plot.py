"""BITFig 独立子图。需要 Matplotlib 3.6+ 和 NumPy，子图标题、编号和拼版由论文管理。"""
import csv
import json
from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.textpath import TextPath, TextToPath
import numpy as np


DEFAULT_PROJECT = Path(__file__).resolve().parents[1]
BP_PER_MM = 72 / 25.4
PNG_DPI = 300


def load_style(project_dir=DEFAULT_PROJECT):
    """读取与 MATLAB、TikZ 共用的视觉参数。"""
    return json.loads((Path(project_dir) / "style.json").read_text(encoding="utf-8-sig"))


def style_context():
    """通过 with style_context() 在局部使用中英文字体和矢量导出设置。"""
    names = {font.name for font in font_manager.fontManager.ttflist}
    latin = ("Times New Roman", "TeX Gyre Termes", "Liberation Serif", "DejaVu Serif")
    cjk = ("SimSun", "Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC",
           "FandolSong", "Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC", "SimHei")
    families = [next(name for name in latin if name in names)]
    families.extend(name for name in cjk if name in names)
    return mpl.rc_context({
        "font.family": families, "text.usetex": False, "text.parse_math": False, "text.hinting": "none",
        "lines.scale_dashes": False, "pdf.fonttype": 42, "pdf.use14corefonts": False,
        "savefig.bbox": None, "savefig.transparent": False, "path.simplify": False,
        "figure.autolayout": False, "figure.constrained_layout.use": False,
    })


def line_style(style, palette, index):
    """返回 ax.plot 的关键字参数。index 从 0 开始，表示同一方法在各图中的次序。"""
    if not 0 <= index < len(style["lines"]):
        raise ValueError("曲线索引必须在 0 到 7 之间。")
    line = style["lines"][index]
    color = style["palettes"][palette][index]
    # 单独复用本函数时，补偿 Matplotlib 默认按线宽成比例放大虚线的行为。
    scale = line["width"] if mpl.rcParams["lines.scale_dashes"] else 1
    dash = tuple(n / scale for n in line["dash"])
    markers = {"none": "None", "circle": "o", "square": "s", "triangle": "^", "diamond": "D"}
    return dict(color=color, linewidth=line["width"], linestyle=(0, dash) if dash else "-",
                solid_capstyle="butt", dash_capstyle="butt", solid_joinstyle="round",
                marker=markers[line["marker"]], markersize=line["size"],
                markeredgewidth=0.7, markeredgecolor=color,
                markerfacecolor=color if line["filled"] else "white")


def apply_axes(ax, style):
    """给已有坐标轴应用白底、细边框、内向短刻度，保留原始数据及轴限。"""
    ink = style["neutral"][0]
    ax.set_facecolor("white")
    ax.grid(False, which="both")
    for spine in ax.spines.values():
        spine.set(visible=True, color=ink, linewidth=style["axis_width"])
    ax.tick_params(which="major", colors=ink, direction="in", length=style["tick_length"],
                   width=style["axis_width"], bottom=True, left=True, top=False, right=False,
                   labelsize=style["tick_font"], pad=BP_PER_MM)
    ax.tick_params(axis="y", pad=style["y_tick_gap_mm"] * BP_PER_MM)
    ax.yaxis.labelpad = style["y_label_gap_mm"] * BP_PER_MM
    for axis in (ax.xaxis, ax.yaxis):
        axis.label.set(fontsize=style["axis_font"], color=ink)


def _tick_labels(ticks):
    return [f"{t:.13g}".replace("-", "−") for t in ticks]


def _panel_layout(cfg, style, cell, xticks, yticks):
    """在最终字号下量取字形，返回轴左侧、净轴宽、纵标题基线（mm）和刻度间距（bp）。"""
    for key in ("y_label_gap_mm", "y_tick_gap_mm"):
        if not np.isfinite(style[key]) or style[key] < 0:
            raise ValueError(f"{key} 应为非负的毫米数。")
    axis_font = font_manager.FontProperties(size=style["axis_font"])
    tick_font = font_manager.FontProperties(size=style["tick_font"])
    typesetter = TextToPath()
    # 数字统一右对齐。相对于同一排版终点，找出所有刻度最左与最右的墨迹。
    edges = []
    for label in yticks:
        width = typesetter.get_text_width_height_descent(label, tick_font, False)[0]
        bounds = TextPath((0, 0), label, prop=tick_font).get_extents()
        edges.append((bounds.x0 - width, bounds.x1 - width))
    left = min(a for a, _ in edges)
    right = max(b for _, b in edges)
    # 纵标题逆时针旋转 90° 后，字形上缘成为可见左缘。保持 0.9 mm 页边距。
    baseline = anchor = 0.9
    if cfg["ylabel"].strip():
        bounds = TextPath((0, 0), cfg["ylabel"], prop=axis_font).get_extents()
        baseline += bounds.y1 / BP_PER_MM
        anchor += bounds.height / BP_PER_MM + style["y_label_gap_mm"]
    pad = style["y_tick_gap_mm"] * BP_PER_MM + style["axis_width"] / 2 + right
    axis_left = anchor + (pad - left) / BP_PER_MM
    axis_width = cell - 3 - axis_left
    # 横刻度仍以刻度位置居中。纵向文字占宽增加时，不能把坐标框压成零宽或使横刻度重叠。
    positions = np.asarray(cfg["xticks"], dtype=float)
    centers = (positions - positions[0]) / (positions[-1] - positions[0]) * axis_width
    widths = np.array([typesetter.get_text_width_height_descent(t, tick_font, False)[0]
                       for t in xticks]) / BP_PER_MM
    if axis_width <= 0 or np.any(np.diff(centers) < (widths[:-1] + widths[1:]) / 2):
        raise ValueError("扣除纵轴标题和刻度后图幅不足，请增加图宽、减少列数或精简刻度。")
    return axis_left, axis_width, baseline, pad


def _read_data(root, cfg):
    panels, count = len(cfg["titles"]), len(cfg["series"])
    rows, cols = cfg["rows"], cfg["cols"]
    if cols < 1 or rows < 1 or not (rows - 1) * cols < panels <= rows * cols or not 1 <= count <= 8:
        raise ValueError("请核对子图数量、行列和系列数，末行可不满，每个子图支持 1–8 个系列。")
    with (root / "data.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        data = np.asarray([row for row in reader if row], dtype=float)
    expected = 1 + panels * count
    if len(header) != expected or data.ndim != 2 or data.shape[1] != expected or len(data) < 2:
        raise ValueError(f"data.csv 应含表头和至少两行数值，每行共 {expected} 列。")
    if not np.isfinite(data).all():
        raise ValueError("请先确认缺失值和非有限值的处理方式。")
    for key, values in (("xticks", data[:, 0]), ("yticks", data[:, 1:])):
        ticks = np.asarray(cfg[key], dtype=float)
        if len(ticks) < 2 or not np.isfinite(ticks).all() or not np.all(np.diff(ticks) > 0):
            raise ValueError(f"{key} 至少需要两个严格递增的有限数。")
        if values.min() < ticks[0] or values.max() > ticks[-1]:
            raise ValueError(f"{key} 的首末刻度无法覆盖全部数据，请调整轴限。")
    return data[:, 0], data[:, 1:].reshape(len(data), panels, count)


def _canvas(width, height):
    fig = Figure(figsize=(width / 25.4, height / 25.4), dpi=PNG_DPI, facecolor="white")
    FigureCanvasAgg(fig)
    return fig


def _png_shift(fig, title, gap):
    """Agg 对旋转的中文基线另有像素取整。按输出分辨率单独试排文字，校正到最近像素。"""
    renderer = fig.canvas.get_renderer()

    def columns(texts):
        renderer.clear()
        for text in texts:
            text.draw(renderer)
        alpha = np.asarray(renderer.buffer_rgba())[:, :, 3]
        return np.flatnonzero((alpha >= 128).any(axis=0))

    ink = columns([title])
    digits = columns(fig.axes[0].get_yticklabels())
    if not (ink.size and digits.size):
        return 0
    shift = round(digits[0] - ink[-1] - 1 - gap * PNG_DPI / 25.4)
    return shift / fig.bbox.width


def _save(fig, path, title=None, gap=None):
    fig.savefig(path.with_suffix(".pdf"), facecolor="white")
    if title is not None:
        x, _ = title.get_position()
        title.set_x(x + _png_shift(fig, title, gap))
    try:
        fig.savefig(path.with_suffix(".png"), facecolor="white", dpi=PNG_DPI)
    finally:
        if title is not None:
            title.set_x(x)


def _legend(root, handles, cfg, style):
    """共享图例独占一张画布，每行最多四项。单系列无需额外图例。"""
    count = len(handles)
    if count < 2:
        return
    columns = min(4, count)
    width = min(cfg["width_mm"], 32 * columns)
    height = 9 * ((count + 3) // 4)
    fig = _canvas(width, height)
    font = style["tick_font"]
    for j, line in enumerate(handles):
        row, col = divmod(j, 4)
        used = min(4, count - 4 * row)
        cx = 0.5 + (col - (used - 1) / 2) / columns
        cy = 1 - (row + 0.5) * 9 / height
        fig.legend([line], [cfg["series"][j]], loc="center", bbox_to_anchor=(cx, cy),
                   frameon=False, fontsize=font, handlelength=8 * BP_PER_MM / font,
                   handletextpad=1.2 * BP_PER_MM / font, borderpad=0)
    _save(fig, root / "legend")


def plot(project_dir=DEFAULT_PROJECT):
    """按 CSV 顺序逐幅导出 PDF 与 300 ppi PNG，返回独立子图的 Figure 列表。"""
    root = Path(project_dir)
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    style = load_style(root)
    x, y = _read_data(root, cfg)
    cols = cfg["cols"]
    width, height, gap = cfg["width_mm"], cfg["height_mm"], style["gap_mm"]
    cell = (width - (cols - 1) * gap) / cols
    total = height + 14
    if cell <= 0 or height <= 0:
        raise ValueError("绘图区尺寸不足，请增大图幅或减少每行列数。")
    panels = root / "panels"
    panels.mkdir(exist_ok=True)
    figures = []
    with style_context():
        xticks, yticks = _tick_labels(cfg["xticks"]), _tick_labels(cfg["yticks"])
        left, axis_width, baseline, pad = _panel_layout(cfg, style, cell, xticks, yticks)
        for i in range(y.shape[1]):
            # 以论文中的单格宽度直接排版，保留字体与线宽的物理尺寸。
            fig = _canvas(cell, total)
            ax = fig.add_axes([left / cell, 11 / total, axis_width / cell, height / total])
            apply_axes(ax, style)
            ax.tick_params(axis="y", pad=pad)
            for j, name in enumerate(cfg["series"]):
                ax.plot(x, y[:, i, j], label=name, **line_style(style, cfg["palette"], j))
            ax.set_xticks(cfg["xticks"], labels=xticks)
            ax.set_yticks(cfg["yticks"], labels=yticks, ha="right")
            ax.set(xlim=(cfg["xticks"][0], cfg["xticks"][-1]),
                   ylim=(cfg["yticks"][0], cfg["yticks"][-1]))
            text = dict(ha="center", color=style["neutral"][0], fontsize=style["axis_font"])
            fig.text((left + axis_width / 2) / cell, 2.8 / total, cfg["xlabel"], va="center", **text)
            title = fig.text(baseline / cell, (11 + height / 2) / total, cfg["ylabel"],
                             rotation=90, rotation_mode="anchor", va="baseline", **text)
            _save(fig, panels / f"panel-{i+1:02d}", title, style["y_label_gap_mm"])
            figures.append(fig)
        _legend(root, figures[0].axes[0].lines, cfg, style)
    return figures


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", nargs="?", type=Path, default=DEFAULT_PROJECT)
    plot(parser.parse_args().project_dir)
