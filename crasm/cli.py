"""CRASM command-line entry points.

These wrappers intentionally delegate to the historical ``isynkgr`` namespace
while CRASM is the public project name.
"""

from isynkgr.cli import gen_samples_main, run_bench_cli, translate_cli

__all__ = ["translate_cli", "run_bench_cli", "gen_samples_main"]
