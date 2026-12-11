from random import Random

from .spec import FEATURE_RANGES


def record(key, group, family, stock_code, dimensions):
    return {
        "key": key, "group": group,
        "values": {
            "mount_family": family, "stock_code": stock_code, **dict(zip(FEATURE_RANGES, dimensions)),
        },
    }


def demo():
    random = Random(7811)
    centers = (
        ("SG-A2", "A1", (1.74, 1.10, 24.05, -2.0)),
        ("SG-A2", "A2", (2.12, 1.45, 25.10, 5.0)),
        ("SG-B3", "B1", (1.75, 1.10, 24.06, -2.0)),
        ("SG-B3", "B2", (2.42, 1.72, 28.15, 4.0)),
    )
    references = []
    amplitudes = (0.045, 0.06, 0.11, 2.2)
    for family, label, center in centers:
        references.append(record(f"SG-R-{label}-00", "reference", family, f"留样-{label}-00", center))
        for index in range(1, 13):
            offset = tuple(random.uniform(-limit, limit) for limit in amplitudes)
            for suffix, sign in (("L", -1), ("H", 1)):
                dimensions = tuple(round(value + sign * shift, 4) for value, shift in zip(center, offset))
                references.append(record(
                    f"SG-R-{label}-{index:02d}{suffix}", "reference", family,
                    f"留样-{label}-{index:02d}{suffix}", dimensions,
                ))
    candidates = (
        ("SG-P01", "SG-A2", (1.74, 1.10, 24.05, -2.0)),
        ("SG-P02", "SG-A2", (2.16, 1.49, 25.16, 7.0)),
        ("SG-P03", "SG-B3", (1.74, 1.10, 24.05, -2.0)),
        ("SG-P04", "SG-A2", (1.74, 1.10, 24.05, 22.0)),
        ("SG-P05", "SG-C4", (1.74, 1.10, 24.05, -2.0)),
        ("SG-P06", "SG-B3", (2.47, 1.74, 28.27, 0.0)),
    )
    return references + [
        record(key, "candidate", family, f"待修-{key}", dimensions)
        for key, family, dimensions in candidates
    ]
