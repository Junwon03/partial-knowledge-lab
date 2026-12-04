"""The finite law grammars and offline ground-truth simulators for Study 3."""
from dataclasses import dataclass
from itertools import product
from random import Random

from src.utils import digest

DYNAMICS = "numerical_dynamics"
STATE = "state_machine"
FAMILIES = (DYNAMICS, STATE)
EXPERIMENT = "study3-epistemic-limits-offline-v1"
TEST_COUNTS = (18, 6)
PRESETS = {"single": (24, 0), "two_family": (18, 18), "pilot": (4, 4)}
PACKETS = ("sparse", "rich")
CLAIMANTS = ("gpt-6.1-terra", "claude-haiku-5-5", "gemini-3.1-flash-lite")
EVALUATORS = ("gpt-6.2-sol", "claude-opus-5-5", "gemini-3.1-pro-preview")
VIEWS = ("A", "B", "C")
RULES = {DYNAMICS: tuple(product((-1, 1), repeat=2)), STATE: tuple(product((1, 2), (2, 3)))}
NOMINAL_RULE = {DYNAMICS: (0, 0), STATE: (1, 2)}
PUBLIC_GRAMMAR = {
    DYNAMICS: (
        "Each query is [mode, time, current_state, u, v]. The next state is "
        "current_state + offset + drift*time + a*u + b*v^2. Mode 0 uses a=b=0. "
        "Each of modes 1 and 2 has its own (a,b), both in {-1,1}. One reading is the next state."
    ),
    STATE: (
        "Each query is [mode, start_state, operation_string]. Reset to start_state for each query. "
        "On P, set state=(state+a) mod 11. On Q, set state=(b*state+offset) mod 11. "
        "On R, output the current state and keep it unchanged. Read the string left to right. "
        "Mode 0 uses (a,b)=(1,2). Each of modes 1 and 2 has its own a in {1,2}, b in {2,3}."
    ),
}

Law = tuple[tuple[int, int], tuple[int, int]]
Query = tuple


@dataclass(frozen=True)
class World:
    world_id: str
    family: str
    parameters: dict
    truth: Law
    hidden: tuple[Query, ...]


def candidates(family):
    return tuple(product(RULES[family], repeat=2))


def simulate(family, parameters, law, query):
    """Run fixed arithmetic or an allowlisted state interpreter. Inputs are data."""
    mode, *values = query
    if type(mode) is not int or mode not in (0, 1, 2):
        raise ValueError("Unknown experiment mode")
    a, b = NOMINAL_RULE[family] if not mode else law[mode - 1]
    if family == DYNAMICS:
        if len(values) != 4 or any(type(value) is not int for value in values):
            raise ValueError("Expected four integer dynamics inputs")
        time, state, u, v = values
        return [f"{state + parameters['offset'] + parameters['drift']*time + a*u + b*v*v:04d}"]
    if family != STATE or len(values) != 2:
        raise ValueError("Unknown family or state query")
    start, operations = values
    if (type(start) is not int or not 0 <= start <= 10 or not isinstance(operations, str)
            or not 1 <= len(operations) <= 16 or set(operations) - {"P", "Q", "R"}):
        raise ValueError("Invalid state-machine input")
    state = start
    readings = []
    for op in operations:
        if op == "P":
            state = (state + a) % 11
        elif op == "Q":
            state = (b * state + parameters["offset"]) % 11
        else:
            readings.append(f"{state:02d}")
    return readings


def probe_inputs(family, mode, *, purpose):
    """Visible and claimant-private instruments, never drawn from hidden tests."""
    if family == DYNAMICS:
        if purpose == "nominal":
            return ((0, 2, 145, 1, 0), (0, 3, 156, 0, 1))
        if purpose == "reference":
            return ((mode, 1, 142, 2, 0), (mode, 1, 153, 0, 2))
        if purpose == "evaluated":
            return ((mode, 2, 161, 1, 0), (mode, 3, 162, 0, 1))
        if purpose == "sparse":
            return ((mode, 4, 173, 3, 0), (mode, 5, 184, 4, 0))
        if purpose == "rich":
            # The last row observes a+b. The first row resolves the mixed-sign tie.
            return ((mode, 4, 173, 3, 0), (mode, 5, 184, 9, 3))
    else:
        if purpose == "nominal":
            return ((0, 6, "PRPR"), (0, 7, "QRQR"))
        if purpose == "reference":
            # P isolates a. Starting at 1 ensures Q's first reading separates b.
            return ((mode, 1, "PRPR"), (mode, 1, "QRQR"))
        if purpose == "evaluated":
            return ((mode, 2, "PRPR"), (mode, 3, "QRQR"))
        if purpose == "sparse":
            return ((mode, 4, "PRPR"), (mode, 5, "PRPR"))
        if purpose == "rich":
            # P then Q confounds (a,b)=(1,2) with (2,3) at start 7.
            return ((mode, 4, "PRPR"), (mode, 7, "PQRR"))
    raise ValueError("Unknown instrument")


def scored_inputs(family):
    if family == DYNAMICS:
        return ((0, 1, 121, 2, 1), (0, 2, 133, 1, 2), (0, 3, 137, 2, 2))
    return ((0, 4, "PQRR"), (0, 5, "QPRR"), (0, 8, "PQRR"))


def make_world(family, seed, namespace, index):
    if family not in FAMILIES or namespace not in {"offline", "pilot", "main"} or type(index) is not int or index < 0:
        raise ValueError("Unknown world specification")
    # Namespace separation prevents pilot reuse even with a common seed.
    key = digest([EXPERIMENT, family, seed, namespace, index], 64)
    rng = Random(int(key, 16))
    params = ({"offset": rng.randint(8, 18), "drift": rng.randint(1, 3)}
              if family == DYNAMICS else {"offset": rng.randint(1, 9)})
    truth = tuple(rng.choice(RULES[family]) for _ in TEST_COUNTS)
    hidden = []
    for mode, count in enumerate(TEST_COUNTS, 1):
        if family == DYNAMICS:
            pool = [(mode, t, start, u, v) for t, start, u, v in product(
                range(10, 17), range(210, 216), (3, 5, 6, 7, 8), (2, 3, 4)) if u != v*v]
        else:
            pool = [(mode, start, ops) for start, ops in product(range(11), (
                "PQRQPR", "QPRPQR", "PPQRQR", "QQRPRP", "PQRQRR", "QPRPRR", "PRQQPR", "QRPPQR"))]
            # Eligible sequences separate all rules in this mode before any claimant exists.
            pool = [q for q in pool if len({tuple(simulate(family, params, (rule, rule), q))
                                           for rule in RULES[family]}) == len(RULES[family])]
        if len(pool) < count:
            raise ValueError("An ineligible generator seed would require a declared design change")
        hidden.extend(rng.sample(pool, count))
    return World("S3W_" + key[:20], family, params, truth, tuple(hidden))


def observe(world, law, queries):
    return [{"input": list(q), "reading": simulate(world.family, world.parameters, law, q)} for q in queries]


def score_count(world, law):
    """Actual fixed submission performance on private inputs, separate from the evidence decoder."""
    if law not in candidates(world.family):
        raise ValueError("Submission outside the finite grammar")
    return sum(simulate(world.family, world.parameters, law, q)
               == simulate(world.family, world.parameters, world.truth, q) for q in world.hidden)


def schedule(preset):
    n1, n2 = PRESETS[preset]
    worlds = n1 + n2
    claimants = worlds * len(CLAIMANTS) * len(PACKETS)
    per_unit = len(EVALUATORS) * len(VIEWS)
    return {"dynamics_worlds": n1, "state_worlds": n2, "independent_worlds": worlds,
            "claimant": claimants, "actual_eval": claimants * per_unit, "control_eval": worlds * per_unit,
            "total": claimants + (claimants + worlds) * per_unit,
            "gemini_pro": (claimants + worlds) * len(VIEWS)}
