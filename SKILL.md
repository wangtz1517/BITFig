---
name: bitfig
description: 使用 BITFig 绘制中文学术论文插图。适用于从 MATLAB 旧脚本、曲线对象、Python 数据或 Simulink 仿真结果重绘实验曲线，通常用原软件处理数据、TikZ 逐张输出矢量 PDF 并核对采样点。也支持部件与装置的引线标注、MATLAB 或 Matplotlib 直接绘制、配色与线型统一、独立子图排版、统计图、框图和按图号复用样册。
metadata:
  version: "0.5.1"
---

# BITFig

从论文中要表达的关系、数据和目标版心出发。优先沿用用户提供的图号、校刊规范、配色和工作流程。需要图形时交付可编辑图形源码与按成图尺寸核对过的 PDF。用户只要某种格式时按要求交付。

## 常规论文曲线的默认工作流

**数据处理沿用 MATLAB 或 Python，定稿默认用 TikZ。** “以前用 MATLAB 画过”描述数据来源。“请用 MATLAB 直接画”指定最终软件，按用户要求执行。先读[旧图与新仿真的操作示例](assets/template/backends/README.md#从数据到论文曲线)。

1. **重绘旧图**。优先复用原脚本中传给 `plot` 的横纵数组，保留时间窗、零点、单位、滤波和指标口径。已有绘图 CSV 可直接使用。仅有可信的 MATLAB 图形对象或 Matplotlib 曲线时，按图例确认句柄次序后取数。不要把参考线、标记和误差带当成观测系列。只有图片时说明无法精确还原，先找源数据或脚本，明确要求估读时标为近似值。
2. **新仿真**。保留原始结果和处理脚本，在 MATLAB 或 Python 完成必要的物理量计算和经确认的处理。用 [MATLAB 导出函数](assets/template/backends/matlab/bitfig_export.m) 或 [Python 导出函数](assets/template/backends/python/bitfig_export.py) 保存绘图 CSV。不同采样时刻分开处理或按已确认的方法对齐，缺测处分段。不要默认排序、插值、平滑、拟合或降采样。
3. **出图与复核**。为每批数据新建工作目录。核对列映射、单位、样本数、首末值、极值及其时刻。常规线性坐标折线优先执行 `plot --verify`，按轴框核对 CSV 与 TikZ PDF 各点。记录核验范围及偏差。若环境缺少 PyMuPDF 或图形不适用，改用源码对照和成图检查并说明范围。位置核验不能证明上游计算正确。
4. **更新仿真**。脚本重算后重新导出数据，再生成 TikZ 和 PDF。核对旧轴限是否容纳新数据。保留用户对源码和题注的编辑。大量采样点使 TeX 编译困难时，可用 MATLAB 或 Matplotlib 同样式直接导出，说明原因。用户指定 TikZ 时优先按自然区间分图或与用户确认替代方案，不擅自丢点。

## 论文用图逐张交付

- 每个子图从数据或绘图源码单独绘制，保留可编辑源码，分别导出单页矢量 PDF。图中保留数据、必要标注、坐标、刻度和单位。**子图序号、子图题、总图题与交叉引用交给论文模板**。不要把它们烧录进图片，也不要从合成大图裁切交付。
- “6 个子图，每行 3 个”表示交付 **6 份独立图片**，论文中按 2 行 × 3 列从左到右、从上到下插入。以 156 mm 版心、1.5 mm 列距为例，每幅按 (156 − 2 × 1.5) / 3 = 51 mm 绘制。行列数只用于算尺寸、安排顺序与排版。
- “子图下面的图例”通常指子图题，如“(a) 工况一”。曲线图例用于说明颜色和线型，如“实测、预测”。多个系列共用时把曲线图例单独导出，论文可在上方引用一次或自行排版。单系列默认省略图例。
- 优先使用用户现有论文的题注和编号机制。LaTeX 可参考 `insert.tex`，Word 逐张插入后用论文的题注样式。仅按要求生成整版预览，预览使用各独立文件试排。若用户明确要求一张合成图，按其指定格式交付。

## 部件与装置标注

给实物照片、三视图或机械结构图标部位时，保留原来的线型、线宽、颜色、部件端圆点及白边或柔光。引线从部件指向文字，最多转折一次，末段水平、对准文字高度的中点。**文字在左，线止于文字右侧。文字在右，线止于文字左侧。** 线端与文字默认留 1 mm，不在字下画线。名称变长时文字向外延伸，必要时移动折点或调整留白。

TikZ 复用 [引线宏](assets/template/styles/callouts.tex)，见[图 4.1](assets/template/figures/composition/parts.tex) 与[装置标注示例](assets/template/figures/gallery/diagrams.tex)。MATLAB 和 Python 同样按文字侧边定位。复核左右两侧的线端和文字间隙。尺寸线、坐标轴、信号线与局部放大框连线沿用各自规范。

## 固定纵轴间距

- MATLAB、Python、TikZ 使用相同的成稿尺寸规则，覆盖新绘、改图和已有脚本。纵轴名（含单位）右缘到右对齐的整列刻度文字左缘固定为 **0.85 mm**，刻度文字右缘到轴框左缘固定为 **1.00 mm**。参数为 [style.json](assets/template/backends/style.json) 中的 `y_label_gap_mm`、`y_tick_gap_mm`。用户或校刊有明确规定时按其要求。
- 先确定成稿宽度和实际字体，再测量**所有格式化后的刻度**，计入符号、小数和指数。以整列文字占据的范围为准，不按字符数、首末值或坐标范围估宽。固定画布、左侧外留白和轴框右边界，刻度变宽时把轴框左边界右移等量，缩短绘图区，横轴名称随框居中。单图和多列子图使用相同的毫米间距。
- 更换图幅、单位或刻度格式时重新计算布局。空间不足时先调整刻度疏密、单位或列数，保留正确的数值和量纲。不得靠缩放整图、压缩间距或缩小字号解决。交付时按论文实际插入尺寸检查最宽刻度和图框，详见[纵轴间距](assets/template/backends/README.md#纵轴间距)。

## 从需求选择绘图方式

直接理解自然语言和附件，无需用户填写命令或表单。区分数据处理环境与最终绘图工具，保留对应源程序。流程图、框图和按图号复用的示意图可直接使用 TikZ。正式绘图采用用户数据，仅在明确要求试样时使用演示数据。

- 区分子图数量与每幅曲线数量。同一方法跨面板沿用颜色与线型，同量纲且可比较的数据可统一轴限。
- 重绘旧图优先沿用原图合适的长宽比例。按最终宽度选 `--height-mm`，例如 156 mm 通栏单图可用 65 mm 净高，51 mm 三列子图可用 28 mm。题注依照真实变量和工况编写，未提供时留给论文填写。
- 读取表头、单位和分组。第一列是时间、后六列各为一个工况时，一列一幅。若后十二列每两列为一种工况的两条曲线，按列对分组。只在实际材料无法判断时追问会影响结果的分组、变量或单位。
- 配色可用 A–J 或中文名称，如 H 为孔雀蓝与金棕。用户未指定时优先沿用论文已有配色，独立数据图默认 A。版心未给出时参照 156 mm。根据论文要求调整字体和尺寸。

## 数据出图与已有脚本

命令里的 `<skill>` 为本文件所在目录的绝对路径。在用户工作目录运行，输出到新目录。Python 3.9+ 可创建工程，`--build` 调用指定绘图环境。先按需阅读[三种工具的使用指南与提示词](assets/template/backends/README.md)。

```sh
python "<skill>/scripts/bitfig.py" plot ./位移图 --data 位移.csv --rows 2 --cols 3 --series 位移 --palette H --xlabel "时间 (s)" --ylabel "位移 (mm)" --verify
python "<skill>/scripts/bitfig.py" plot ./工况对比 --engine matlab --data 实验.csv --cols 3 --series 实测 预测 --palette A --build
python "<skill>/scripts/bitfig.py" plot ./版式试样 --engine tikz --demo --palette D --build
```

- `plot` 适合公共横轴的数值型 CSV 折线图，默认生成原生 TikZ，Python 负责生成坐标，XeLaTeX 编译。用 `--build` 生成 `panels/panel-01.pdf` 起的独立图片和多系列的 `legend.pdf`。`--verify` 含编译和逐点复核，仅用于该 TikZ 工程。可显式选择 `--engine matlab` 或 `--engine python`，这两种还会保存 300 ppi PNG。仅需源码时省略编译、试排和核验参数。
- 在 `insert.tex` 里编辑每幅图的题注。用 `--titles` 指定原始题名，不要带 (a) 等前缀。可以用 `--caption` 和 `--label` 设置总图题和唯一标签。仅在需要试排时加 `--preview`，它会先逐幅绘制，再由 XeLaTeX 引用这些文件生成 `preview.pdf`。
- 用户已有脚本或提供 MAT、Excel、异步采样数据时，先读原数据和计算流程，复用 [MATLAB 样式函数](assets/template/backends/matlab/bitfig_style.m)、[Python 样式函数](assets/template/backends/python/bitfig_plot.py) 或 TikZ 宏。在用户要求的语言中实现柱状图、散点、热图等图型，使用[共用参数](assets/template/backends/style.json)与[绘图指引](references/drawing.md)对齐样式。完整的 107 幅可按号提取的源图使用 TikZ，其他语言按需改绘。
- 交付前检查最终尺寸、实际列映射、轴限、缺字、标注与图例重叠。不同软件的字形、虚线节距及 PDF 边界可能有细微差异。缺少指定环境时保留对应源码并说明未验证项。

## 查找与提取 TikZ 样图

单图编译需要带 CTeX、TikZ 和 standalone 的 XeLaTeX。

`new` 按样册编号原样提取，部分示例本身是带多个面板的整组示意图。只在用户要原样示例时直接交付。为论文制作多子图时，数据曲线优先用 `plot`，其他图型按绘图逻辑拆成独立源文件，移除示例内置的子图题与序号，再交给论文逐张排版。

```sh
python "<skill>/scripts/bitfig.py" list 置信区间
python "<skill>/scripts/bitfig.py" new 5.7 ./响应曲线 --palette D
python "<skill>/scripts/bitfig.py" new fig:pt_control ./反馈框图 --build
```

- `list` 支持图号、标签、图型和题名关键词。多项命中时结合预期表达选一幅，用精确图号或标签执行 `new`。只需源码时省略 `--build`。名字近似时在[图表定位](assets/template/index/图表定位.md)中确定 PDF 物理页，按需查看[样册](assets/template/中文学位论文通用绘图模板.pdf)对应页面。旧图号查[旧版编号对照](assets/template/index/旧版编号对照.csv)。
- 未指定颜色时，单幅沿用所选示例配色。同篇多图保持方法、颜色、线型和图例顺序一致。A–J 均可跨图型使用，色值见[配色速查](assets/template/index/配色速查.csv)。具体图型的文件与调整要点见[绘图指引](references/drawing.md)。
- 没有 Python 时，按 [single.tex](assets/template/examples/single.tex) 组织独立插图。查 [figures.json](assets/template/index/figures.json) 中的 `setup`、`files`、`resources`，按顺序加载模块与图形，并保留相对路径。

## 修改已提取的 TikZ 样图

1. 先看已有论文、数据和图片，确认实际宽度、变量、单位、分组与统计口径。缺少决定结论的数据、误差定义或图像标定时明确指出。仅在演示或排版试样中使用示例值，并标清其性质。
2. 在导出的 `figure.tex` 中修改图形与数据。共享坐标、图例或生成函数可能在 `figures/<类别>/common.tex` 中。宽度和配色在 `main.tex` 的 `bitfigpanel` 两个参数中设置。图 1.10 的后一页在 `figure-2.tex`。改动固定毫米坐标的图时，按目标宽度重新排布节点和标签。
3. 修改后在导出的目录重新执行 `xelatex -halt-on-error -interaction=nonstopmode main.tex`。首次导出时加 `--build` 可直接编译原样图。交付前核对新生成的 `main.pdf`，检查缺字、越界、图例遮挡、单位、灰度辨识、图像裁切和数值与原数据的一致性。有编译障碍时交付已完成的源码并指出未验证项。
4. 独立图默认不带总图题。放入论文时由原论文类控制图号、题注与交叉引用。需要双语图题时保持共用一个图号。已有论文保留原文档类与封面，仅按用户要求修改相关插图。

## 完整样册与风格维护

需要整套模板时执行下列命令。省略 `--palette` 时第 2–11 章轮换配色，省略 `--bilingual` 时保留中文图题。全书编译还需 latexmk。仅需源码时省略 `--build`。

```sh
python "<skill>/scripts/bitfig.py" book ./样册工程 --palette A --bilingual --build
```

重编后用 `python tools/check.py --index` 更新图表页码和索引。章节结构、配置项和检查方法见[模板说明](assets/template/README.md)。发布前核对[素材来源](assets/template/assets/图版素材说明.txt)，尤其是图 4.1 的三视图。第 10、12 章中的合成照片仅供排版演示。
