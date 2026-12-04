"""The preregistered world-level t interval for every contributing world count."""
from functools import lru_cache
from math import atan, cos, pi, sin, sqrt
from statistics import mean, stdev

from measurement_audit.statistics import paired_contrasts as prior_pairs, world_interval as prior_interval


def cosine_integral(angle, power):
    """Integral of cos(x)**power from zero to angle for integer power >= 0."""
    value = sin(angle) if power % 2 else angle
    for n in range(2 + power % 2, power + 1, 2):
        value = sin(angle) * cos(angle)**(n-1) / n + (n-1) * value / n
    return value


@lru_cache
def t975(df):
    if type(df) is not int or df < 1:
        raise ValueError("Positive integer degrees of freedom required")
    # Substituting t=sqrt(df)*tan(angle) gives the exact integer-df t CDF.
    power = df - 1
    normalizer = cosine_integral(pi / 2, power)
    lo, hi = 0.0, 16.0
    for _ in range(52):
        mid = (lo + hi) / 2
        cdf = .5 + .5 * cosine_integral(atan(mid / sqrt(df)), power) / normalizer
        if cdf < .975:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def with_t_interval(result):
    means = list(result["world_means"].values())
    if len(means) >= 2:
        half = t975(len(means) - 1) * stdev(means) / sqrt(len(means))
        center = mean(means)
        result["t95"] = [center - half, center + half]
    return result


def world_interval(rows, value, **kwargs):
    return with_t_interval(prior_interval(rows, value, **kwargs))


def paired_contrasts(rows, left, right, **kwargs):
    return with_t_interval(prior_pairs(rows, left, right, **kwargs))
