from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

_MAX_SEED = 2_147_483_647


@dataclass(frozen=True)
class SeedBundle:
    replicate: int
    generation_seed: int
    hard_negative_seed: int
    llm_seed: int
    split_seed: int

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


def _derive(master_seed: int, replicate: int, stream: str) -> int:
    material = f"Agentic-ISynKGR:{master_seed}:{replicate}:{stream}".encode("utf-8")
    digest = hashlib.sha256(material).digest()
    return int.from_bytes(digest[:8], "big") % (_MAX_SEED - 1) + 1


def make_seed_plan(master_seed: int = 2026, replicates: int = 30) -> list[SeedBundle]:
    if replicates <= 0:
        raise ValueError("replicates must be positive")
    return [
        SeedBundle(
            replicate=index,
            generation_seed=_derive(master_seed, index, "generation"),
            hard_negative_seed=_derive(master_seed, index, "hard-negative"),
            llm_seed=_derive(master_seed, index, "llm"),
            split_seed=_derive(master_seed, index, "split"),
        )
        for index in range(replicates)
    ]


def fingerprint_files(paths: Iterable[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted((Path(p) for p in paths), key=lambda p: p.as_posix()):
        digest.update(path.as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()
