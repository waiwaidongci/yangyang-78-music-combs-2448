from dataclasses import dataclass
from math import isfinite

import numpy as np

from .spec import FEATURE_RANGES, LENGTH_FIELDS, MEASUREMENT_DECIMALS, REQUIRED_GROUPS, SETTINGS


@dataclass(frozen=True)
class Comb:
    key: str
    family: str
    stock_code: str
    dimensions: tuple[float, ...]


def quantity(value, field, minimum, maximum):
    if (
        isinstance(value, bool) or not isinstance(value, (float, int))
        or not minimum <= value <= maximum or not isfinite(value)
    ):
        raise ValueError(f"{field} 必须介于 {minimum} 和 {maximum} 之间")
    value = float(value)
    # 量证分辨率 0.001 mm：先把毫米读数钉在证书刻度，再参与任何几何比较。
    # 英寸表换算回毫米时产生的尾差（如 1.11000032）因此与毫米表的 1.110 同一。
    if field in LENGTH_FIELDS:
        value = round(value, MEASUREMENT_DECIMALS)
    return value


def parameters(settings):
    options = {
        field: quantity(settings.get(field, default), field, low, high)
        for field, (default, low, high) in SETTINGS.items()
    }
    clusters = options["medoids_per_family"]
    if int(clusters) != clusters:
        raise ValueError("medoids_per_family 必须为整数")
    options["medoids_per_family"] = int(clusters)
    return options


def text(values, field):
    value = values.get(field)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 64:
        raise ValueError(f"{field} 需要 1 至 64 个字符的编码")
    return value.strip().upper()


def partition(rows):
    if len(rows) > 5000:
        raise ValueError("单次组批最多接收 5000 条登记")
    groups = {group: [] for group in REQUIRED_GROUPS}
    keys = set()
    stock_codes = set()
    for row in sorted(rows, key=lambda entry: entry["key"]):
        key = row["key"]
        values = row["values"]
        group = row["group"]
        if key in keys or group not in groups:
            raise ValueError(f"记录编号重复或分组不合法：{key}")
        keys.add(key)
        family = text(values, "mount_family")
        stock_code = text(values, "stock_code")
        if stock_code in stock_codes:
            raise ValueError(f"实物库存编码重复：{stock_code}")
        stock_codes.add(stock_code)
        dimensions = tuple(
            quantity(values.get(field), field, minimum, maximum)
            for field, (minimum, maximum) in FEATURE_RANGES.items()
        )
        groups[group].append(Comb(key, family, stock_code, dimensions))
    if not all(groups.values()):
        raise ValueError("需要实物参考样件和待组批音梳")
    return groups["reference"], groups["candidate"]


def matrix(combs):
    return np.asarray([comb.dimensions for comb in combs], dtype=float)
