from dataclasses import dataclass

import numpy as np
from scipy.spatial.distance import cdist


@dataclass(frozen=True)
class GeometryScale:
    center: np.ndarray
    spread: np.ndarray

    @classmethod
    def from_reference(cls, matrix, tolerances):
        spread = np.maximum(matrix.std(axis=0), tolerances / 2)
        return cls(matrix.mean(axis=0), spread)

    def transform(self, matrix):
        return (matrix - self.center) / self.spread


def distances(left, right):
    return cdist(left, right, metric="euclidean")
