"""CRASM public compatibility facade.

CRASM = Constraint- and Role-Aware Semantic Mapping.

The implementation currently lives in the historical ``isynkgr`` package so
published artifacts and existing imports remain reproducible. New code should
prefer importing the public API from ``crasm``.
"""

from isynkgr.pipeline.adaptive_candidate_ranker import TranslatorConfig
from isynkgr.translator import Translator

__all__ = ["Translator", "TranslatorConfig"]
