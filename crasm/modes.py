"""Stable public execution-mode names for CRASM.

The implementation may retain historical strategy identifiers internally, but users,
reports, and papers should use these public names.
"""

from typing import Final

CRASM_MODE: Final[str] = "crasm"
"""Deterministic Constraint- and Role-Aware Semantic Mapping."""

CRASM_GATE_MODE: Final[str] = "crasm_gate"
"""CRASM-Gate: selectively gated, candidate-constrained model assistance."""

PUBLIC_MODES: Final[tuple[str, str]] = (CRASM_MODE, CRASM_GATE_MODE)

__all__ = ["CRASM_GATE_MODE", "CRASM_MODE", "PUBLIC_MODES"]
