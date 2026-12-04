"""Digital-PDF redaction must black out whole-word matches only.

process_pdf places boxes with page.search_for(phrase), which is a case-insensitive
SUBSTRING search over the whole page. A keyword `ren` that matches once as a word
("Ren said") also blacked out "ren" inside "current" and "trend" everywhere on that page.

    .venv/bin/python -m unittest tests.test_pdf_whole_word -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import redact


def _kw_cfg(find_word):
    cfg = dict(redact.DEFAULT_CONFIG)
    cfg["entities"] = []
    cfg["custom_keywords"] = [{"find": find_word, "replace": "[REDACTED]"}]
    return cfg


def _redact_text(text: str, find_word: str) -> str:
    """Write a one-line PDF, redact it for real, return the output page text."""
    import fitz
    doc = fitz.open()
    doc.new_page().insert_text((50, 100), text)
    src = Path(tempfile.mkdtemp()) / "test.pdf"
    doc.save(str(src))
    doc.close()
    dst = src.parent / "redacted" / "test.pdf"
    cfg = _kw_cfg(find_word)
    analyzer, _ = redact.build_analyzer(cfg)
    redact.process_pdf(src, dst, analyzer, cfg, dry_run=False)
    return fitz.open(str(dst))[0].get_text()


class TestPdfWholeWord(unittest.TestCase):
    def test_keyword_not_blacked_out_inside_longer_words(self):
        out = _redact_text("Ren said the current trend holds", "ren")
        self.assertIn("current", out)
        self.assertIn("trend", out)
        self.assertNotIn("Ren ", out)

    def test_keyword_prefix_of_longer_word_kept(self):
        out = _redact_text("Theo studied theology with Theo", "theo")
        self.assertIn("theology", out)
        self.assertNotIn("Theo", out)

    def test_keyword_as_prefix_of_name_kept(self):
        out = _redact_text("Quinn wrote Quinnlan notes", "quinn")
        self.assertIn("Quinnlan", out)
        self.assertNotIn("Quinn ", out)

    def test_keyword_next_to_punctuation_still_redacted(self):
        out = _redact_text("Hi Mira, (Mira) and Mira.", "mira")
        self.assertNotIn("Mira", out)

    def test_multiword_keyword_still_redacted(self):
        out = _redact_text("Talia Vance is here", "Talia Vance")
        self.assertNotIn("Talia", out)
        self.assertNotIn("Vance", out)


if __name__ == "__main__":
    unittest.main()
