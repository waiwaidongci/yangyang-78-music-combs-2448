import numpy as np


def initialize(distances, eligible, clusters):
    first = min(eligible, key=lambda index: (distances[:, index].sum(), index))
    medoids = [int(first)]
    nearest = distances[:, first].copy()
    for _ in range(1, clusters):
        remaining = [index for index in eligible if index not in medoids]
        gains = np.minimum(nearest[:, None], distances[:, remaining]).sum(axis=0)
        selected = int(remaining[int(np.argmin(gains))])
        medoids.append(selected)
        nearest = np.minimum(nearest, distances[:, selected])
    return sorted(medoids)


def best_swap(distances, medoids, eligible, threshold):
    available = [index for index in eligible if index not in medoids]
    if not available:
        return None
    existing = distances[:, medoids]
    incoming = distances[:, available]
    best_cost = threshold
    result = None
    for position in range(len(medoids)):
        retained = np.delete(existing, position, axis=1)
        nearest_retained = retained.min(axis=1) if retained.shape[1] else np.full(len(distances), np.inf)
        alternatives = np.minimum(nearest_retained[:, None], incoming).sum(axis=0)
        column = int(np.argmin(alternatives))
        if float(alternatives[column]) < best_cost - 1e-10:
            result = sorted([*medoids[:position], *medoids[position + 1:], available[column]])
            best_cost = float(alternatives[column])
    return (result, best_cost) if result is not None else None


def solve(distances, eligible, clusters, max_swaps=50):
    medoids = initialize(distances, eligible, clusters)
    initial_cost = float(distances[:, medoids].min(axis=1).sum())
    cost = initial_cost
    for step in range(max_swaps):
        swap = best_swap(distances, medoids, eligible, cost)
        if swap is None:
            return medoids, initial_cost, cost, step, True
        medoids, cost = swap
    converged = best_swap(distances, medoids, eligible, cost) is None
    return medoids, initial_cost, cost, max_swaps, converged
