"""用独立插图样式逐图编译。运行前先用 check.py --index 更新目录。"""
import json
import re
import shutil
import subprocess
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "index/figures.json").read_text(encoding="utf8"))
    out = root / "out"
    out.mkdir(exist_ok=True)
    lines = [r"\input{styles/standalone.tex}", r"\begin{document}"]
    labels = []
    for key, item in catalog.items():
        for name in item["files"]:
            lines += [r"\typeout{BITFig " + key + "}",
                      r"\begin{bitfigpanel}{%s}{%s}" % (item["width_mm"], item["palette"])]
            lines.extend(r"\input{" + path + "}" for path in item["setup"] + [name])
            lines.append(r"\end{bitfigpanel}")
            labels.append(key)
    lines.append(r"\end{document}")
    (out / "figures.tex").write_text("\n".join(lines) + "\n", encoding="utf8")
    engine = shutil.which("xelatex")
    if not engine:
        raise SystemExit("未找到 xelatex，请检查 TeX 环境与 PATH。")
    result = subprocess.run([engine, "-interaction=batchmode", "-halt-on-error",
                             "-output-directory=out", "out/figures.tex"], cwd=root)
    if not (out / "figures.log").is_file():
        raise SystemExit("XeLaTeX 未生成日志，请核对终端中的 TeX 环境错误。")
    log = (out / "figures.log").read_text(encoding="utf8", errors="replace")
    errors = re.findall(r"^(?:! |Overfull |Missing character:|.*Panel exceeds linewidth).*", log, re.M)
    if result.returncode or errors:
        raise SystemExit("\n".join(errors) + "\n请检查 out/figures.log")
    try:
        import fitz
    except ImportError:
        if not re.search(r"\(" + str(len(labels)) + r" pages?[,)]", log.replace("\n", "")):
            raise SystemExit("请检查独立插图 PDF 页数。")
    else:
        with fitz.open(out / "figures.pdf") as doc:
            if len(doc) != len(labels):
                raise SystemExit(f"期望 {len(labels)} 页，实际 {len(doc)} 页。")
            for label, page in zip(labels, doc):
                width = catalog[label]["width_mm"]
                if abs(page.rect.width * 25.4 / 72 - width) > 0.1 or not (
                        page.get_drawings() or page.get_images()):
                    raise SystemExit(f"请核对第 {page.number+1} 页 {label} 的画布与图形。")
    print(f"{len(catalog)} 幅图、{len(labels)} 页独立插图已通过检查，见 out/figures.pdf。")


if __name__ == "__main__":
    main()
