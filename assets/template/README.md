# 中文学位论文通用绘图模板

本工程提供 MATLAB、Python（Matplotlib）和 TikZ 共用的绘图规范。主文件为 [绘图模板.tex](绘图模板.tex)，样册为 [中文学位论文通用绘图模板.pdf](中文学位论文通用绘图模板.pdf)。点击封面书名可直达快速索引。目录列出章和节，阅读器的书签还可展开到小节。需要定位某幅图时，直接查阅 [图表定位](index/图表定位.md)。

## 用同一套样式跨软件绘图

常规论文曲线默认沿用 MATLAB 或 Python 处理数据，用 TikZ 出图。重绘旧图时导出传给绘图函数的数值，新仿真则在处理脚本末尾导出绘图数据。已有可用 CSV 时可直接画图。样册第 1.10 节介绍这两条流程，具体操作见[从数据到论文曲线](backends/README.md#从数据到论文曲线)。

下例用方案 H 逐张绘制六个工况，每张图按论文三列排版所需的 51 mm 宽度生成。安装 PyMuPDF 后可将 `--build` 换成 `--verify`，逐点核对 CSV 和每份 PDF 的折线坐标。需要原软件直接绘图时用 `--engine matlab --build` 或 `--engine python --build`，并使用新的输出目录。

```sh
python backends/plot.py out/六子图 --demo --palette H --build
```

在输出目录的 `panels/` 下可找到六张独立 PDF。图内保留坐标、单位和曲线。子图题、(a)–(f) 和总图题由论文编排。多系列图例单独保存在 `legend.pdf`。LaTeX 参考 `insert.tex` 逐张插入，额外指定 `--preview` 才会编译试排页。

MATLAB 和 Python 可直接调用样式函数。TikZ 另提供 107 幅按图号提取的原样示例，其中组合图保留样册的示范版式。修改样式后运行 `python tools/export_style.py` 更新跨软件参数。只编译 LaTeX 样册时不需要 MATLAB 或 Python。

更新内置演示数据或样式时，重跑上例并核验。用第一张 `panels/panel-01.pdf` 同步替换 [工作流页例图](assets/response-demo.pdf)，并按 [绘图数据](backends/data.csv) 更新 [workflow.tex](parts/standards/workflow.tex) 中的四行示例值。交付前检查图内曲线与列顺序、图例的一致性。

数据曲线的纵轴名到最宽刻度文字固定为 **0.85 mm**，刻度文字到纵轴固定为 **1.00 mm**。保留画布宽度和轴框右边界，较长的数字占用绘图区的宽度。详见[纵轴间距](backends/README.md#纵轴间距)。

## 编译与试用

解压整个文件夹，在含有 `绘图模板.tex` 的目录执行以下命令。请保留原有相对路径。

```sh
latexmk -jobname=中文学位论文通用绘图模板 绘图模板.tex
```

工程自带 `latexmkrc`，调用 XeLaTeX，将中间文件写到 `out`，并将成稿复制到主文件旁。也可直接运行下列命令两次，若仍有重新编译提示就再运行一次。

```sh
xelatex -jobname=中文学位论文通用绘图模板 -halt-on-error 绘图模板.tex
```

需要近期的完整 TeX Live 或 MiKTeX 环境，含 XeLaTeX、CTeX、TikZ、caption、placeins、pdflscape 及 BIThesis 的依赖。工程保留原文档类及其 LPPL 许可说明。编译不需要 Python、MATLAB、外部绘图服务或原论文目录。若使用最小化 TeX 安装，请先补齐所缺宏包。

默认版使用 Windows 下的宋体、Times New Roman 和微软雅黑，数学符号沿用文档类。其他系统的中文字体由 CTeX 选择。无微软雅黑时标题使用黑体，无 Times New Roman 时尝试 TeX Gyre Termes。字体替换会影响字宽和分页，请在提交前按本校要求核对实际字体。

**首次尝试**可先编译 [examples/quick.tex](examples/quick.tex)。这份独立的一页例子包含共享图例的两幅曲线和末行居中的五幅图。示例从工程根目录运行。

```sh
latexmk -outdir=out examples/quick.tex
```

**只出一幅图**可按 [examples/single.tex](examples/single.tex) 练习。它用 `standalone` 文档类和 CTeX 输出矢量图，不带页眉、图号和总图题。用 XeLaTeX 编译，输出为 `out/single.pdf`。

```sh
latexmk -outdir=out examples/single.tex
```

例中 `bitfigpanel` 的两个参数是图幅宽度（mm）和配色字母。先加载当前图型的依赖，再加载图形文件。正式论文用 `\includegraphics{single.pdf}` 插入原尺寸图形并按院校规范加题注。已有论文保留自己的文档类。

## 使用顺序

- 第 1 章统一规定配色、图幅、版式、字体、线型、坐标与图例、图题和交付检查。
- 第 2 至 11 章按图型编排。每章开头的短色带通向第 12 章的对应样例。
- 第 12 章首页并排比较 10 套方案，每套占连续两页。十套使用同一份绘图代码，仅切换配色。色块、页码和“返回十套方案总表”均可点击。
- 快速索引中的色块可以直达对应方案，章名可以跳到该章首页。图表定位清单可按编号查找图表源文件。

## 封面与目录

[封面设置](parts/front/cover.tex) 复用随工程附带的 BIThesis 研究生封面。书名与作者分别由 `\TplBookTitle`、`\TplBookAuthor` 控制，并写入 PDF 属性。作者下方的 GitHub 主页和邮箱分别由 `\TplBookGitHub`、`\TplBookEmail` 设置。主页填写含 `https://` 的完整地址，邮箱直接填写地址。封面不显示日期。书名下方的色带取自各方案的主色和对比色。

封面不印页码。目录和快速索引使用罗马数字，正文从第 1 页起使用阿拉伯数字。目录和快速索引中的数字与页脚一致。图表定位清单另列从封面起算的 PDF 文件页序，便于在阅读器中定位。

## 统一切换配色

打开 styles/profile.tex，将 `\newcommand{\TplSeries}{}` 改成 `\newcommand{\TplSeries}{A}`，即可把第 2 至 11 章统一为方案 A。A 至 J 都可以使用，清空大括号即可恢复一章一色。第 1 章的全部色卡和第 12 章的对照始终保留。只想试验某一套配色时，修改 examples/quick.tex 中的 `\tplUsePalette{A}`。

每套包含十二个功能色。C01 是主色，C02 是对比色，C03 至 C06 是辅助数据色，C07 和 C08 用于扩展类别。C09 和 C10 是中间填充色，C11 和 C12 是浅底色。N01 至 N05 为各方案共用的黑、深灰、中灰、浅灰与白。相近颜色应配合线型和点形使用。连续数值和正负偏差另用顺序色带及发散色带表示。色号和色值见 [配色速查](index/配色速查.csv)。

所有色值以 styles/palettes.tex 中每行 `\tplDeclare` 的定义为准。修改色值时保留十二个位置，均写六位十六进制数，省去井号。中文图题和英文图题共用一套编号。命令 `\tplUsePalette` 可放在局部分组中，分组结束时恢复前一套配色。

## 找到要修改的文件

`parts/front/` 放封面和索引，`parts/standards/` 放第 1 章，`parts/chapters/` 放第 2–11 章，`parts/gallery/` 放第 12 章。章节文件保留讲解、图题、标签和表格，独立图形在 `figures/` 的同名分类目录。旧的基础示例已分入各图型章节，图号随排版重新生成。原图的标签可以继续作为检索关键字。另附与上一版 50 页样册一一对应的[旧版编号对照](index/旧版编号对照.csv)，列出本版正文页码、PDF 文件页序和标签。

| 章节 | 文件名 | 主要内容 |
|---|---|---|
| 封面 | cover.tex | 书名、署名、联系方式、色带与目录设置 |
| 快速索引 | guide.tex | 按图型和配色跳转 |
| 第 1 章 | general.tex、dimensions.tex、elements.tex、delivery.tex | 总体规则、配色、尺寸、版式、图内要素、适配与检查 |
| 第 2 章 | framework.tex | 总体架构、研究思路与技术路线 |
| 第 3 章 | process.tex | 算法流程、控制框图与反馈回路 |
| 第 4 章 | composition.tex | 部位指示、受力、剖面与电路 |
| 第 5 章 | signals.tex | 单幅与多子图、信号、时序与频谱 |
| 第 6 章 | comparison.tex | 类别、构成、散点和变量关系 |
| 第 7 章 | statistics.tex | 箱线、雷达、统计分布和不确定性 |
| 第 8 章 | matrix.tex | 色标、矩阵与热力图 |
| 第 9 章 | space.tex | 轨迹、空间场、曲面和地图 |
| 第 10 章 | plates.tex | 照片、图像、通道、标尺和横向整页 |
| 第 11 章 | networks.tex | 关系网络、筛选、时间轴和甘特图 |
| 第 12 章 | gallery.tex、figures/gallery/diagrams.tex、figures/gallery/data.tex | 同图换色。修改两份共用样图源码会同时更新所有对照页 |

公共设置放在 styles 目录。setup.tex 负责文档类和图题环境，profile.tex 负责字号、列距、编号、统一换色开关，palettes.tex 负责色值与映射，cards.tex 负责色卡，base.tex 负责线型、信号线及坐标，layout.tex 负责面板容器。第 5 至 7 章复用 styles/plot-panels.tex，第 2、3 章复用 styles/diagram.tex。

## 部位标注的引线

[图 4.1](figures/composition/parts.tex) 与[第 12 章各方案的装置标注](figures/gallery/diagrams.tex)共用 [styles/callouts.tex](styles/callouts.tex)。水平段与文字中线对齐。左侧名称右对齐，右侧名称左对齐，引线在靠近部件的一侧止住，字下不画线。可在载入该文件后用 `\renewcommand{\ptCalloutGap}{1mm}` 调整留白。

图 4.1 的 `\ptCallout` 依次接收部件锚点 x、y，折点 x、y，线端 x 和名称，坐标单位为 mm。线端纵坐标与折点相同。例如左侧的 `\ptCallout{38.50}{45.50}{25}{45.5}{16.5}{牛角}` 在 x = 16.5 mm 处结束，名称从 x = 15.5 mm 向左排。长名称需要在画布外侧留出空间。改变文字时不要改变部件锚点。

## 复用图形

1. 在[图表定位](index/图表定位.md)中按图号查找。改图形或数据时点“图形源码”，改图题或正文时点“章节源码与行号”。多图共用的参数和宏放在分类目录的 `common.tex` 里。复用时保留对应的依赖，查 [figures.json](index/figures.json) 中标签对应的 `setup` 和 `resources` 即可。
2. 修改示例数据、坐标范围、单位、图例与图题。第 5–7 章的 `cpAxis` 面板坐标范围均为 0 到 10，真实值应先按轴限映射，并同步改刻度。示例只用 TeX 内的数值和函数演示绘图，统计计算应由自己的分析程序完成。
3. 更换照片时用 `\tplimage` 插入实际文件。第 10 章的 `\plPhoto` 只适用于当前 2×2 素材。显微图的标尺必须按真实标定和裁切后的物理范围重算。
4. 单图的图例置于图框内，组合曲线优先共用上方图例。等宽面板按当前行宽减去列间距后均分，保留内向短刻度，默认无网格。改变列数后核对标签长度。固定毫米坐标的复杂框图、图版及其文字须按新版心手工调整。
5. 选择本校正式文档类时，优先使用该类对版心、图号、图题和篇章结构的规定。不要把本工程的文档类声明再次放进已有论文。图内字体与列距在 profile.tex 调整，图内少量专业符号与定宽图形仍需局部核验。

下面的两幅图片示例需要先在工程内放入自己的文件。

```tex
\begin{tplfigure}{fig:pair}{两组样本的外观}{Appearance of two samples}
  \begin{tplrow}{2}
    \tplimage{assets/a.png}{(a) 样本 A}
    \tplimage{assets/b.png}{(b) 样本 B}
  \end{tplrow}
\end{tplfigure}
```

需要中英双语总图题时，在主文件中取消 `\input{styles/bilingual.tex}` 前的注释，再重新编译。示例同时切换为短横线编号。只改语言时可以仅启用 `\TplBilingualtrue`。子图题、表题、轴名和图内标注按原文保留。双语增加图题高度，分页会变化。

## 检查与更新索引

在工程根目录编译完成后运行以下命令。第一条检查样册，第二条重建四份索引，第三条只读核对索引与样册，最后一条逐图测试独立排版。

```sh
python tools/check.py
python tools/check.py --index
python tools/check.py --check-index
python tools/check_figures.py
```

索引保存在 `index/`。旧版编号对照以标签为键，保留 97 条历史记录的原编号与原题名。新图只需增加图形文件及章节中的引用，保留旧标签即可。生成的 `figures.json` 为独立出图提供图号、配色、成图宽度和依赖清单。图 1.10 有两幅连续画面，图 10.6 单独使用横向版心。第 12 章每套配色复用相同的两份图形源码。

检查工具默认核验《中文学位论文通用绘图模板》。直接编译 `绘图模板.tex` 时，如果未指定 `-jobname`，请用 `python tools/check.py --job 绘图模板` 检查对应的编译结果。

检查工具使用 Python 3.9 或更新版本。可选的 PyMuPDF 用于核对 PDF 页数、索引跳转、编号所在页、疑似空白页和位图分辨率。默认阈值为 300 ppi，可用 `--min-ppi 350` 修改。图表清单按首个图号计数，续图不重复计数。检查针对本样册的章节标签、辅助文件和索引结构，移到其他工程后要相应调整。自动检查无法替代人工核对数据、重合线条、显示边界和学校要求。

## 素材说明

所有样例数据、统计结果、示意区域与模拟图像仅供排版参考。第 10 和 12 章合成图片的说明和生成提示词见 [素材说明](assets/图版素材说明.txt)。图 4.1 沿用已有的“牛来”三视图用于展示指示线。对外分享前请核实素材使用权限，正式论文应换用自己的研究对象与数据。
