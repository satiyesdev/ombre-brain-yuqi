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

    async def test_missing_or_mismatched_source(self):
        for result in (None, {"id": "different"}):
            self.manager.get.return_value = result
            with self.assertRaisesRegex(ToolInputError, "source_bucket"):
                await hold.dispatch("synthetic", feel=True, source_bucket="missing")
        self.manager.create.assert_not_awaited()
