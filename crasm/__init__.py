"""Public API for CRASM and CRASM-Gate.

CRASM = Constraint- and Role-Aware Semantic Mapping.

``CRASM`` is the deterministic method. ``CRASM-Gate`` is the complete
model-assisted framework that selectively invokes a bounded LLM only for
uncertain or disagreeing cases, followed by deterministic validation.

The implementation currently lives in the historical ``isynkgr`` namespace so
published artifacts and existing imports remain reproducible. New code should
import from ``crasm``.
"""

from crasm.modes import CRASM_GATE_MODE, CRASM_MODE, PUBLIC_MODES
from isynkgr.pipeline.adaptive_candidate_ranker import TranslatorConfig
from isynkgr.translator import Translator

__all__ = [
    "CRASM_GATE_MODE",
    "CRASM_MODE",
    "PUBLIC_MODES",
    "Translator",
    "TranslatorConfig",
]
