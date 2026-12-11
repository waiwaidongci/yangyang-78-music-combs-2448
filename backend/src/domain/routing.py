import numpy as np

from .data import matrix
from .metric import distances
from .spec import FEATURE_RANGES


def assign(candidates, families, tolerance):
    items = []
    for comb in candidates:
        item = {"key": comb.key, "stock_code": comb.stock_code, "mount_family": comb.family}
        family = families.get(comb.family)
        if family is None:
            items.append({
                **item, "action": "unsupported_mount", "reason": "no_reference_for_mount_family",
                "medoid_key": None, "medoid_stock_code": None, "standardized_distance": None,
            })
            continue

        raw = matrix(family.medoids)
        delta = np.abs(raw - np.asarray(comb.dimensions))
        measured_distance = distances(
            family.scale.transform(np.asarray([comb.dimensions])), family.scale.transform(raw),
        )[0]
        order = np.argsort(measured_distance, kind="stable")
        qualifies = np.all(delta <= tolerance + 1e-9, axis=1)
        accepted = [index for index in order if qualifies[index]]
        selected_index = int(accepted[0] if accepted else order[0])
        medoid = family.medoids[selected_index]
        items.append({
            **item,
            "action": "fixture_match" if accepted else "custom_setup",
            "reason": "within_all_tolerances" if accepted else "no_medoid_within_all_tolerances",
            "medoid_key": medoid.key,
            "medoid_stock_code": medoid.stock_code,
            "standardized_distance": round(float(measured_distance[selected_index]), 8),
            "absolute_deltas": dict(zip(FEATURE_RANGES, np.round(delta[selected_index], 8).tolist())),
            "out_of_tolerance": [
                field for field, difference, bound in zip(FEATURE_RANGES, delta[selected_index], tolerance)
                if difference > bound + 1e-9
            ],
        })
    return items
