"""Tests for check_draft.py, the mechanical part of the report-mod-issue rules."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_draft  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]

GOOD = """Title: Replace designator always uses wood

## Summary

The replace tool always builds the new wall from wood.
The player picked steel, so the colony loses wood.

## Steps to reproduce

1. Pick the replace tool and choose steel.
2. Click a wood wall.

## Expected and actual

**Expected:** a steel wall.

**Actual:** a wood wall.

## Evidence

The replace order stores the wrong material.

```
Exception in `Designator_Replace.DesignateSingleCell`: a long technical log line that may run for many many words
```
"""


def problems(text):
    return check_draft.check(text)


class CheckDraftTests(unittest.TestCase):
    def test_good_draft_passes(self):
        self.assertEqual([], problems(GOOD))

    def test_bundled_example_passes(self):
        self.assertEqual([], problems((SKILL / "references/example.md").read_text(encoding="utf-8")))

    def test_template_hints_are_reported(self):
        found = problems((SKILL / "templates/issue.md").read_text(encoding="utf-8"))
        self.assertTrue(any(p.startswith("title:") for p in found))
        self.assertTrue(any(p.startswith("template:") for p in found))

    def test_missing_title_line_is_an_error(self):
        with self.assertRaises(ValueError):
            problems("## Summary\n\nText.\n")

    def test_title_rules(self):
        for title in ("[Bug] Replace designator uses wood", "MP: Self-tend toggle desyncs",
                      "Replace designator uses wood.", "Multiplayer breaks the self-tend toggle",
                      "Self-tend toggle desyncs in MP", "x" * 80):
            with self.subTest(title=title):
                self.assertTrue(problems(GOOD.replace("Replace designator always uses wood", title)))
        ok = GOOD.replace("Replace designator always uses wood",
                          "Self-tend toggle changes only one player's game in multiplayer")
        self.assertEqual([], problems(ok))

    def test_long_sentence_in_plain_section(self):
        long = "The replace tool " + "really " * 20 + "builds wood."
        found = problems(GOOD.replace("The replace tool always builds the new wall from wood.", long))
        self.assertTrue(any(p.startswith("Summary: sentence has") for p in found))

    def test_long_sentence_allowed_after_plain_opening(self):
        tail = "\nThe `Designator_Replace` stores " + "the stuff def " * 10 + "before it checks.\n"
        self.assertEqual([], problems(GOOD + tail))

    def test_evidence_must_open_plainly(self):
        opening = "The replace order " + "very " * 20 + "stores the wrong material."
        found = problems(GOOD.replace("The replace order stores the wrong material.", opening))
        self.assertTrue(any(p.startswith("Evidence: open with") for p in found))

    def test_abbreviations_need_a_first_use_expansion(self):
        found = problems(GOOD.replace("from wood.", "from wood with the DLC."))
        self.assertIn("abbreviation: spell out 'DLC' on first use, for example 'full words (DLC)'", found)
        self.assertEqual([], problems(GOOD.replace(
            "from wood.", "from wood with the downloadable content (DLC). The DLC is old.")))
        self.assertEqual([], problems(GOOD.replace("from wood.", "from wood in MP (Multiplayer).")))

    def test_code_is_exempt(self):
        self.assertEqual([], problems(GOOD.replace("from wood.", "from wood in `NHTSync.API`.")))

    def test_privacy(self):
        for leak in (r"C:\Users\alice\AppData\log.txt", "76561198012345678", "10.0.0.12",
                     "https://multica.ai/issues/1"):
            with self.subTest(leak=leak):
                found = problems(GOOD + "\n```\n" + leak + "\n```\n")
                self.assertTrue(any(p.startswith("privacy:") for p in found))
        self.assertEqual([], problems(GOOD + "\n```\nC:\\Users\\<user>\\AppData\n```\n"))
        self.assertEqual([], problems(GOOD + "\nHarmony version 3.0.5.0 and v1.2.3.4 and version `3.0.5.0`.\n"))

    def test_attribution(self):
        for line in ("Generated with Claude Code", "Requested by someone", "— Claude, Multica agent"):
            with self.subTest(line=line):
                found = problems(GOOD + "\n" + line + "\n")
                self.assertTrue(any(p.startswith("attribution:") for p in found))


if __name__ == "__main__":
    unittest.main()
