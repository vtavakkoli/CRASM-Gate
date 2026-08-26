from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

from isynkgr.canonical.schemas import TranslationResult
from isynkgr.llm.ollama import OllamaClient
from isynkgr.pipeline.adaptive_candidate_ranker import (
    ADAPTERS,
    AdaptiveCandidateRankerPipeline,
    Mode,
    TranslatorConfig,
)
from isynkgr.retrieval.graphrag import GraphRAGRetriever
from isynkgr.rules.engine import RuleEngine

_STANDARD_ALIASES = {
    "opc ua": "opcua",
    "opc-ua": "opcua",
    "opcua": "opcua",
    "aas": "aas",
    "asset administration shell": "aas",
    "iec 61499": "iec61499",
    "iec-61499": "iec61499",
    "iec61499": "iec61499",
    "ieee 1451": "ieee1451",
    "ieee-1451": "ieee1451",
    "ieee1451": "ieee1451",
    "iso 15926": "iso15926",
    "iso-15926": "iso15926",
    "iso15926": "iso15926",
}

# Public modes intentionally describe the scientific methods rather than their
# historical implementation strategy IDs.
_PUBLIC_MODE_ALIASES: dict[str, Mode] = {
    "crasm": "agentic_interpreter",
    "crasm_gate": "adaptive_candidate_ranker",
    "crasm-gate": "adaptive_candidate_ranker",
}

_DEPRECATED_PUBLIC_MODE_ALIASES: dict[str, str] = {
    "crasm_llm": "crasm_gate",
    "crasm+llm": "crasm_gate",
}


class Translator:
    """Public translation facade for CRASM and CRASM-Gate.

    **CRASM** is the deterministic Constraint- and Role-Aware Semantic Mapping
    method. **CRASM-Gate** is the complete model-assisted framework: it preserves
    CRASM's deterministic retrieval, rules, role-aware interpretation, ranking,
    repair, and validation path, and selectively invokes a bounded LLM only when
    the deterministic evidence is uncertain or disagrees.

    Historical implementation identifiers remain accepted only to reproduce
    previously published artifacts and scripts.
    """

    def __init__(
        self,
        config: TranslatorConfig | None = None,
        *,
        pipeline: AdaptiveCandidateRankerPipeline | None = None,
    ) -> None:
        self.config = config or TranslatorConfig()
        self.pipeline = pipeline or AdaptiveCandidateRankerPipeline(
            llm=OllamaClient(model=self.config.model_name),
            retriever=GraphRAGRetriever(),
            rules=RuleEngine(),
        )

    @staticmethod
    def supported_standards() -> tuple[str, ...]:
        """Return canonical standard identifiers accepted by CRASM."""

        return tuple(sorted(ADAPTERS))

    @staticmethod
    def supported_public_modes() -> tuple[str, ...]:
        """Return the stable publication-facing method names."""

        return ("crasm", "crasm_gate")

    @classmethod
    def normalize_standard(cls, standard: str) -> str:
        """Normalize a human-friendly standard name to its canonical identifier."""

        normalized = " ".join(str(standard or "").strip().lower().split())
        canonical = _STANDARD_ALIASES.get(normalized, normalized.replace("_", ""))
        if canonical not in ADAPTERS:
            supported = ", ".join(cls.supported_standards())
            raise ValueError(f"Unsupported standard '{standard}'. Supported standards: {supported}")
        return canonical

    @staticmethod
    def _load_source(source: str | bytes | dict[str, Any]) -> str | bytes | dict[str, Any]:
        if isinstance(source, str):
            try:
                candidate = Path(source)
                if candidate.is_file():
                    return candidate.read_bytes()
            except OSError:
                # A long textual payload may not be a valid filesystem path.
                # Treat it as source content rather than failing during path probing.
                pass
        return source

    @staticmethod
    def _config_with_flags(config: TranslatorConfig, flags: dict[str, bool]) -> TranslatorConfig:
        return TranslatorConfig(
            model_name=config.model_name,
            seed=config.seed,
            max_repair_iterations=config.max_repair_iterations,
            enable_vector_retrieval=config.enable_vector_retrieval,
            component_flags=flags,
        )

    @classmethod
    def _resolve_mode(cls, mode: str, config: TranslatorConfig) -> tuple[Mode, TranslatorConfig]:
        requested = str(mode or "crasm").strip().lower()
        replacement = _DEPRECATED_PUBLIC_MODE_ALIASES.get(requested)
        if replacement:
            warnings.warn(
                f"Mode '{requested}' is deprecated; use '{replacement}' (CRASM-Gate).",
                DeprecationWarning,
                stacklevel=3,
            )
            requested = replacement

        internal_mode = _PUBLIC_MODE_ALIASES.get(requested)
        if internal_mode is None:
            # Preserve legacy/internal modes for exact historical reproducibility.
            internal_mode = requested  # type: ignore[assignment]
            return internal_mode, config

        if requested in {"crasm_gate", "crasm-gate"}:
            flags = dict(config.component_flags or {})
            flags.setdefault("agentic_interpreter", True)
            flags.setdefault("feedback_repair", True)
            flags.setdefault("llm", True)
            return internal_mode, cls._config_with_flags(config, flags)

        # ``agentic_interpreter`` is the historical internal identifier for CRASM's
        # deterministic role-aware path and already enables the required flags.
        return internal_mode, config

    def translate(
        self,
        source_standard: str,
        target_standard: str,
        source_artifact: str | bytes | dict[str, Any],
        mode: str = "crasm",
        config: TranslatorConfig | None = None,
        target_candidates: list[str] | None = None,
    ) -> TranslationResult:
        """Translate one source artifact into a validated candidate mapping.

        Args:
            source_standard: Source standard name or supported alias.
            target_standard: Target standard name or supported alias.
            source_artifact: Path, bytes, textual payload, or parsed dictionary.
            mode: ``crasm`` for the deterministic method or ``crasm_gate`` for
                the gated model-assisted framework. Historical internal strategy
                identifiers remain accepted for reproducibility.
            config: Optional per-call configuration override.
            target_candidates: Optional bounded target-candidate universe.
        """

        cfg = config or self.config
        internal_mode, cfg = self._resolve_mode(mode, cfg)
        source = self.normalize_standard(source_standard)
        target = self.normalize_standard(target_standard)
        raw = self._load_source(source_artifact)
        return self.pipeline.run(
            source,
            target,
            raw,
            mode=internal_mode,
            config=cfg,
            target_candidates=target_candidates,
        )
