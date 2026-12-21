"""Catch links that would break when publishing from a clean checkout."""

import re
import unittest
from pathlib import Path
from urllib.parse import unquote


class TestDocs(unittest.TestCase):
    def test_internal_links(self):
        root = Path(__file__).resolve().parents[1]
        for folder in [
            root,
            root / "docs",
            root / "examples",
            root / "examples/profiles",
            root / "docs/agent",
            root / "examples/sorghum",
            root / "examples/sorghum/docs",
        ]:
            for p in folder.glob("*.md"):
                for link in re.findall(r"\]\(([^)]+)\)", p.read_text()):
                    if not link.startswith(("https://", "#")):
                        target = (p.parent / unquote(link.split("#")[0])).resolve()
                        self.assertTrue(
                            target.is_relative_to(root) and target.exists(),
                            f"{p.name} links to {link}",
                        )
