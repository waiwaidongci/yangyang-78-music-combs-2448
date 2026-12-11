from collections import Counter

import numpy as np

from .data import parameters, partition
from .fixtures import prepare
from .routing import assign
from .spec import ACTIONS, FEATURE_RANGES, TOLERANCE_SETTINGS


def compute(rows, settings):
    options = parameters(settings)
    references, candidates = partition(rows)
    tolerance = np.asarray([options[field] for field in TOLERANCE_SETTINGS], dtype=float)
    families = prepare(references, tolerance, options["medoids_per_family"])
    items = assign(candidates, families, tolerance)
    actions = Counter(item["action"] for item in items)
    output = {key: family.report for key, family in families.items()}
    return {
        "metrics": {
            "reference_records": len(references),
            "candidate_records": len(candidates),
            "mount_families": output,
            "tolerances": dict(zip(FEATURE_RANGES, tolerance.tolist())),
            "total_fixture_count": sum(len(family.medoids) for family in families.values()),
            "action_counts": {action: actions[action] for action in ACTIONS},
        },
        "items": items,
    }
