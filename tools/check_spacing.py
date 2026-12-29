"""复核 BITFig plot 导出的单页曲线图，需 PyMuPDF 和 NumPy。仅检查带纵轴标题的独立 PDF。"""
import argparse
import json
from pathlib import Path

import fitz
import numpy as np

# 将页面按 0.02 mm 的分辨率渲染。先通过文字方向区分标题与数字，再量真实可见的边缘。
PX_MM = 50
PX_BP = PX_MM * 25.4 / 72


def measure(path, height):
    with fitz.open(path) as doc:
        page = doc[0]
        bitmap = page.get_pixmap(matrix=fitz.Matrix(PX_BP, PX_BP), colorspace=fitz.csGRAY)
        ink = np.frombuffer(bitmap.samples, dtype=np.uint8).reshape(bitmap.height, bitmap.stride) < 128
        # 框底距离画布底部 11 mm。避开横刻度，同时保留最下面一行纵刻度的中部。
        band = ink[:-round(10.8 * PX_MM)]
        frame = np.flatnonzero(band.sum(axis=0) > (height - 0.5) * PX_MM)
        if len(frame) < 2:
            raise ValueError(f"{path} 缺少可识别的闭合轴框")
        left, right = frame[0], frame[-1]
        lines = [line for block in page.get_text("dict")["blocks"] for line in block.get("lines", ())]
        titles = [line["bbox"][2] for line in lines if line["dir"][1] < -0.9]
        ticks = [line["bbox"][0] for line in lines
                 if line["dir"][0] > 0.9 and line["bbox"][2] * PX_BP < left]
        if not titles or not ticks:
            raise ValueError(f"{path} 未找到竖排标题或可提取的刻度文字")
        split = round((max(titles) + min(ticks)) * PX_BP / 2)
        # 以框底横线定位下边，排除 MATLAB 以整点取整页面时进入检测区域的横刻度。
        rows = np.flatnonzero(ink[:, left:right].sum(axis=1) > 0.95 * (right - left))
        # 曲线端帽可能略微伸出轴框，取框左侧第一个完整空白列以内的文字。
        occupied = ink[:rows[-1] + 1, :left].any(axis=0)
        boundary = np.flatnonzero(~occupied)[-1]
        cols = np.flatnonzero(occupied[:boundary])
        a, b = cols[cols <= split][-1], cols[cols > split][0]
        return (b - a - 1) / PX_MM, (left - cols[-1] - 1) / PX_MM, (right - left) / PX_MM


def check(root):
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    style = json.loads((root / "style.json").read_text(encoding="utf-8-sig"))
    for i in range(len(cfg["titles"])):
        file = root / "panels" / f"panel-{i+1:02}.pdf"
        name, tick, width = measure(file, cfg["height_mm"])
        print(f"{file}  轴名至刻度 {name:.2f} mm  刻度至轴框 {tick:.2f} mm  框外宽 {width:.2f} mm")
        # 复核阈值容纳 PDF 输出端的字体定位取整，排版目标仍以 style.json 为准。
        if abs(name - style["y_label_gap_mm"]) > 0.10 or abs(tick - style["y_tick_gap_mm"]) > 0.15:
            raise ValueError(f"{file} 的间距偏差超限，请核对字体、文字定位与绘图区尺寸")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", nargs="+", type=Path, help="plot 生成的工程目录")
    for project in parser.parse_args().projects:
        check(project)
