"""Offline regression cases for the Yuqi branch."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from errors import ToolInputError
from tools import _runtime as rt, hold


class FeelTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.manager = AsyncMock()
        self.manager.create.return_value = "new-feel"
        self.manager.get.return_value = {"id": "source"}
        self.enterContext(patch.multiple(rt, bucket_mgr=self.manager,
                                        mark_op=None, config={},
                                        decay_engine=SimpleNamespace(ensure_started=AsyncMock())))

    async def test_standalone(self):
        for source in ("", None, "  "):
            self.manager.reset_mock()
            result = await hold.dispatch("synthetic", feel=True, source_bucket=source)
            self.assertIn("new-feel", result)
            self.manager.create.assert_awaited_once()
            self.assertEqual(self.manager.create.await_args.kwargs["triggered_by"], "")
            self.manager.get.assert_not_awaited()

    async def test_linked(self):
        await hold.dispatch("synthetic", feel=True, source_bucket=" source ", valence=0.7)
        self.assertEqual(self.manager.create.await_args.kwargs["triggered_by"], "source")
        self.manager.update.assert_not_awaited()

    async def test_already_digested_source_unchanged(self):
        metadata = {"digested": True, "model_valence": 0.2}
        self.manager.get.return_value["metadata"] = metadata
        await hold.dispatch("synthetic", feel=True, source_bucket="source", valence=0.9)
        self.manager.update.assert_not_awaited()
        self.assertEqual(metadata, {"digested": True, "model_valence": 0.2})

    async def test_missing_or_mismatched_source(self):
        for result in (None, {"id": "different"}):
            self.manager.get.return_value = result
            with self.assertRaisesRegex(ToolInputError, "source_bucket"):
                await hold.dispatch("synthetic", feel=True, source_bucket="missing")
        self.manager.create.assert_not_awaited()


class WitnessTests(unittest.TestCase):
    def test_beijing_rollover(self):
        from datetime import datetime, timezone
        from tools.i import core

        for hour, minute, day in [(15, 59, 19), (16, 0, 20), (23, 59, 20)]:
            instant = datetime(2026, 12, 19, hour, minute, tzinfo=timezone.utc)
            with patch.object(core, "datetime") as clock:
                clock.now.side_effect = lambda tz: instant.astimezone(tz)
                self.assertEqual(core._dream_day(), f"2026-12-{day}")

    def test_old_dates_are_not_converted(self):
        from tools.i.core import dream_dates

        self.assertEqual(dream_dates({"i_dream_dates": ["2026-12-18", "2026-12-18"]}),
                         ["2026-12-18"])


class UpdateTests(unittest.TestCase):
    def test_configurable_source(self):
        from web import meta

        with patch.object(meta.sh, "config", {}):
            source = meta._update_source()
            self.assertEqual(source, {"repo": "satiyesdev/ombre-brain-yuqi",
                                      "ref": "yuqi/v0.3-c1", "channel": "branch"})
            self.assertTrue(meta._update_repo_allowed(source["repo"]))
        override = {"repo": "example/project", "ref": "custom/branch", "channel": "release"}
        with patch.object(meta.sh, "config", {"update": override}):
            self.assertEqual(meta._update_source(), override)
