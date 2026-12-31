"""Unit tests for Gemini 4+ enforcement, 503/504 backoff, exhausted model tracking, and chunking."""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from google.genai import errors as genai_errors

from wiki_pipeline.config import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GEMINI_TIMEOUT_MS,
    MIN_GEMINI_TIMEOUT_MS,
    PROJECT_ROOT,
    SERIES_4_FALLBACK_MODELS,
    PipelineConfig,
    validate_gemini_4_plus_model,
)
from wiki_pipeline.writer import (
    GeminiSectionWriter,
    _format_api_error,
    _is_daily_quota_error,
    split_into_sections,
)


class _DummyResponse:
    def __init__(self, text: str) -> None:
        self.text = text
        self.candidates = []


class Gemini4PolicyTests(unittest.TestCase):
    """Verify strict Gemini 4+ policy enforcement across config, writer, and workflow YAML."""

    def test_rejects_gemini_3_flash_flash_lite_and_redundant_helium_alias(self) -> None:
        bad_models = (
            "",
            "gemini-helium",
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
            "gemini-3-pro",
            "gemini-3.5-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
            "gemini-4-flash",
        )
        for bad in bad_models:
            with self.assertRaises(ValueError, msg=f"Should reject model: {bad!r}"):
                validate_gemini_4_plus_model(bad)
            with self.assertRaises(ValueError):
                PipelineConfig(model=bad)
            with self.assertRaises(ValueError):
                GeminiSectionWriter(api_key="dummy-key", model=bad)

        with self.assertRaises(ValueError):
            GeminiSectionWriter(
                api_key="dummy-key",
                model="gemini-4-helium",
                fallback_models=("gemini-4-helium", "gemini-3.5-flash-lite"),
            )

    def test_accepts_gemini_4_and_future_gemini_5_models(self) -> None:
        self.assertEqual(DEFAULT_GEMINI_MODEL, "gemini-4-helium")
        self.assertEqual(SERIES_4_FALLBACK_MODELS, ("gemini-4-helium", "gemini-4-hydrogen"))
        self.assertNotIn("gemini-helium", SERIES_4_FALLBACK_MODELS)

        for good in ("gemini-4-helium", "gemini-4-hydrogen", "models/gemini-4-helium", "gemini-5-pro"):
            self.assertTrue(validate_gemini_4_plus_model(good).startswith("gemini-"))

        cfg = PipelineConfig(model="gemini-5-pro")
        self.assertEqual(cfg.model, "gemini-5-pro")

    def test_timeout_minimum_180s(self) -> None:
        self.assertGreaterEqual(DEFAULT_GEMINI_TIMEOUT_MS, 180_000)
        self.assertEqual(MIN_GEMINI_TIMEOUT_MS, 180_000)
        w = GeminiSectionWriter(api_key="dummy-key", request_timeout_ms=60_000)
        self.assertGreaterEqual(w.request_timeout_ms, 180_000)

    def test_exhausted_429_models_never_loop_and_stop_when_all_exhausted(self) -> None:
        w = GeminiSectionWriter(
            api_key="dummy-key",
            model="gemini-4-helium",
            delay_seconds=0.0,
            max_retries=4,
            fallback_models=("gemini-4-helium", "gemini-4-hydrogen"),
        )
        calls: list[str] = []

        def fake_gen(*, model: str, contents: str, config: object) -> _DummyResponse:
            calls.append(model)
            if model == "gemini-4-helium":
                raise genai_errors.ClientError(
                    429,
                    {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded free_tier perday"}},
                )
            return _DummyResponse("ترجمه")

        w.client.models.generate_content = fake_gen  # type: ignore[method-assign]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(w._call_model("p1"), "ترجمه")
            self.assertEqual(w._call_model("p2"), "ترجمه")

        self.assertEqual(calls, ["gemini-4-helium", "gemini-4-hydrogen", "gemini-4-hydrogen"])

        def fail_both(*, model: str, contents: str, config: object) -> _DummyResponse:
            calls.append(model)
            raise genai_errors.ClientError(
                429,
                {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "exceeded your current quota"}},
            )

        w.client.models.generate_content = fail_both  # type: ignore[method-assign]
        with self.assertRaises(genai_errors.ClientError) as ctx, redirect_stdout(io.StringIO()):
            w._call_model("p3")
        self.assertTrue(_is_daily_quota_error(ctx.exception))

        # Calling again when both are exhausted raises immediately without re-invoking generate_content
        prev_len = len(calls)
        with self.assertRaises(genai_errors.ClientError):
            w._call_model("p4")
        self.assertEqual(len(calls), prev_len)

    def test_progressive_backoff_on_503_504_before_fallback(self) -> None:
        w = GeminiSectionWriter(
            api_key="dummy-key",
            model="gemini-4-helium",
            delay_seconds=0.0,
            max_retries=5,
            fallback_models=("gemini-4-helium", "gemini-4-hydrogen"),
        )
        calls: list[str] = []
        sleeps: list[float] = []

        def fake_gen(*, model: str, contents: str, config: object) -> _DummyResponse:
            calls.append(model)
            if model == "gemini-4-helium":
                raise genai_errors.ServerError(
                    504,
                    {"error": {"code": 504, "status": "DEADLINE_EXCEEDED", "message": "Deadline expired"}},
                )
            return _DummyResponse("خروجی سالم")

        w.client.models.generate_content = fake_gen  # type: ignore[method-assign]
        with (
            patch("wiki_pipeline.writer.time.sleep", side_effect=lambda s: sleeps.append(s)),
            redirect_stdout(io.StringIO()),
        ):
            out = w._call_model("hello")

        self.assertEqual(out, "خروجی سالم")
        # 1 initial + 3 retries on gemini-4-helium -> switches cleanly to gemini-4-hydrogen
        self.assertEqual(calls, ["gemini-4-helium"] * 4 + ["gemini-4-hydrogen"])
        self.assertEqual(len(sleeps), 3)
        self.assertGreaterEqual(sleeps[0], 15.0)
        self.assertGreaterEqual(sleeps[1], 35.0)
        self.assertGreaterEqual(sleeps[2], 60.0)
        self.assertIn(
            "ServerError(504",
            _format_api_error(
                genai_errors.ServerError(504, {"error": {"code": 504, "status": "DEADLINE_EXCEEDED"}})
            ),
        )

    def test_smart_chunking_small_single_call_and_heavy_balanced_split(self) -> None:
        w = GeminiSectionWriter(api_key="dummy-key", delay_seconds=0.0)

        small_doc = "Intro prose.\n\n== Usage ==\nShort usage guide.\n\n== Crafting ==\nCrafting details."
        small_plan = [p for p in w.plan_section_requests(small_doc) if p["kind"] == "llm"]
        self.assertEqual(len(small_plan), 1)

        para = "This is a detailed technical sentence explaining Minecraft redstone behavior in full.\n\n"
        huge_single_section = "== Mechanics ==\n" + (para * 100)
        self.assertGreater(len(huge_single_section), 8000)

        parts = split_into_sections(huge_single_section)
        self.assertGreaterEqual(len(parts), 2)
        for part in parts:
            self.assertLessEqual(len(part), 5300)

        heavy_plan = [p for p in w.plan_section_requests(huge_single_section) if p["kind"] == "llm"]
        self.assertGreaterEqual(len(heavy_plan), 2)

    def test_workflow_uses_gemini_4_only_and_enables_schedules(self) -> None:
        yml = (PROJECT_ROOT / ".github" / "workflows" / "wiki_sync.yml").read_text(encoding="utf-8")
        active = [l for l in yml.splitlines() if l.strip() and not l.strip().startswith("#")]
        joined = "\n".join(active)
        self.assertIn("gemini-4-helium", joined)
        self.assertNotIn("gemini-3", joined.lower())
        self.assertNotIn("flash", joined.lower())
        self.assertNotIn("gemini-helium", joined)
        self.assertIn("schedule:", joined)
        self.assertIn("'45 8 * * *'", joined)
        self.assertIn("'30 5 * * *'", joined)
        self.assertIn("workflow_dispatch:", joined)


if __name__ == "__main__":
    unittest.main()
