# BITFig

**中文学位论文绘图 Skill** · MATLAB、Python 与 TikZ 共用十套配色、八组曲线样式和一套版式参数。

**[打开绘图样册 PDF](assets/template/中文学位论文通用绘图模板.pdf)**　[下载最新版本](https://github.com/wangtz1517/BITFig/releases/latest)　[按图号找源码](assets/template/index/图表定位.md)　[查看十套配色](assets/template/index/配色速查.csv)　[维护指南](MAINTAINING.md)　[版本记录](CHANGELOG.md)

可以从旧 MATLAB 脚本、Python 数组、仿真结果或 CSV 开始。默认沿用原程序处理数据，用 TikZ 逐张生成矢量 PDF。需要在 MATLAB 或 Matplotlib 中直接出图时，指定绘图工具即可。

![方案 H 的论文试排效果，六个工况，每幅比较两种方法](docs/preview.png)

*方案 H「孔雀蓝与金棕」· 演示数据。上图由 LaTeX 引用六张独立 PDF 试排，子图序号、题注和总图题由论文生成。*

## 在 Codex 中使用

这个仓库的根目录就是 Skill，包含 [SKILL.md](SKILL.md)、`agents/`、`assets/`、`references/` 和 `scripts/`。选一种安装方式即可。

**使用 Git 安装**　首次安装时，在 PowerShell、Bash 或 zsh 中执行以下命令。

```sh
git clone https://github.com/wangtz1517/BITFig.git "$HOME/.agents/skills/bitfig"
```

**下载 ZIP 安装**　从[最新发布页](https://github.com/wangtz1517/BITFig/releases/latest)下载 `bitfig-X.Y.Z.zip`，将压缩包里的 `bitfig` 文件夹解压到用户主目录下的 `.agents/skills/`。也可以下载仓库源码，取直接包含 `SKILL.md` 的那一层，改名为 `bitfig` 并放到同一位置。

确认文件位于 `~/.agents/skills/bitfig/SKILL.md`。要只在某个论文项目中使用，可以改放到该项目的 `.agents/skills/bitfig/`。如未看到新技能，重启 Codex。安装位置详见 [Codex 官方说明](https://developers.openai.com/codex/skills/#where-codex-loads-local-skills)。Git 安装的用户可用 `git -C "$HOME/.agents/skills/bitfig" pull --ff-only` 更新。

安装 Skill 后，按选用的绘图方式准备 Python、TeX 或 MATLAB 环境，详见下文。

## 使用示例

选择 **BITFig** 或输入 `$bitfig`，附上文件并描述需求。

> $bitfig 按方案 H 重绘这份 MATLAB 脚本中的六个工况，保留原来的滤波、单位和时间窗。论文版心 156 mm，每行三幅。给我六张独立 PDF、TikZ 源码和论文插图代码。

> $bitfig 用 Python 按原公式处理附件中的仿真数据，第一列为时间，其余每列各画一幅。用方案 C，逐点核对 TikZ 曲线，列名交给论文作子图题。

> $bitfig 参考图 4.1 给这张装置照片标出支架、镜头和试样。保留黑色引线和圆点，线端停在文字侧边。

## 从样册选图

下载 PDF 后，点击封面书名进入快速索引。第 1 章介绍规范，第 2 至 11 章按图型分类，第 12 章用相同的示例比较 A 至 J 十套配色。选定图号后，可在[图表定位表](assets/template/index/图表定位.md)中直接打开对应的 TeX 文件。

| 目标 | 从这里开始 |
| --- | --- |
| 重绘实验曲线或处理新仿真 | [MATLAB、Python 导出与 TikZ 定稿](assets/template/backends/README.md#从数据到论文曲线) |
| 画反馈框图或标注部件 | [图 3.7 反馈框图](assets/template/figures/process/control.tex) · [图 4.1 侧边引线](assets/template/figures/composition/parts.tex) |
| 统一刻度、轴名间距和配色 | [纵轴间距](assets/template/backends/README.md#纵轴间距) · [配色定义](assets/template/styles/palettes.tex) |
| 独立使用 LaTeX 模板 | [编译说明](assets/template/README.md) · [单图示例](assets/template/examples/single.tex) |

## 直接运行

在仓库根目录执行。Python 3.9 或更高版本的标准库即可检索和导出源码。输出目录应在 Skill 文件夹外，且尚未创建。以下示例会把成图放在仓库旁的 `BITFig-output/` 里。

```sh
python scripts/bitfig.py list 控制框图
python scripts/bitfig.py new 3.7 ../BITFig-output/control --palette H
python scripts/bitfig.py plot ../BITFig-output/demo --demo --palette H --preview
```

第三条命令需要 XeLaTeX、CTeX、TikZ、standalone 和 subcaption。生成的六张图在 `../BITFig-output/demo/panels/`，共享图例为 `legend.pdf`，论文插图代码为 `insert.tex`。只要独立图片时把 `--preview` 换成 `--build`。需要核对 CSV 数据点时，安装 PyMuPDF 后使用 `--verify`。

直接用 MATLAB 或 Python 绘制时，在 `plot` 命令中选择 `--engine matlab` 或 `--engine python`，搭配 `--build`。前者需要 MATLAB，后者需要 NumPy、Matplotlib 3.6+ 和中文字体。详见[数据格式、依赖与示例](assets/template/backends/README.md)。

## 素材与署名

图中数据与合成照片供排版演示，正式论文请使用自己的数据和获准使用的素材。随附的 [BIThesis 文档类](assets/template/bithesis.cls)保留上游署名和 LPPL 声明。图 4.1 三视图和照片图版的来源见[素材说明](assets/template/assets/图版素材说明.txt)。
