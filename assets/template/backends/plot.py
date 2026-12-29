"""使用同一份 CSV 与 BITFig 模板创建 MATLAB、Python 或 TikZ 曲线图工程。"""
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
import paper

HERE = Path(__file__).resolve().parent


def nice_ticks(lo, hi):
    """约五个间隔，显示范围覆盖数据；常值序列也保留非零轴跨度。"""
    if lo == hi:
        pad = abs(lo) * 0.1 or 1
        lo, hi = lo - pad, hi + pad
    step = (hi - lo) / 5
    scale = 10.0 ** math.floor(math.log10(step))
    unit = next(v for v in (1, 2, 2.5, 5, 10) if v * scale >= step) * scale
    first, last = math.floor(lo / unit), math.ceil(hi / unit)
    ticks = [float(f"{i * unit:.13g}") for i in range(first, last + 1)]
    if not (ticks[0] <= lo and ticks[-1] >= hi and all(a < b for a, b in zip(ticks, ticks[1:]))):
        raise ValueError("自动刻度精度不足，请换用合适单位或指定刻度。")
    return ticks


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader, [])
        if len(header) < 2 or not all(name.strip() for name in header):
            raise ValueError("CSV 第一行需要横轴和各数据列的列名。")
        xs, ys = [], []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"CSV 第 {reader.line_num} 行与表头列数不符。")
            try:
                values = list(map(float, row))
                if not all(map(math.isfinite, values)):
                    raise ValueError
            except ValueError:
                raise ValueError(f"CSV 第 {reader.line_num} 行有空值、非数值或非有限值，请先确认处理方式。") from None
            xs.append(values[0])
            ys.extend(values[1:])
        if len(xs) < 2:
            raise ValueError("至少需要两行有效数据。")
    return header, xs, ys


def options(parser):
    parser.add_argument("dest", type=Path, help="待创建的新目录")
    parser.add_argument("--engine", choices=("matlab", "python", "tikz"), default="tikz",
                        help="最终绘图工具，默认 tikz。数据可来自 MATLAB 或 Python。")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--data", type=Path, help="UTF-8 CSV，第一列为公共横轴，后续列先按面板、再按系列排列")
    source.add_argument("--demo", action="store_true", help="使用随附的六工况合成数据")
    parser.add_argument("--palette", type=str.upper, choices=list("ABCDEFGHIJ"))
    for key in ("cols", "rows"):
        parser.add_argument("--" + key, type=int)
    parser.add_argument("--width-mm", type=float, help="论文可用总宽，按列数与列距计算每张图的宽度")
    parser.add_argument("--height-mm", type=float, help="每个轴框的净高，默认 28 mm")
    for key in ("xlabel", "ylabel"):
        parser.add_argument("--" + key)
    parser.add_argument("--titles", nargs="+", help="按行排列的子图题，仅用于论文排版")
    parser.add_argument("--caption", help="论文总图题，仅用于 insert.tex")
    parser.add_argument("--label", default="fig:bitfig", help="论文图号引用标签，每组应使用不同标签")
    parser.add_argument("--series", nargs="+", help="每个面板中的系列名，顺序与列顺序一致")
    for key in ("xticks", "yticks"):
        parser.add_argument("--" + key, type=float, nargs="+", help="从小到大的刻度，首尾为轴限")
    parser.add_argument("--build", action="store_true", help="逐张绘制独立 PDF，多系列另存图例")
    parser.add_argument("--verify", action="store_true",
                        help="绘制后逐点核对 TikZ PDF 与 CSV，含 --build，需要 PyMuPDF")
    parser.add_argument("--preview", action="store_true", help="逐张绘制后再用 XeLaTeX 试排论文片段")


def configure(args):
    data = HERE / "data.csv" if args.demo else args.data.expanduser().resolve()
    header, xs, ys = read_csv(data)
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf8")) if args.demo else {
        "palette": "A", "width_mm": 156, "height_mm": 28, "xlabel": header[0],
        "ylabel": "数值", "series": ["观测值"],
    }
    for key in ("palette", "width_mm", "height_mm", "xlabel", "ylabel", "titles", "series", "xticks", "yticks"):
        if getattr(args, key) is not None:
            cfg[key] = getattr(args, key)
    count = len(cfg["series"])
    if not 1 <= count <= 8 or (len(header) - 1) % count:
        raise ValueError("每个子图应含 1–8 个系列，纵轴列数需为系列数的整数倍。")
    panels = (len(header) - 1) // count
    # 单幅多系列数据的列名通常是图例。没有图题时让论文作者填写。
    titles = header[1:] if count == 1 else [f"工况 {i+1}" for i in range(panels)]
    cfg.setdefault("titles", [""] if panels == 1 and count > 1 else titles)
    if panels != len(cfg["titles"]) or not 1 <= panels <= 26:
        raise ValueError("请确认数据分组、子图标题和子图数一致。每组支持 1–26 幅。")
    cols = args.cols if args.cols is not None else min(3, panels)
    if cols < 1 or cols > panels:
        raise ValueError("请检查每行子图数。")
    rows = math.ceil(panels / cols)
    if args.rows is not None and args.rows != rows:
        raise ValueError(f"按 {cols} 列排列 {panels} 幅图需要 {rows} 行。")
    cfg.update(rows=rows, cols=cols)
    style = json.loads((HERE / "style.json").read_text(encoding="utf8"))
    cell = (cfg["width_mm"] - (cols - 1) * style["gap_mm"]) / cols
    if not math.isfinite(cell) or cell <= 0 or not math.isfinite(cfg["height_mm"]) or cfg["height_mm"] <= 0:
        raise ValueError("轴框尺寸无效，请核对总宽、列数和净高。")
    for key, values in (("xticks", xs), ("yticks", ys)):
        lo, hi = min(values), max(values)
        if key not in cfg:
            cfg[key] = nice_ticks(lo, hi)
        ticks = cfg[key]
        if (len(ticks) < 2 or not all(map(math.isfinite, ticks)) or
                not all(a < b for a, b in zip(ticks, ticks[1:])) or ticks[0] > lo or ticks[-1] < hi):
            raise ValueError(f"{key} 必须严格递增，首末刻度应覆盖全部数据 [{lo:g}, {hi:g}]。")
    return data, cfg


def create(args):
    dest = args.dest.expanduser().resolve()
    if dest.exists() or dest.is_relative_to(HERE):
        raise ValueError("请使用模板资源目录外尚不存在的新目录。")
    engine = args.engine
    if args.verify and engine != "tikz":
        raise ValueError("--verify 仅核对 BITFig 原生 TikZ 数据曲线。")
    data, cfg = configure(args)
    caption = args.caption or ("六种工况下两种方法的响应对比（演示数据）" if args.demo else "")
    gap = json.loads((HERE / "style.json").read_text(encoding="utf8"))["gap_mm"]
    insert = paper.insert_tex(cfg, gap, caption, args.label)
    files = {"matlab": ["bitfig_plot.m", "bitfig_style.m"],
             "python": ["bitfig_plot.py"], "tikz": ["bitfig_plot.py"]}[engine]
    (dest / engine).mkdir(parents=True, exist_ok=False)
    for name in files:
        shutil.copyfile(HERE / engine / name, dest / engine / name)
    shutil.copyfile(data, dest / "data.csv")
    shutil.copyfile(HERE / "style.json", dest / "style.json")
    (dest / "insert.tex").write_text(insert, encoding="utf8")
    (dest / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    if engine == "tikz":
        (dest / "styles").mkdir()
        for stem in ("standalone", "libraries", "profile", "base", "layout", "palettes", "axis-layout"):
            shutil.copyfile(HERE.parent / f"styles/{stem}.tex", dest / f"styles/{stem}.tex")
        subprocess.run([sys.executable, "-X", "utf8", "tikz/bitfig_plot.py"], cwd=dest, check=True)
    print(f"{engine}  {cfg['rows']} 行 × {cfg['cols']} 列  配色 {cfg['palette']}  {dest}", flush=True)
    if args.demo:
        print("使用合成演示数据，仅用于示例。", flush=True)
    if not (args.build or args.preview or args.verify):
        return
    if engine == "python":
        cmd = [sys.executable, "-X", "utf8", "python/bitfig_plot.py"]
    elif engine == "matlab":
        cmd = [shutil.which("matlab"), "-batch", "addpath('matlab'); bitfig_plot(pwd)"]
    else:
        cmd = [sys.executable, "-X", "utf8", "tikz/bitfig_plot.py", "--compile-only"]
    if not cmd[0]:
        raise ValueError(f"未找到 {engine} 所需的可执行程序，已保留源码工程。")
    subprocess.run(cmd, cwd=dest, check=True)
    names = [f"panels/panel-{i+1:02}" for i in range(len(cfg["titles"]))]
    if len(cfg["series"]) > 1:
        names.append("legend")
    for stem in names:
        for ext in (["pdf"] if engine == "tikz" else ["pdf", "png"]):
            path = dest / f"{stem}.{ext}"
            if not path.is_file() or not path.stat().st_size:
                raise ValueError(f"缺少成图 {path}")
    print(f"已逐张生成 {len(cfg['titles'])} 幅子图，论文插图片段见 {dest / 'insert.tex'}", flush=True)
    if args.verify:
        checker = HERE.parent / "tools/check_curves.py"
        subprocess.run([sys.executable, "-X", "utf8", str(checker), str(dest)], check=True)
    if args.preview:
        paper.preview(dest, cfg)
        print("另附试排预览 " + str(dest / "preview.pdf"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options(parser)
    try:
        create(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"BITFig  {exc}\n")
