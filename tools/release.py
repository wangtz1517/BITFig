"""BITFig 维护工具。核对模板、重编样册、生成安装包和可独立维护的仓库。"""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/template"
STAMP = ROOT / "tools/template.sha256"
TITLE = "中文学位论文通用绘图模板"
TOP = {"README.md", "绘图模板.tex", "bithesis.cls", "latexmkrc", TITLE + ".pdf"}
INDEXES = {"index/" + name for name in
           ("figures.json", "图表定位.md", "配色速查.csv", "旧版编号对照.csv")}
PROJECT_FILES = (
    ".gitattributes", ".gitignore", "README.md", "MAINTAINING.md", "CHANGELOG.md",
    "docs/preview.png", "tools/release.py", "tools/test_skill.py",
    "tools/check_spacing.py", "tools/template.sha256",
)
SUFFIXES = {
    "backends": {".json", ".py", ".m", ".md", ".csv"},
    "styles": {".tex"}, "parts": {".tex"}, "figures": {".tex"}, "examples": {".tex"},
    "assets": {".png", ".jpg", ".jpeg", ".pdf", ".txt"}, "tools": {".py"},
    "index": {".csv", ".md", ".json"},
}


def template_files():
    result = {}
    for path in sorted(SOURCE.rglob("*")):
        rel = path.relative_to(SOURCE)
        if not path.is_file() or any(p in {"out", "__pycache__"} or p.startswith(".") for p in rel.parts):
            continue
        name = rel.as_posix()
        if name not in TOP and path.suffix.lower() not in SUFFIXES.get(rel.parts[0], set()):
            continue
        if not path.resolve().is_relative_to(SOURCE):
            raise ValueError(f"不打包目录外的链接  {path}")
        result[name] = path
    return result


def fingerprint(entries):
    digest = sha256()
    for name, path in sorted(entries.items()):
        digest.update(name.encode("utf8") + b"\0" + sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def write_zip(dest, filename, base, entries):
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as temp:
        output = Path(temp) / filename
        with ZipFile(output, "w") as archive:
            for name, path in sorted(entries.items()):
                info = ZipInfo(f"{base}/{name}")
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(output) as archive:
            for name, path in entries.items():
                if archive.read(base + "/" + name) != path.read_bytes():
                    raise ValueError(f"压缩包校验失败  {name}")
        output.replace(dest / filename)
    print(f"{filename}  {len(entries)} 个文件")


def run(script, *args, cwd=SOURCE):
    subprocess.run([sys.executable, "-X", "utf8", "tools/" + script, *args], cwd=cwd, check=True)


def rebuild():
    latexmk = shutil.which("latexmk")
    if not latexmk:
        raise ValueError("重编样册需要 latexmk 和 XeLaTeX，请检查 TeX 环境与 PATH。")
    run("export_style.py")
    subprocess.run([latexmk, "-interaction=nonstopmode", "-halt-on-error",
                    "-jobname=" + TITLE, "绘图模板.tex"], cwd=SOURCE, check=True)
    run("check.py", "--index")
    run("check_figures.py")


def package(entries, dest):
    # 仓库根就是技能入口。安装包只带运行所需的文件，排除维护工具、Git 记录和工作目录。
    skill = {name: ROOT / name for name in ("SKILL.md", "agents/openai.yaml")}
    for folder, pattern in (("scripts", "*.py"), ("references", "*.md")):
        for path in (ROOT / folder).rglob(pattern):
            rel = path.relative_to(ROOT)
            if not any(p.startswith(".") or p == "__pycache__" for p in rel.parts):
                skill[rel.as_posix()] = path
    skill.update({"assets/template/" + name: path for name, path in entries.items()})
    if not {"scripts/bitfig.py", "references/drawing.md"} <= skill.keys():
        raise ValueError("绘图指引或出图脚本缺失。")
    project = dict(skill)
    project.update({name: ROOT / name for name in PROJECT_FILES})
    for name, path in project.items():
        if not path.is_file() or not path.resolve().is_relative_to(ROOT):
            raise ValueError(f"仓库文件缺失或路径无效  {name}")
    match = re.search(r'^  version: "(\d+\.\d+\.\d+)"$', skill["SKILL.md"].read_text(encoding="utf8"), re.M)
    if not match:
        raise ValueError("请在 SKILL.md 的 metadata 字段中设置版本号。")
    write_zip(dest, f"bitfig-{match[1]}.zip", "bitfig", skill)
    write_zip(dest, TITLE + "-LaTeX工程.zip", "绘图模板", entries)
    write_zip(dest, f"BITFig-{match[1]}-GitHub.zip", "bitfig.skill", project)
    print("输出目录", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "rebuild", "package"])
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist",
                        help="压缩包输出目录，默认使用仓库内的 dist/")
    args = parser.parse_args()
    action = args.action
    if action == "rebuild":
        rebuild()
    run("export_style.py", "--check")
    entries = template_files()
    if not (TOP | INDEXES) <= entries.keys():
        raise ValueError("模板不完整，请先编译样册并更新索引。")
    stamp = fingerprint(entries)
    if action != "rebuild" and (not STAMP.is_file() or STAMP.read_text(encoding="ascii").strip() != stamp):
        raise ValueError("模板与已核验的文件记录不符。检查改动后运行 python tools/release.py rebuild。")
    # 干净的 GitHub 仓库不携带编译缓存。模板未变时可按已验证的指纹离线打包。
    if action in {"rebuild", "package"}:
        compiled = SOURCE / "out" / (TITLE + ".pdf")
        if action == "rebuild" or compiled.exists():
            run("check.py", "--check-index")
            if compiled.exists() and compiled.read_bytes() != entries[TITLE + ".pdf"].read_bytes():
                raise ValueError("样册成稿与 out/ 编译结果不一致，请先同步 PDF。")
        run("test_skill.py", cwd=ROOT)
    if action == "rebuild":
        STAMP.write_text(stamp + "\n", encoding="ascii")
    print(f"模板核验一致  {len(entries)} 个文件  {stamp[:12]}")
    if action == "package":
        package(entries, args.output_dir.expanduser().resolve())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
