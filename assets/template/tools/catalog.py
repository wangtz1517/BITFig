"""把样册的图题、图号和可独立排版的图形文件关联起来。"""
import re
from pathlib import Path

INPUT = re.compile(r"\\input\{([^{}]+\.tex)\}")
IMAGE = re.compile(r"\{(assets/[^{}\\]+\.(?:png|pdf|jpe?g))\}", re.I)


def source(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"资源缺失或路径超出模板范围  {name}")
    return re.sub(r"(?<!\\)%.*", "", path.read_text(encoding="utf-8-sig"))


def dependencies(root, names):
    """收集模块的嵌套输入和位图，包括通过宏间接引用的素材。"""
    seen = set()
    pending = list(names)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        if name.endswith(".tex"):
            text = source(root, name)
            pending.extend(INPUT.findall(text))
            pending.extend(IMAGE.findall(text))
        elif not (root / name).is_file() or not (root / name).resolve().is_relative_to(root):
            raise ValueError(f"图片缺失或不在模板内  {name}")
    return sorted(seen)


def build_catalog(root, records, offset):
    catalog, used = {}, set()
    series = re.search(r"\\newcommand\{\\TplSeries\}\{([A-J]?)\}", source(root, "styles/profile.tex"))
    forced = series[1] if series else ""
    for kind, num, page, title, path, pos, key in records:
        if kind != "图":
            continue
        chapter = source(root, path)
        # 图题与图形分离，按稳定标签定位。横版的 caption 位于图形之后。
        if key == "pl:land":
            block = chapter.split(r"\label{pl:land}")[0].rsplit(r"\captionsetup{type=figure}", 1)[-1]
        else:
            start = r"\begin{tplfigure}{" + key + "}"
            if chapter.count(start) != 1:
                raise ValueError(f"{key} 需要唯一的 tplfigure 环境")
            body, sep, rest = chapter.split(start)[1].partition(r"\end{tplfigure}")
            if not sep:
                raise ValueError(f"{key} 缺少闭合的 tplfigure")
            block = body
            if key == "ad:continued":
                block += rest.split(r"\end{figure}", 1)[0]
        files = INPUT.findall(block)
        if len(files) != (2 if key == "ad:continued" else 1) or not all(
                re.fullmatch(r"figures/[\w-]+/[\w-]+\.tex", f) for f in files):
            raise ValueError(f"{key} 应引用独立图形文件，续图需两份  {files}")
        module = Path(files[0]).parent.as_posix()
        setup = [p for p in INPUT.findall(chapter)
                 if p == f"{module}/common.tex" or p.startswith("styles/")]
        default = re.search(r"\\tplChapterColor\{([A-J])\}", chapter)
        palette = (forced or default[1]) if default else "A"
        if key.startswith("gal:"):
            palette = key[-1]
        section = re.findall(r"\\(?:sub)?section\{([^{}]+)\}", "\n".join(chapter.splitlines()[:pos-1]))
        required = dependencies(root, setup + files)
        used.update(required)
        catalog[key] = {
            "number": num, "title": title, "page": int(page) + offset,
            "section": section[-1] if section else "", "source": path, "line": pos,
            "palette": palette, "width_mm": 232.06 if key == "pl:land" else 156,
            "files": files, "setup": setup, "resources": required,
        }
    unused = {p.relative_to(root).as_posix() for p in (root / "figures").rglob("*.tex")} - used
    if unused:
        raise ValueError("未引用的图形文件  " + ", ".join(sorted(unused)))
    return catalog
