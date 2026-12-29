"""将仿真数值或选定的 Matplotlib 曲线导出为 BITFig 共用横轴 CSV。仅需 Python 标准库。"""
import csv
import math
from numbers import Complex, Integral, Number, Real
from pathlib import Path


def _column(values, index):
    """逐项检查后再转为双精度，避免将复数或单列矩阵静默转换为实数。"""
    try:
        values = iter(values)
    except TypeError:
        raise ValueError(f"第 {index} 列应为一维数值序列。") from None
    result = []
    for row, value in enumerate(values, 2):
        try:
            if not isinstance(value, Number) or (isinstance(value, Complex) and not isinstance(value, Real)):
                raise ValueError
            if isinstance(value, Integral) and abs(int(value)) > 2**53:
                raise OverflowError
            number = float(value)
            if not math.isfinite(number):
                raise ValueError
        except OverflowError:
            raise ValueError(f"CSV 第 {row} 行第 {index} 列超出双精度安全范围，请先核对单位和零点。") from None
        except (TypeError, ValueError):
            raise ValueError(f"CSV 第 {row} 行第 {index} 列需要有限实数，请核对缺失值和数据维度。") from None
        result.append(number)
    return result


def bitfig_export(path, x, y_columns, headers):
    """按传入列序新建 UTF-8 CSV，保留采样顺序，返回输出路径。

    bitfig_export("response.csv", t, [y1, y2], ["时间 (s)", "实测", "预测"])
    """
    target = Path(path).expanduser()
    columns = [_column(x, 1)]
    columns.extend(_column(y, i) for i, y in enumerate(y_columns, 2))
    names = [] if isinstance(headers, str) else list(headers)
    if len(columns) < 2 or len(names) != len(columns) or any(
            not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("至少需要一列纵轴数据，请依次为横轴和各纵轴列提供非空列名。")
    if len(columns[0]) < 2 or any(len(col) != len(columns[0]) for col in columns[1:]):
        raise ValueError("各列须等长且至少有两个样本，请核对采样点。")
    with target.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(names)
        for row in zip(*columns):
            writer.writerow(format(value, ".17g") for value in row)
    return target


def export_lines(path, lines, headers):
    """按指定的 Line2D 句柄顺序读取原始坐标，横轴必须逐点相同，不插值或排序。

    export_lines("response.csv", [observed, predicted], ["时间 (s)", "实测", "预测"])
    """
    selected = list(lines)
    if not selected:
        raise ValueError("请先选择要导出的曲线。")
    x = _column(selected[0].get_xdata(orig=True), 1)
    for i, line in enumerate(selected[1:], 2):
        if _column(line.get_xdata(orig=True), 1) != x:
            raise ValueError(f"第 {i} 条曲线的横轴与第一条不一致，请分开导出。")
    return bitfig_export(path, x, (line.get_ydata(orig=True) for line in selected), headers)
