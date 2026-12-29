"""从现有 TikZ 定义导出 MATLAB、Matplotlib 共用的绘图参数。"""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "backends/style.json"
ORDER = "one two three four five six seven eight".split()
MARKERS = {"*": "circle", "square*": "square", "triangle*": "triangle", "diamond*": "diamond"}


def field(text, pattern):
    match = re.search(pattern, text, re.S)
    if match is None:
        raise ValueError("未识别 TikZ 样式，请核对 " + pattern)
    return match[1]


def parse_line(text, name):
    props = field(text, r"pt " + name + r"/\.style=\{(.*?)\},\s*pt ")
    dash = re.search(r"dash pattern=([^,}]+)", props)
    marker = re.search(r"(?:^|,)\s*mark=([^,}]+)", props)
    return {
        "width": float(field(props, r"line width=([\d.]+)bp")),
        "dash": [float(x) for x in re.findall(r"([\d.]+)bp", dash[1])] if dash else [],
        "marker": MARKERS[marker[1]] if marker else "none",
        "size": round(float(field(props, r"mark size=([\d.]+)mm")) * 2 * 72 / 25.4, 5) if marker else 0,
        "filled": bool(marker and "fill=white" not in props),
    }


def extract():
    def read(name):
        return (ROOT / "styles" / (name + ".tex")).read_text(encoding="utf-8-sig")

    palette, base, profile = map(read, ["palettes", "base", "profile"])
    colors, names = {}, {}
    for code, name, values in re.findall(r"(?m)^\\tplDeclare\{([A-J])\}\{([^}]+)\}\{([0-9a-fA-F,]+)\}", palette):
        colors[code] = ["#" + c.upper() for c in values.split(",")]
        names[code] = name
    neutral = ["#" + c for c in re.findall(r"\\definecolor\{N0\d\}\{HTML\}\{([0-9a-fA-F]{6})\}", palette)]
    if "".join(colors) != "ABCDEFGHIJ" or any(len(p) != 12 for p in colors.values()) or len(neutral) != 5:
        raise ValueError("需要 A–J 十套十二色方案和五种中性色。")

    def setting(key):
        return float(field(profile, r"\\newcommand\{\\Tpl" + key + r"\}\{([\d.]+)\}"))

    def axis_gap(key):
        return float(field(base, r"\\newcommand\{\\pt" + key + r"Gap\}\{([\d.]+)\}"))

    return {
        "names": names, "palettes": colors, "neutral": neutral,
        "lines": [parse_line(base, n) for n in ORDER],
        "axis_width": float(field(base, r"\\newcommand\{\\ptAxisWidth\}\{([\d.]+)\}")),
        "tick_length": float(field(read("plot-panels"), r"--\+\+\(0,([\d.]+)bp\)")),
        "axis_font": setting("AxisPt"), "tick_font": setting("TickPt"),
        "sub_font": setting("SubPt"), "gap_mm": setting("Gap"),
        "y_label_gap_mm": axis_gap("Name"), "y_tick_gap_mm": axis_gap("Tick"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查，不重写文件")
    args = parser.parse_args()
    expected = extract()
    if args.check:
        if not TARGET.is_file() or json.loads(TARGET.read_text(encoding="utf8")) != expected:
            raise SystemExit("style.json 已过期，请运行 python tools/export_style.py")
        print("跨软件样式与 TeX 定义一致。")
    else:
        TARGET.parent.mkdir(exist_ok=True)
        TARGET.write_text(json.dumps(expected, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
        print("已导出 backends/style.json。")
