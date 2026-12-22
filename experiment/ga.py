"""Search methods for choosing input fields, written by hand so every step can be explained.

State / chromosome: one bit per candidate field (1 = use it).
Fitness: supplied by the caller, e.g. accuracy - lambda * fairness_gap.

- run_ga: genetic algorithm with tournament selection (size 3), uniform crossover,
  bit-flip mutation (rate 1/n) and elitism (best 2 survive).
- hill_climb: flip the single best bit until nothing improves (one start, can get stuck).
- exhaustive: try every subset; only possible for a small number of fields, used as a check.
"""
from itertools import product

import numpy as np


def _fix(bits, rng):
    if not bits.any():
        bits[rng.integers(len(bits))] = True
    return bits


def run_ga(n_bits, fitness, pop_size=50, generations=40, p_cross=0.9, tournament=3, elite=2, seed=0):
    rng = np.random.default_rng(seed)
    pop = [_fix(rng.random(n_bits) < 0.5, rng) for _ in range(pop_size)]
    fit = [fitness(tuple(b)) for b in pop]
    history = []

    def pick():
        return pop[max(rng.choice(pop_size, tournament, replace=False), key=lambda i: fit[i])]

    for _ in range(generations):
        order = np.argsort(fit)[::-1]
        history.append((fit[order[0]], float(np.mean(fit))))
        new = [pop[i] for i in order[:elite]]
        while len(new) < pop_size:
            a, b = pick(), pick()
            child = np.where(rng.random(n_bits) < 0.5, a, b) if rng.random() < p_cross else a.copy()
            new.append(_fix(child ^ (rng.random(n_bits) < 1.0 / n_bits), rng))
        pop = new
        fit = [fitness(tuple(b)) for b in pop]
    best = int(np.argmax(fit))
    history.append((fit[best], float(np.mean(fit))))
    return np.array(pop[best]), fit[best], history


def hill_climb(n_bits, fitness, seed=0):
    rng = np.random.default_rng(seed)
    cur = _fix(rng.random(n_bits) < 0.5, rng)
    f = fitness(tuple(cur))
    while True:
        moves = []
        for i in range(n_bits):
            nb = cur.copy()
            nb[i] = ~nb[i]
            if nb.any():
                moves.append((fitness(tuple(nb)), i))
        best, i = max(moves)
        if best <= f:
            return cur, f
        cur[i], f = ~cur[i], best


def exhaustive(n_bits, fitness):
    return max(fitness(tuple(bool(b) for b in bits)) for bits in product([0, 1], repeat=n_bits) if any(bits))
