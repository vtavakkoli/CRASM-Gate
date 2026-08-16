"""Publication-grade evaluation utilities for Agentic-ISynKGR.

This package deliberately keeps research protocols separate from the canonical
single-realization benchmark so historical paper results remain reproducible.
"""

from .seeding import SeedBundle, make_seed_plan
from .statistics import ConfidenceInterval, mean_ci

__all__ = ["ConfidenceInterval", "SeedBundle", "make_seed_plan", "mean_ci"]
