"""把独立图片逐张交给论文排版。图题和标签仅写入可编辑的分图插入片段。"""
import math
from pathlib import Path
import re
import shutil
import subprocess

ESCAPE = {c: "\\" + c for c in "#$%&_{}"}
ESCAPE.update({"\\": r"\textbackslash{}", "^": r"\textasciicircum{}",
               "~": r"\textasciitilde{}", "\n": " ", "\r": " "})


def literal(value):
    return "".join(ESCAPE.get(c, c) for c in value)


def insert_tex(cfg, gap, caption, label):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9:.-]*", label):
        raise ValueError("--label 应以英文字母开头，后续可用字母、数字、冒号、点和短横线。")
    cols, titles = cfg["cols"], cfg["titles"]
    count = len(titles)
    lines = [
        "% 正文片段。导言区加载 graphicx，多幅图使用 subcaption 或学校的等效子图环境。",
        "% 图片位于子目录时，将下一行的 . 换成从论文主文件出发的相对路径。",
        r"\begingroup",
        r"\def\BITFigDir{.}",
        r"\begin{figure}[htbp]",
        r"  \centering",
    ]
    if len(cfg["series"]) > 1:
        legend_mm = min(cfg["width_mm"], min(4, len(cfg["series"])) * 32)
        lines += [
            "  % 共用曲线图例。若论文已有图例，可移除下面这一行。",
            r"  \includegraphics[width=%.6f\linewidth]{\BITFigDir/legend.pdf}\par" % (legend_mm / cfg["width_mm"]),
        ]
    if count == 1:
        lines.append(r"  \includegraphics[width=\linewidth]{\BITFigDir/panels/panel-01.pdf}")
        caption = caption or titles[0]
    else:
        lines.append(r"  \def\BITFigCell{\dimexpr(\linewidth+%gmm)/%d-%gmm-0.01pt\relax}" % (gap, cols, gap))
        for i, title in enumerate(titles, 1):
            lines += [
                r"  \begin{subfigure}[t]{\BITFigCell}",
                r"    \centering",
                r"    \includegraphics[width=\linewidth]{\BITFigDir/panels/panel-%02d.pdf}" % i,
                r"    \caption{%s}\label{%s-%02d}" % (literal(title), label, i),
                r"  \end{subfigure}%",
            ]
            if i == count:
                lines.append(r"  \par")
            elif i % cols:
                lines.append(r"  \hspace{%gmm}%%" % gap)
            else:
                lines.append(r"  \par\medskip")
    if caption:
        lines.append(r"  \caption{%s}\label{%s}" % (literal(caption), label))
    else:
        lines.append(r"  % \caption{在这里填写总图题}\label{" + label + "}")
    return "\n".join(lines + [r"\end{figure}", r"\endgroup", ""])


def preview(root: Path, cfg):
    """仅用于可选试排。预览和论文使用同一份插入片段，不从成图裁切子图。"""
    width = cfg["width_mm"] + 24
    h = cfg["rows"] * (cfg["height_mm"] + 30) + 48
    if len(cfg["series"]) > 1:
        h += math.ceil(len(cfg["series"])/4) * 9
    tex = "\n".join([
        r"\documentclass[UTF8]{ctexart}",
        r"\usepackage[paperwidth=%gmm,paperheight=%gmm,margin=12mm]{geometry}" % (width, h),
        r"\usepackage{graphicx,subcaption}",
        r"\pagestyle{empty}",
        r"\begin{document}",
        r"\input{insert.tex}",
        r"\end{document}", "",
    ])
    (root / "preview.tex").write_text(tex, encoding="utf8")
    engine = shutil.which("xelatex")
    if not engine:
        raise ValueError("独立子图已导出。试排预览还需要 XeLaTeX。")
    out = root / "out"
    out.mkdir(exist_ok=True)
    cmd = [engine, "-no-shell-escape", "-interaction=batchmode", "-halt-on-error",
           "-output-directory=out", "preview.tex"]
    for _ in range(2):
        subprocess.run(cmd, cwd=root, check=True)
    log = (out / "preview.log").read_text(encoding="utf8", errors="replace")
    if any(term in log for term in ("Overfull ", "Missing character:", "Float too large", "undefined references")):
        raise ValueError("独立子图已导出。请核对试排日志 out/preview.log。")
    shutil.copyfile(out / "preview.pdf", root / "preview.pdf")
