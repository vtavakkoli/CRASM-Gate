"""Backward-compatible hybrid module facade.

Tests and legacy callers monkeypatch symbols from this module directly.
Keep this facade stateful so monkeypatches continue to affect pipeline execution
without leaking those temporary overrides into the canonical adaptive module.
"""

from __future__ import annotations

from typing import Any

import isynkgr.pipeline.adaptive_candidate_ranker as _acr

TranslatorConfig = _acr.TranslatorConfig
Mode = _acr.Mode
AdaptiveCandidateRankerPipeline = _acr.AdaptiveCandidateRankerPipeline

# Backward-compatible mutable alias that tests and legacy callers may monkeypatch.
ADAPTERS = _acr.ADAPTERS


class HybridPipeline(_acr.AdaptiveCandidateRankerPipeline):
    def run(self, *args: Any, **kwargs: Any):
        """Run with facade overrides while restoring canonical module state.

        Historically this facade assigned ``_acr.ADAPTERS = ADAPTERS`` and left
        that assignment in place. A test (or caller) that temporarily replaced
        ``hybrid.ADAPTERS`` therefore permanently replaced the canonical adapter
        registry as a side effect. Later translations could then fail with
        ``KeyError`` for standards such as ``iso15926``.

        Preserve the backward-compatible monkeypatch surface, but scope the
        override to this call and restore the exact previous registry in a
        ``finally`` block, including when the pipeline raises.
        """

        previous_adapters = _acr.ADAPTERS
        _acr.ADAPTERS = ADAPTERS
        try:
            return super().run(*args, **kwargs)
        finally:
            _acr.ADAPTERS = previous_adapters


__all__ = ["AdaptiveCandidateRankerPipeline", "HybridPipeline", "TranslatorConfig", "Mode", "ADAPTERS"]
