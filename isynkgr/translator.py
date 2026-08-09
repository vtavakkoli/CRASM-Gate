from __future__ import annotations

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


class Translator:
    """Public translation facade for Agentic-ISynKGR.

    The facade keeps file loading, standard-name normalization, and dependency
    construction outside the research pipeline. A pipeline can be injected for
    unit tests or embedding the framework in a larger service.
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
        """Return canonical standard identifiers accepted by the framework."""

        return tuple(sorted(ADAPTERS))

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

    def translate(
        self,
        source_standard: str,
        target_standard: str,
        source_artifact: str | bytes | dict[str, Any],
        mode: Mode = "adaptive_candidate_ranker",
        config: TranslatorConfig | None = None,
        target_candidates: list[str] | None = None,
    ) -> TranslationResult:
        """Translate one source artifact into a validated candidate mapping.

        Args:
            source_standard: Source standard name or supported alias.
            target_standard: Target standard name or supported alias.
            source_artifact: Path, bytes, textual payload, or parsed dictionary.
            mode: Pipeline strategy to execute.
            config: Optional per-call configuration override.
            target_candidates: Optional bounded target-candidate universe.
        """

        cfg = config or self.config
        source = self.normalize_standard(source_standard)
        target = self.normalize_standard(target_standard)
        raw = self._load_source(source_artifact)
        return self.pipeline.run(
            source,
            target,
            raw,
            mode=mode,
            config=cfg,
            target_candidates=target_candidates,
        )
