from __future__ import annotations

import isynkgr


def test_public_api_exports_translator_and_config() -> None:
    assert isynkgr.Translator is not None
    assert isynkgr.TranslatorConfig is not None


def test_public_api_reports_supported_standards() -> None:
    assert "opcua" in isynkgr.Translator.supported_standards()
    assert "aas" in isynkgr.Translator.supported_standards()
