#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refine prompts read the personal glossary (31_Speaking/个人语境.md) as the single source."""

import tempfile
import unittest
from pathlib import Path

import refinement_prompt as rp
from text_inbox_prompt import SYSTEM_PROMPT as TEXT_INBOX_PROMPT


GLOSSARY = """---
type: reference
---

# 个人语境词表

说明文字，不应进 prompt。

| 他说的 / 转录出来的 | 指的是 | 备注 |
|---|---|---|
| zero、Zero | **Xero** | 上一家工作单位 |
| Vigma | **Figma** | 并入 |
"""


class GlossaryPromptTest(unittest.TestCase):
    def _write(self, text):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "个人语境.md"
        p.write_text(text, encoding="utf-8")
        return p

    def test_glossary_rows_appended(self):
        s = rp.build_system_prompt(self._write(GLOSSARY))
        self.assertTrue(s.startswith(rp.SYSTEM_PROMPT.rstrip("\n")))
        self.assertIn("| zero、Zero | **Xero** |", s)
        self.assertIn("| Vigma | **Figma** |", s)
        self.assertIn("〔?", s)  # uncertain-mark rule is present
        self.assertNotIn("说明文字", s)  # only table rows, not prose
        self.assertNotIn("type: reference", s)

    def test_no_hardcoded_term_list_left(self):
        self.assertNotIn("Vigma", rp.SYSTEM_PROMPT)
        self.assertNotIn("马泽东", rp.SYSTEM_PROMPT)

    def test_missing_file_falls_back_to_base(self):
        s = rp.build_system_prompt(Path("/nonexistent/个人语境.md"))
        self.assertEqual(s, rp.SYSTEM_PROMPT)

    def test_file_without_table_falls_back(self):
        s = rp.build_system_prompt(self._write("# 空表\n\n没有表格。\n"))
        self.assertEqual(s, rp.SYSTEM_PROMPT)

    def test_text_inbox_base_prompt(self):
        s = rp.build_system_prompt(self._write(GLOSSARY), base_prompt=TEXT_INBOX_PROMPT)
        self.assertTrue(s.startswith(TEXT_INBOX_PROMPT.rstrip("\n")))
        self.assertIn("**Xero**", s)

    def test_real_glossary_file_reads(self):
        from config import PERSONAL_GLOSSARY_PATH
        if not PERSONAL_GLOSSARY_PATH.exists():
            self.skipTest("Obsidian glossary not present on this machine")
        s = rp.build_system_prompt()
        self.assertIn("**Xero**", s)
        self.assertIn("**晨间笔记**", s)


if __name__ == "__main__":
    unittest.main()
