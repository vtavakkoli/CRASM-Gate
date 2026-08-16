from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass
from typing import Iterable

# Two-sided 95% Student-t critical values for 1..30 degrees of freedom.
_T_975 = (
    0.0,
    12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262,
    2.228, 2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101,
    2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052,
    2.048, 2.045, 2.042,
)


@dataclass(frozen=True)
class ConfidenceInterval:
    n: int
    mean: float
    std: float
    confidence: float
    lower: float | None
    upper: float | None
    half_width: float | None
    method: str

    def to_dict(self) -> dict:
        return asdict(self)


def _critical_95(df: int) -> float:
    if df <= 0:
        raise ValueError("degrees of freedom must be positive")
    if df < len(_T_975):
        return _T_975[df]
    # At publication-scale n>31, the normal approximation is already close.
    return 1.959963984540054


def mean_ci(values: Iterable[float], confidence: float = 0.95) -> ConfidenceInterval:
    """Return a two-sided confidence interval over independent replicate values.

    Confidence intervals must be computed from replicate-level metrics (for
    example, one mean F1 per independently generated benchmark), not by treating
    individual rows from the same benchmark realization as independent samples.
    """

    samples = [float(value) for value in values]
    if not samples:
        raise ValueError("at least one value is required")
    if not math.isclose(confidence, 0.95, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("the research harness currently supports 95% confidence intervals only")

    mean = statistics.fmean(samples)
    if len(samples) == 1:
        return ConfidenceInterval(
            n=1,
            mean=mean,
            std=0.0,
            confidence=confidence,
            lower=None,
            upper=None,
            half_width=None,
            method="unavailable-single-replicate",
        )

    std = statistics.stdev(samples)
    half_width = _critical_95(len(samples) - 1) * std / math.sqrt(len(samples))
    return ConfidenceInterval(
        n=len(samples),
        mean=mean,
        std=std,
        confidence=confidence,
        lower=mean - half_width,
        upper=mean + half_width,
        half_width=half_width,
        method="student-t",
    )
