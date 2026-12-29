"""离线校验 BITFig 检索、逐图导出和整册参数。无需启动 TeX。"""
import contextlib
import csv
import importlib.util
import io
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bitfig


class ExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = json.loads(bitfig.source("index/figures.json").read_text(encoding="utf8"))

    def test_repository_root(self):
        """仓库可直接克隆为技能目录，入口和文档不应依赖外部工作区。"""
        self.assertEqual(bitfig.SKILL, ROOT)
        self.assertTrue((ROOT / "SKILL.md").is_file())
        self.assertTrue((ROOT / "agents/openai.yaml").is_file())
        self.assertFalse((ROOT / "bitfig.skill/SKILL.md").exists())
        for page in [*ROOT.glob("*.md"), *(ROOT / "references").rglob("*.md"),
                     *(ROOT / "assets/template").rglob("*.md")]:
            if "out" in page.relative_to(ROOT).parts:
                continue
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf8")):
                if link.startswith(("https://", "http://", "mailto:", "#")):
                    continue
                target = (page.parent / link.split("#", 1)[0]).resolve()
                with self.subTest(document=page.name, link=link):
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), target)

    def test_embedded_book(self):
        """在没有 TeX 编译缓存的仓库里核对样册、图号和独立出图依赖。"""
        pdf = bitfig.source(bitfig.BOOK + ".pdf")
        with pdf.open("rb") as stream:
            self.assertEqual(stream.read(5), b"%PDF-")
        build = runpy.run_path(str(bitfig.source("tools/catalog.py")))["build_catalog"]
        rows = [("图", d["number"], d["page"], d["title"], d["source"], d["line"], key)
                for key, d in self.items.items()]
        self.assertTrue(rows)
        self.assertEqual(build(bitfig.ROOT, rows, 0), self.items)
        if importlib.util.find_spec("fitz"):
            import fitz
            with fitz.open(pdf) as doc:
                self.assertEqual(doc.metadata["title"], bitfig.BOOK)
                pages = {}
                for _, number, page, *_ in rows:
                    if page not in pages:
                        pages[page] = "".join(doc[page - 1].get_text().split())
                    self.assertIn("图" + number, pages[page], f"样册第 {page} 页")

    def test_all_figures(self):
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
            for label, item in self.items.items():
                with self.subTest(label=label):
                    match = [(label, item)]
                    self.assertEqual(bitfig.lookup(self.items, label), match)
                    self.assertEqual(bitfig.lookup(self.items, "图 " + item["number"]), match)
                    dest = Path(work) / item["number"]
                    bitfig.export_figure(dest, label, item, "H")
                    main = (dest / "main.tex").read_text(encoding="utf8")
                    self.assertEqual(main.count(r"\begin{bitfigpanel}"), len(item["files"]))
                    self.assertIn("{H}", main)
                    self.assertEqual((dest / "figure.tex").read_bytes(),
                                     bitfig.source(item["files"][0]).read_bytes())
                    for path in dest.rglob("*.tex"):
                        tex = re.sub(r"(?<!\\)%.*", "", path.read_text(encoding="utf8"))
                        refs = re.findall(r"\\input\{([^{}]+)\}|\{(assets/[^{}]+\.(?:png|jpg|pdf))\}", tex)
                        for module, image in refs:
                            self.assertTrue((dest / (module or image)).is_file(), (path, module, image))
                    if label == "ad:continued":
                        self.assertTrue((dest / "figure-2.tex").is_file())
            print(f"已逐图核对 {len(self.items)} 个样例。", file=sys.__stdout__)

    def test_search_and_safety(self):
        self.assertEqual(bitfig.lookup(self.items, "控制框图")[0][0], "fig:pt_control")
        self.assertGreater(len(bitfig.lookup(self.items, "箱线图")), 1)
        with TemporaryDirectory() as work:
            for query, dest in [("5.7", work), ("局部放大", work + "/ambiguous")]:
                argv = ["bitfig.py", "new", query, dest]
                with patch.object(sys, "argv", argv), self.assertRaises(SystemExit) as error, \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    bitfig.main()
                self.assertNotEqual(error.exception.code, 0)
            self.assertFalse(list(Path(work).iterdir()))

    def test_book(self):
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
            dest = Path(work) / "样册"
            bitfig.export_book(dest, "F", True)
            self.assertIn(r"\newcommand{\TplSeries}{F}", (dest / "styles/profile.tex").read_text(encoding="utf8"))
            self.assertIn(r"\input{styles/bilingual.tex}", (dest / "绘图模板.tex").read_text(encoding="utf8").splitlines())
            self.assertFalse((dest / "out").exists())
            self.assertFalse(list(dest.glob("*.pdf")))
            self.assertTrue((dest / "bithesis.cls").is_file())

    def test_plot_engines(self):
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
            configs = []
            for engine, entry in [("python", "python/bitfig_plot.py"), ("matlab", "matlab/bitfig_plot.m"),
                                  ("tikz", "tikz/panel-01.tex")]:
                dest = Path(work) / engine
                with patch.object(sys, "argv", ["bitfig", "plot", str(dest), "--demo", "--engine", engine]):
                    bitfig.main()
                self.assertTrue((dest / entry).is_file())
                style = json.loads((dest / "style.json").read_text(encoding="utf8"))
                for key in ("y_label_gap_mm", "y_tick_gap_mm"):
                    self.assertGreater(style[key], 0)
                insert = (dest / "insert.tex").read_text(encoding="utf8")
                self.assertEqual(insert.count(r"\begin{subfigure}"), 6)
                self.assertEqual(insert.count("/legend.pdf"), 1)
                self.assertNotIn("(a)", insert)
                self.assertFalse((dest / "figure.pdf").exists())
                self.assertFalse((dest / "preview.pdf").exists())
                cfg = json.loads((dest / "config.json").read_text(encoding="utf8"))
                for i, title in enumerate(cfg["titles"], 1):
                    self.assertEqual(insert.count(f"/panels/panel-{i:02}.pdf"), 1)
                    self.assertIn(r"\caption{" + title + "}", insert)
                    if engine == "tikz":
                        src = (dest / f"tikz/panel-{i:02}.tex").read_text(encoding="utf8")
                        self.assertIn(r"\begin{bitfigpanel}{51}{H}", src)
                        self.assertNotIn(title, src)
                        self.assertNotIn("方法一", src)
                        self.assertNotIn(f"({chr(i+96)})", src)
                if engine == "tikz":
                    self.assertTrue((dest / "tikz/legend.tex").exists())
                    self.assertFalse((dest / "figure.tex").exists())
                self.assertEqual((cfg["rows"], cfg["cols"], cfg["palette"], len(cfg["titles"]), len(cfg["series"])),
                                 (2, 3, "H", 6, 2))
                configs.append(cfg)
                for file in ("data.csv", "style.json"):
                    self.assertEqual((dest / file).read_bytes(), bitfig.source("backends/" + file).read_bytes())
            self.assertEqual(configs[0], configs[1])
            self.assertEqual(configs[0], configs[2])
            self.assertTrue((Path(work) / "matlab/matlab/bitfig_style.m").is_file())

    def test_processed_data(self):
        """双精度数和列序保持不变。未指定绘图软件时生成逐点 TikZ 源码。"""
        export = runpy.run_path(str(bitfig.source("backends/python/bitfig_export.py")))["bitfig_export"]
        self.assertTrue(bitfig.source("backends/matlab/bitfig_export.m").is_file())
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
            data, dest = Path(work) / "结果.csv", Path(work) / "定稿"
            columns = [[0., .1, .1, .3], [1., 2., 1.9999999999999987, 3.], [1., 3., 2., 1.]]
            labels = ["时间 (s)", "工况一,实测", "预测"]
            export(data, columns[0], columns[1:], labels)
            with data.open(encoding="utf8", newline="") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0], labels)
            self.assertEqual([tuple(map(float, r)) for r in rows[1:]], list(zip(*columns)))
            with self.assertRaises(FileExistsError):
                export(data, columns[0], columns[1:], labels)
            with self.assertRaises(ValueError):
                export(Path(work) / "unsafe.csv", [2**53, 2**53+1], [[1., 2.]], labels[:2])
            argv = ["bitfig", "plot", str(dest), "--data", str(data), "--series", "实测", "预测"]
            with patch.object(sys, "argv", argv):
                bitfig.main()
            self.assertEqual(data.read_bytes(), (dest / "data.csv").read_bytes())
            tex = (dest / "tikz/panel-01.tex").read_text(encoding="utf8")
            self.assertEqual(tex.count("plot coordinates"), 2)
            self.assertEqual(len(re.findall(r"^  \([0-9.]+,[0-9.]+\)$", tex, re.M)), 8)
            self.assertFalse((dest / "tikz/panel-02.tex").exists())
            self.assertNotIn("工况 1", (dest / "insert.tex").read_text(encoding="utf8"))

    @unittest.skipUnless(importlib.util.find_spec("fitz"), "需要 PyMuPDF 复核样册示例")
    def test_pdf_curve_data(self):
        """第 1.10 节的矢量例图应匹配内置 CSV，并能检出单个值发生变化。"""
        check = runpy.run_path(str(bitfig.source("tools/check_curves.py")))
        cfg = json.loads(bitfig.source("backends/config.json").read_text(encoding="utf8"))
        style = json.loads(bitfig.source("backends/style.json").read_text(encoding="utf8"))
        samples = check["read_csv"](bitfig.source("backends/data.csv"), 13)
        self.assertEqual(len(samples), 101)
        args = (bitfig.source("assets/response-demo.pdf"), 0, samples,
                style["palettes"][cfg["palette"]][:2], check["limits"](cfg, "xticks"),
                check["limits"](cfg, "yticks"))
        self.assertLess(check["check_panel"](*args)[0], .01)
        samples[7][1][2] += .5
        error, line, column = check["check_panel"](*args)
        self.assertGreater(error, 1.)
        self.assertEqual((line, column), (9, 3))

    def test_y_axis_measurement(self):
        """居中的长小数也参与测量。宽度变化时仍沿用同一份毫米参数。"""
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
            for width in ("51", "100"):
                dest = Path(work) / width
                argv = ["bitfig", "plot", str(dest), "--engine", "tikz", "--demo", "--width-mm",
                        width, "--cols", "1", "--yticks", "-10", "-5.125", "0", "5", "10"]
                with patch.object(sys, "argv", argv):
                    bitfig.main()
                style = json.loads((dest / "style.json").read_text(encoding="utf8"))
                src = (dest / "tikz/panel-01.tex").read_text(encoding="utf8")
                self.assertTrue((dest / "styles/axis-layout.tex").is_file())
                self.assertIn(r"\BITFigLayout{响应值}", src)
                self.assertIn("{−5.125}", src)
                self.assertIn(r"\BITFigYTicks{\BITFigDrawTick}", src)
                for cmd, key in (("ptNameGap", "y_label_gap_mm"), ("ptTickGap", "y_tick_gap_mm")):
                    self.assertIn(r"\renewcommand{\%s}{%g}" % (cmd, style[key]), src)

    def test_user_data(self):
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
            data, dest = Path(work) / "输入.csv", Path(work) / "图"
            data.write_text("时间,甲,乙,丙,丁,戊,己\n0,-1,1,2,1,5,2\n0.7,4,1,8,3,2,1\n", encoding="utf-8-sig")
            argv = ["bitfig", "plot", str(dest), "--data", str(data), "--engine", "tikz",
                    "--cols", "3", "--palette", "h", "--ylabel", "偏差 (%)"]
            with patch.object(sys, "argv", argv):
                bitfig.main()
            cfg = json.loads((dest / "config.json").read_text(encoding="utf8"))
            self.assertEqual(cfg["titles"], list("甲乙丙丁戊己"))
            self.assertEqual((cfg["rows"], cfg["cols"], cfg["palette"]), (2, 3, "H"))
            self.assertLessEqual(cfg["yticks"][0], -1)
            self.assertGreaterEqual(cfg["yticks"][-1], 8)
            self.assertEqual(data.read_bytes(), (dest / "data.csv").read_bytes())
            self.assertIn(r"偏差 (\%)", (dest / "tikz/panel-01.tex").read_text(encoding="utf8"))
            self.assertNotIn("legend.pdf", (dest / "insert.tex").read_text(encoding="utf8"))
            self.assertFalse((dest / "tikz/legend.tex").exists())
            argv[2] = str(Path(work) / "invalid")
            for extra in (["--rows", "1"], ["--xticks", "0", "0.5"], ["--series", "a", "b", "c", "d"]):
                with patch.object(sys, "argv", argv + extra), contextlib.redirect_stderr(io.StringIO()), \
                        self.assertRaises(SystemExit) as error:
                    bitfig.main()
                self.assertNotEqual(error.exception.code, 0)
                self.assertFalse(Path(argv[2]).exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
