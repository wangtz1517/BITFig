# 用 MATLAB、Python 或 TikZ 绘制论文插图

[样册](../中文学位论文通用绘图模板.pdf)中的十套配色与曲线样式可以跨软件使用。在 Codex 中选中已安装的 **BITFig**，也可以在自然语言需求中写 `$bitfig`。提到方案字母或配色名称即可，放在句首、句尾都可以。

## 从数据到论文曲线

常规实验和仿真曲线默认采用 **MATLAB / Python 处理数据 → 高精度 CSV → BITFig 生成原生 TikZ → XeLaTeX 编译独立 PDF**。已有可直接绘图的 CSV 时从第 3 步开始。处理和绘图可在不同环境完成。下面的命令从模板工程根目录运行，安装版的位置是 `<skill>/assets/template`。

### 1. 重绘旧图

先检查原脚本，定位最终传给 `plot` 的数组。保留截取范围、零点、单位转换、滤波和原统计定义，记录对应的源文件与参数。优先在脚本副本中加入导出步骤，不改写原数据。若只剩可信的 MATLAB 图形文件，可在 MATLAB 中检查普通 Line 对象，按含义选中对应句柄。用 `DisplayName`、原图例和数据范围核对次序，排除零线、阈值线和手工标注。

在 MATLAB 中选用以下两种方式之一。第一种使用列向量，第二种使用已确认的曲线句柄。遇到预先抽稀的对象，只能提取其中仍然保存的点。仅有截图时应先索取数值，按要求估读的结果标为近似值。

```matlab
addpath('backends/matlab')
names = {'时间 (s)','实测','预测'};
bitfig_export('response.csv', t, [observed(:) predicted(:)], names)
% 或者用已绘制的两条曲线
% bitfig_export('response.csv', [hObserved hPredicted], names)
```

### 2. 导出新仿真的结果

保留原始 MAT、仿真日志或数值文件。用 MATLAB 或 Python 处理时间窗、单位和所需指标。MATLAB 可直接用上面的数组写法，Python 使用下面的导出函数。变量 `t`、`observed`、`predicted` 为已经算好的一维序列，命名应与实际含义相符。

```python
from backends.python.bitfig_export import bitfig_export, export_lines

names = ["时间 (s)", "实测", "预测"]
bitfig_export("response.csv", t, [observed, predicted], names)
# 若已有 Matplotlib Line2D 对象，改用下面这行
# export_lines("response.csv", [line_observed, line_predicted], names)
```

[MATLAB](matlab/bitfig_export.m) 和 [Python](python/bitfig_export.py) 均按传入次序写 UTF-8 CSV，以最多 17 位有效数字保存双精度实数。每行一个时刻，保留原序和重复时刻，目标文件已存在时需换新名字。曲线的横轴不同就分开导出，不能只因长度相同便按行拼接。缺测或中断要分段表示，禁止用直线跨过空缺。图形需要对数轴、阶梯、阴影区间等语义时单独编写对应的 TikZ 图，不要直接套用线性折线。

### 3. 从绘图数据生成独立 PDF

以下命令把两列响应画在同一幅图中，纵轴单位按实际数据填写。以此为例，若省略 `--series 实测 预测`，将得到两幅各含一条曲线的图。

```sh
python backends/plot.py out/响应 --data response.csv --series 实测 预测 --ylabel "位移 (mm)" --height-mm 65 --palette H --verify
```

本例按 156 mm 通栏图绘制，轴框净高取 65 mm，可用 `--height-mm` 按论文版面调整。单图有多条曲线且未提供图题时，`insert.tex` 留出填写题注的位置。可用 `--caption` 指定。

`plot` 默认使用 TikZ。Python 按坐标范围换算位置，写出逐幅可编辑的 `tikz/panel-01.tex` 等文件，XeLaTeX 逐幅编译。原始绘图 CSV 和 `config.json` 同时保留。所有采样点按原行序用直线连接，默认不做拟合、平滑和抽样。若高频长序列使编译耗时或内存不可接受，可按实验阶段分图，或在保留数据的前提下用 `--engine matlab --build`、`--engine python --build` 直接出图。

### 4. 核对数据与更新仿真

- 先将 CSV 和处理脚本中的绘图数组对照，核对变量名、列序、单位、样本数、时间范围、极值和出现时刻。检查转折点、穿越零点和短时尖峰。
- `--verify` 包括编译，需要 PyMuPDF。它按配置的轴限和 PDF 的实际轴框，逐个比较数据点与对应颜色的折线顶点。默认允许的纸面位置偏差为 0.01 mm。点数不符、缺图或偏差超限时命令报错。适用范围为本工具生成的单轴框线性 TikZ 折线图。仍要人工核对实验处理、单位、图例和遮挡。没有 PyMuPDF 时可改用 `--build`，此时不进行 PDF 逐点校验。
- 工程保存了输入文件的副本。每次重跑仿真后，优先导出新 CSV 并对新目录重复第 3 步。若要复用原绘图工程，先保留手改的 TeX，再更新工程里的 `data.csv` 和 `config.json`，进入该工程执行 `python tikz/bitfig_plot.py --build`。该命令会重写生成的 TeX，`--compile-only` 只编译已有源码，不读取新 CSV。返回模板根目录可单独运行 `python tools/check_curves.py out/响应` 核验。

## 可以直接复制的提示词

> $bitfig 保留旧 MATLAB 脚本中的数据处理和单位，把原图的实测、预测两条曲线用 TikZ 重绘。用方案 H，保留原采样点，逐点核对 PDF。

> $bitfig 用 Python 处理这批仿真结果，按原公式计算六个工况的误差。每个工况一个独立 PDF，论文每行三幅，配色 D，交付处理脚本、绘图数据和 TikZ 源码。

有一列时间、六列测量值，每幅图一条曲线时，可以这样说。

> $bitfig 用 Python 画附件中的数据。第一列为时间（s），后六列各画一幅，论文每行放三幅，列名作为论文里的子图题。用方案 H（孔雀蓝与金棕），纵轴为位移（mm），版心宽 156 mm。给我可编辑源码和六张无题注的独立 PDF。

有六个工况、每个工况需要对比两种方法时，补一句分组方式。

> 把这个 CSV 用 MATLAB 画成六个子图，每行三个。第一列是时间，后面每两列为同一工况的实测值和预测值，统一纵轴范围，上方共用图例。用方案 A，保留 .m 文件并导出 PDF 和 300 ppi PNG。$bitfig

已有代码时，说明要保留的部分。

> $bitfig 把现有 MATLAB 脚本改成方案 F，保留数据处理、原单位和轴限。除了配色、字体、线型和图例，其余逻辑不变。

> $bitfig 用 TikZ 复用图 5.6 的两行三列布局，换成附件里的六组数据和方案 D。沿用论文版心宽度，图号和总图题交给论文模板。

如已明确表头、分组与单位，直接说“用方案 H，六个子图，每行三个，放进论文”即可。附上数据或可访问的文件路径。若希望插入现有论文，提供论文文件和插入位置。常规曲线默认沿用原环境处理数据、用 TikZ 定稿。明确指定绘图软件时按要求执行。

## 逐图交付与论文排版

“六个子图，每行三个”默认生成六张独立图片。绘图软件直接从数据为每张图建立画布。列数用于计算出图宽度，行数与顺序用于论文排版。以 156 mm 版心、列距 1.5 mm 为例，每张宽 (156 − 2 × 1.5) / 3 = 51 mm。移动子图位置或修改题名时无需重画曲线。

| 文件 | 用法 |
|---|---|
| `panels/panel-01.pdf` 至 `panels/panel-06.pdf` | 每个文件一幅图，只含曲线、坐标、单位和必要标注。MATLAB 与 Python 另存同名 300 ppi PNG。 |
| `legend.pdf` | 两个或更多系列时另存一份共用图例，由论文按需放在上方。单系列不生成。 |
| `insert.tex` | 在一个 figure 中逐张插入，论文自动产生子图字母、图号与引用。题名在这里编辑。 |
| `preview.pdf` | 仅加 `--preview` 时另行编译，用于检查排列。正式论文引用独立文件。 |

LaTeX 示例使用 `graphicx` 和 `subcaption`。若学校模板已采用其他子图机制，沿用原环境并逐张引用对应的 PDF。将输出目录放在论文的 `figures/response` 下时，将 `insert.tex` 开头的 `\def\BITFigDir{.}` 改成 `\def\BITFigDir{figures/response}`，正文用 `\input{figures/response/insert.tex}`。插入片段自身包含 figure 环境，避免再嵌一层。图例可以直接移除或换成论文自绘的图例。

在 Word 中逐张插入同名 PNG，并使用论文题注样式或自动编号域。三列示例可用无边框表格定位。子图题不需要再加到图像里。

## 纵轴间距

各幅图按论文实际插入尺寸排版。纵轴名称含单位，刻度数字统一右对齐。按整列文字的最左和最右边缘量距，较短的数字左侧会自然多留一点空白。

| 从左到右 | 默认净距 | 单个数据工程的 style.json | 模板的 [base.tex](../styles/base.tex) |
|---|---:|---|---|
| 旋转后的轴名右缘到刻度列左缘 | 0.85 mm | `y_label_gap_mm` | `\ptNameGap` |
| 刻度列右缘到轴框左缘 | 1.00 mm | `y_tick_gap_mm` | `\ptTickGap` |

1. 先确定字号、数值格式和单位，再测量所有刻度文字。最宽的一项可能在中间，如 −10、−5.125、0、5、10 中的 −5.125。
2. 画布宽度、轴名左侧留白和轴框右边界不随刻度变化。若数字多占 4 mm，轴框左边界向右移 4 mm，绘图区缩短 4 mm。横轴名仍在轴框正下方居中。
3. 改为单列、两列或三列时，按新的目标宽度重新绘制。将整幅 PDF 再缩小一半，间距、线宽和字号也会缩小一半。若放不下，检查刻度数量、单位或每行列数。

在单个导出工程内需要微调时，改 `style.json` 后重新绘制，TikZ 用 `--build` 重建源码。要更新模板默认值，在 [base.tex](../styles/base.tex) 中修改两项，再运行 `python tools/export_style.py`。独立数据图使用字体的字形边界，PNG 测量受像素取整影响。原样提取的图册示例含公式和自定义排版，制作论文用图时也应当按成图核对。

复核时在相同画布上分别使用短整数、长负小数和中间刻度最宽的三组标签，再把相同刻度换到更宽的画布上。用同一比例查看 PDF，核对轴名到最宽数字的净距、数字到轴线的净距和右侧留白。仅套用已有脚本的颜色或字体不会重排整张图，需同时采用各语言 `bitfig_plot` 中的布局方法。

## 对照示例

三个实现使用同一份[合成演示数据](data.csv)和[排版配置](config.json)，按行排列六个工况，每幅对比两种方法。每个轴框净高 28 mm，独立画布高 42 mm。默认封闭轴框、刻度朝内、白底无网格。下列命令在含 `绘图模板.tex` 的工程目录执行，分别将源码和图片放入三个新目录。

```sh
python backends/plot.py out/demo-matlab --engine matlab --demo --build
python backends/plot.py out/demo-python --engine python --demo --build
python backends/plot.py out/demo-tikz --engine tikz --demo --build
```

省略 `--build`、`--preview` 和 `--verify` 时仅创建可编辑源码和论文插图代码。需要试排时将 `--build` 换成 `--preview`，先逐张出图再用 XeLaTeX 试排。创建项目需要 Python 3.9+ 标准库。已安装 BITFig 时，将 `python backends/plot.py` 换成 `python "<skill>/scripts/bitfig.py" plot`，其中 `<skill>` 为安装目录。

| 实现 | 运行条件 | 在新目录内重新出图 |
|---|---|---|
| [MATLAB](matlab/bitfig_plot.m) | 已安装 MATLAB，本例在 R2025b 验证 | MATLAB 中运行 `addpath('matlab'); bitfig_plot(pwd)` |
| [Python](python/bitfig_plot.py) | NumPy、Matplotlib 3.6+ 及中文字体 | `python python/bitfig_plot.py` |
| [TikZ](tikz/bitfig_plot.py) | XeLaTeX、CTeX、standalone 与 TikZ | 改数据后执行 `python tikz/bitfig_plot.py --build`。直接改了 `tikz/panel-01.tex` 等源码时，使用 `--compile-only` 保留修改。 |

调整面板数量、列数、系列数或列名后，请同步修改论文中的 `insert.tex` 或重新创建新项目，避免误用旧图例与旧题注。重新绘制不会覆盖已经编辑的论文片段。

## 换成自己的数据

CSV 为 UTF-8 编码。第一行为列名，第一列为公共横轴，至少两行有限数值。其余列按子图分组，同一子图内按图例顺序排列。不同采样间隔可以共存，保留原行序。缺失值、非数值、分组不完整或刻度未覆盖数据时，先核对原文件。不要自行填补、截断或平滑。

| CSV 表头示意 | 命令附加参数 | 结果 |
|---|---|---|
| `t,A,B,C,D,E,F` | `--series 位移` | 六幅图，每幅一条曲线，默认取列名为题 |
| `t,A实测,A预测,B实测,B预测,…,F实测,F预测` | `--series 实测 预测` | 六幅图，每幅两条曲线，图例顺序固定 |

```sh
python backends/plot.py out/位移 --engine python --data 位移.csv --rows 2 --cols 3 --series 位移 --palette H --xlabel "时间 (s)" --ylabel "位移 (mm)" --width-mm 156 --build
```

- `--titles` 后依次写题名，含空格的题名加引号，省略字母编号。子图题仅写到 `insert.tex`，由论文自动编号。末行未满时居中。用 `--height-mm` 设置轴框净高。
- `--caption` 指定总图题，`--label fig:response` 指定整组引用标签。每组使用不同的标签。真实多子图数据如未给总题，相关命令默认注释，填写后启用即可。第一幅子图可用 `\subref{fig:response-01}` 引用。
- 自动入口支持 1–26 幅面板、每幅 1–8 个系列，所有面板使用统一轴限。默认自动计算刻度，也可提供 `--xticks 0 2 4 6 8 10 --yticks 0 5 10 15`。较多系列优先用线型、标记和分面。长标签、较窄画幅和特别密集的数据需人工调整。
- 分组、单位或取值尺度差异很大时，按各面板分别设置轴限与单位。对于 .mat、工作簿、不共享横轴或不同类型图形，可直接在原环境取数并应用下方样式函数。通用 CSV 入口面向共享横轴的曲线图，107 幅原生示例以 TikZ 提供。

## 在已有脚本里套用样式

复制相应的语言目录和同级 [style.json](style.json) 到自己的工程。保留既有数据处理与统计定义。MATLAB 直接在现有脚本中写下列代码，`h` 是按方法顺序排列的曲线句柄。

```matlab
addpath('matlab')
h = plot(t, [observed, predicted]);
rgb = bitfig_style(gca, 'H', h);
```

[bitfig_style](matlab/bitfig_style.m) 会返回 12 行归一化 RGB 值。柱图、散点或填充区域可直接用 `rgb(1,:)` 等颜色。传入空句柄列表 `[]` 时仅调整坐标轴。

Python 中将 `python/` 加入模块搜索路径，按下例复用线型、颜色、字体和坐标轴。

```python
import matplotlib.pyplot as plt
from bitfig_plot import load_style, style_context, apply_axes, line_style

style = load_style()
with style_context():
    fig, ax = plt.subplots(figsize=(156 / 25.4, 75 / 25.4))
    for j, y in enumerate([observed, predicted]):
        ax.plot(t, y, **line_style(style, "H", j))
    apply_axes(ax, style)
    ax.set(xlabel="时间 (s)", ylabel="位移 (mm)")
    fig.savefig("figure.pdf")
```

TikZ 载入 [公共样式](../styles/base.tex) 后使用 `\tplUsePalette{H}` 和 `pt one` 到 `pt eight`。参考 [单图入口](../examples/single.tex)。原有模型、框图与组合图版可以查 [图表定位](../index/图表定位.md) 后复用。

## 风格维护与差异

[配色速查](../index/配色速查.csv) 列出 A–J 的名称与全部色值。C01–C08 依次用于系列，C09–C12 用于填充和浅底。线宽、虚线段长、标记直径和字体按物理点（1/72 英寸），布局按 mm。模板默认主线 1.4 bp、对比线 1.1 bp、坐标框 0.65 bp，轴题与子图题 10 bp，刻度与图例 9 bp。

在 [palettes.tex](../styles/palettes.tex)、[base.tex](../styles/base.tex)、[profile.tex](../styles/profile.tex)、[plot-panels.tex](../styles/plot-panels.tex) 修改样式后，从工程根目录执行 `python tools/export_style.py`。运行 `python tools/export_style.py --check` 检查生成的 JSON。避免手工维护第二份色值。

不同软件的字体度量、抗锯齿和虚线实现有差异。MATLAB 按原生实线、虚线、点划线和点线映射，PDF 页面按整点取整。论文中指定最终图宽，检查图例、标签和单位。
