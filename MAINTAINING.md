# 维护 BITFig

将直接包含 `SKILL.md`、`README.md`、`assets/` 和 `tools/` 的这一层作为 GitHub 仓库根目录。克隆后，用户可以直接把该目录用作 Skill。上传时保留 `.gitignore` 与 `.gitattributes`，后者防止跨系统检出时换行转换改变文件校验值。下文的命令均在仓库根目录执行。

## 修改位置

| 内容 | 文件 |
| --- | --- |
| 调用条件、默认工作流和版本号 | [SKILL.md](SKILL.md) |
| 显示名和默认提示词 | [openai.yaml](agents/openai.yaml) |
| 图形检索、命令行和导出 | [bitfig.py](scripts/bitfig.py) · [绘图指引](references/drawing.md) |
| 配色、线型、坐标间距和部位引线 | [styles](assets/template/styles) |
| MATLAB、Python 和 TikZ 绘图程序 | [backends](assets/template/backends) |
| 图形源码、章节和封面 | [figures](assets/template/figures) · [parts](assets/template/parts) · [cover.tex](assets/template/parts/front/cover.tex) |
| 样册和索引 | [PDF](assets/template/中文学位论文通用绘图模板.pdf) · [index](assets/template/index) |

独立仓库只在 `assets/template/` 维护一份模板，样册和四份索引随源码一起提交。图号可能随章节顺序变化，修改时优先保留已有的 TeX 标签。配色与线型从 TeX 定义生成，直接修改 `backends/style.json` 会在重编时被覆盖。

## 验证与重编

使用 Python 3.9+。在干净的仓库里可以先执行以下两条命令，检查模板指纹、样式、图号、文件依赖和三种后端的工程导出。

```sh
python tools/release.py check
python tools/test_skill.py
```

建议安装 PyMuPDF，以核对 PDF 页码、曲线坐标和索引跳转。没有 PyMuPDF 时，基础测试仍可运行，涉及 PDF 内容的测试会跳过。实际渲染 MATLAB 或 Matplotlib 图片所需的环境见[绘图说明](assets/template/backends/README.md)。

修改模板目录中的文件后运行以下命令。需要 latexmk、XeLaTeX 和[模板依赖](assets/template/README.md#编译与试用)。

```sh
python tools/release.py rebuild
```

该命令生成跨软件参数、重编样册、更新索引、逐图编译并运行测试。全部通过后更新 `tools/template.sha256`，请把指纹与本次修改一起提交。不要手改指纹。抽查样册中的改动页、目录和配色跳转，检查是否有缺字、标签遮挡或图片裁切。仅改 Skill 规则、仓库说明或命令行入口时可以直接打包。

## 更新首页预览

改变演示数据或曲线样式后，生成一份新的试排图。输出目录需事先不存在。以下参数对应当前的 156 mm 版心和六幅子图。第二条命令使用 Poppler 渲染试排页，若版式改变，请重新核对裁切区域。

```sh
python scripts/bitfig.py plot ../BITFig-output/readme --demo --palette H --verify --preview
pdftoppm -png -r 240 -singlefile -x 58 -y 225 -W 1584 -H 1192 ../BITFig-output/readme/preview.pdf docs/preview
```

## 发布一个版本

1. 在 [SKILL.md](SKILL.md) 的 `metadata.version` 写入三段式版本号，并更新[变更记录](CHANGELOG.md)。
2. 核对封面公开署名和联系方式。确认[图 4.1 三视图](assets/template/assets/niulai-views.png)可随工程发布，或换用有权限的底图，同步调整标注和[素材说明](assets/template/assets/图版素材说明.txt)后重编样册。保留 [BIThesis](assets/template/bithesis.cls) 的原始许可说明。项目自身的许可由维护者决定。
3. 执行 `python tools/release.py package`。如需将压缩包放在仓库外，可用 `python tools/release.py package --output-dir ../发布包`。打包工具会核对模板指纹、运行测试并逐文件校验 ZIP。新增文件类型或仓库顶层文件时，检查 [release.py](tools/release.py) 的 `PROJECT_FILES`、`SUFFIXES` 和 `package`，确认新文件已被收录。
4. 从安装包解压后试跑 `python bitfig/scripts/bitfig.py list 控制框图`，抽查样册、单图和六子图示例。确认无误后再提交仓库、标记对应的 `vX.Y.Z` 版本，按需把安装包和模板包附到 GitHub Release。

| 打包产物 | 用途 |
| --- | --- |
| `bitfig-X.Y.Z.zip` | 用户安装。解压后为 `bitfig/SKILL.md` 及其资源 |
| `中文学位论文通用绘图模板-LaTeX工程.zip` | 单独使用模板，含 PDF、TeX 源码与三种绘图入口 |
| `BITFig-X.Y.Z-GitHub.zip` | 完整仓库快照。解压后 `bitfig.skill/` 内的文件与仓库根目录结构一致 |

打包默认写入本地 `dist/`，不会连接 GitHub。版本库保留源码，排除 `dist/`、`out/`、历史归档和编译缓存。
