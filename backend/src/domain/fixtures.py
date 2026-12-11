from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from .data import Comb, matrix
from .metric import GeometryScale, distances
from .pam import solve
from .spec import FEATURE_RANGES


@dataclass(frozen=True)
class FixtureFamily:
    scale: GeometryScale
    medoids: tuple[Comb, ...]
    report: dict


def prepare(references, tolerances, clusters):
    by_family = defaultdict(list)
    for comb in references:
        by_family[comb.family].append(comb)
    fixtures = {}
    for family, samples in sorted(by_family.items()):
        if len(samples) > 600:
            raise ValueError(f"孔型 {family} 单次最多接受 600 件参考样件")
        raw = matrix(samples)
        _, first_occurrences = np.unique(raw, axis=0, return_index=True)
        if len(first_occurrences) < clusters:
            raise ValueError(f"孔型 {family} 的不同参考几何少于所需夹具数量 {clusters}")
        scale = GeometryScale.from_reference(raw, tolerances)
        standardized = scale.transform(raw)
        dissimilarities = distances(standardized, standardized)
        indices, initial_cost, final_cost, swaps, converged = solve(
            dissimilarities, sorted(first_occurrences.tolist()), clusters,
        )
        medoids = tuple(samples[index] for index in indices)
        memberships = np.argmin(dissimilarities[:, indices], axis=1)
        fixtures[family] = FixtureFamily(scale, medoids, {
            "reference_samples": len(samples),
            "distinct_reference_shapes": len(first_occurrences),
            "initial_cost": round(initial_cost, 8),
            "final_cost": round(final_cost, 8),
            "swaps": swaps,
            "converged": converged,
            "fixtures": [
                {
                    "medoid_key": comb.key,
                    "medoid_stock_code": comb.stock_code,
                    "members": int(np.sum(memberships == position)),
                    "dimensions": dict(zip(FEATURE_RANGES, comb.dimensions)),
                }
                for position, comb in enumerate(medoids)
            ],
        })
    return fixtures
