"""A small genetic algorithm, written by hand so every step can be explained.

Chromosome = one bit per candidate feature (1 = use it) + one real gene for
the decision cut-off (threshold) in [0.2, 0.8].

Operators:
- tournament selection (size 3)
- uniform crossover on the bits, blend crossover on the threshold
- bit-flip mutation (rate 1/n_bits) and Gaussian mutation on the threshold
- elitism: the best 2 chromosomes survive unchanged

The fitness function is supplied by the caller, e.g.
accuracy - lambda * fairness_gap on a validation set.
"""
import numpy as np

T_LOW, T_HIGH = 0.2, 0.8


def run_ga(n_bits, fitness, pop_size=50, generations=40, p_cross=0.9,
           tournament=3, elite=2, seed=0):
    rng = np.random.default_rng(seed)
    p_mut = 1.0 / n_bits

    def random_chrom():
        bits = rng.random(n_bits) < 0.5
        if not bits.any():
            bits[rng.integers(n_bits)] = True
        return bits, rng.uniform(T_LOW, T_HIGH)

    def score(ch):
        return fitness(tuple(int(b) for b in ch[0]), ch[1])

    pop = [random_chrom() for _ in range(pop_size)]
    fit = [score(c) for c in pop]
    history = []

    def pick():
        idx = rng.choice(pop_size, tournament, replace=False)
        return pop[max(idx, key=lambda i: fit[i])]

    for _ in range(generations):
        order = np.argsort(fit)[::-1]
        history.append((fit[order[0]], float(np.mean(fit))))
        new = [pop[i] for i in order[:elite]]
        while len(new) < pop_size:
            (b1, t1), (b2, t2) = pick(), pick()
            if rng.random() < p_cross:
                swap = rng.random(n_bits) < 0.5
                bits = np.where(swap, b1, b2)
                a = rng.random()
                t = a * t1 + (1 - a) * t2
            else:
                bits, t = b1.copy(), t1
            bits = bits ^ (rng.random(n_bits) < p_mut)
            if not bits.any():
                bits[rng.integers(n_bits)] = True
            t = float(np.clip(t + rng.normal(0, 0.03), T_LOW, T_HIGH))
            new.append((bits, t))
        pop = new
        fit = [score(c) for c in pop]

    best = int(np.argmax(fit))
    history.append((fit[best], float(np.mean(fit))))
    return pop[best][0].astype(bool), pop[best][1], fit[best], history
