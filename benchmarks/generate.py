#!/usr/bin/env python3
"""Write reproducible benchmark datasets: generate.py SHAPE FACTS OUTPUT [SEED]."""
import random
import sys

shape, size, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
people = max(size // 4, 10)


def person():
    return f"p{rng.randrange(people)}"


def fact():
    if shape == "uniform":  # evenly spread values
        return f"(R{rng.randrange(4)} {person()} v{rng.randrange(40)})"
    if shape == "hub":  # a few values take most of the facts
        return f"(likes {person()} h{min(int(rng.paretovariate(0.8)), 200)})"
    if shape == "chain":  # predicates that join end to end
        kind = rng.randrange(3)
        if kind == 0:
            return f"(worksAt {person()} c{rng.randrange(60)})"
        if kind == 1:
            return f"(locatedIn c{rng.randrange(size // 10 + 60)} t{rng.randrange(20)})"
        return f"(inRegion t{rng.randrange(size // 10 + 20)} g{rng.randrange(5)})"
    if shape == "nested":  # compound arguments
        return (f"(event {person()} (at city{rng.randrange(25)} "
                f"(year y{rng.randrange(10)})) k{rng.randrange(8)})")
    raise SystemExit(f"unknown shape: {shape}")


facts = set()
while len(facts) < size:
    facts.add(fact())
with open(out, "w") as stream:
    stream.write("\n".join(sorted(facts)) + "\n")