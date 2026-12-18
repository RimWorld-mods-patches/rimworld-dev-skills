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

## Savegame

No savegame: it happens on any new colony.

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

    def test_savegame_section_is_required_and_filled(self):
        without = GOOD.replace("## Savegame\n\nNo savegame: it happens on any new colony.\n\n", "")
        self.assertTrue(any(p.startswith("savegame: add") for p in problems(without)))
        empty = GOOD.replace("No savegame: it happens on any new colony.\n", "")
        self.assertTrue(any(p.startswith("savegame: describe") for p in problems(empty)))

    def test_workshop_ids_are_linked(self):
        bare = GOOD + "\n## Environment\n\n1. Harmony (`brrainz.harmony`), Workshop 2009463077\n"
        self.assertTrue(any(p.startswith("mods: link the Workshop item") for p in problems(bare)))
        linked = GOOD + ("\n## Environment\n\n1. Harmony (`brrainz.harmony`), Workshop "
                         "[2009463077](https://steamcommunity.com/sharedfiles/filedetails/?id=2009463077)\n")
        self.assertEqual([], problems(linked))

    def test_our_multiplayer_builds_need_a_release_link_and_file_name(self):
        for package in ("rwmt.Multiplayer", "rwmt.MultiplayerCompatibility"):
            with self.subTest(package=package):
                bare = GOOD + f"\n## Environment\n\n1. Multiplayer (`{package}`), build 20261206+457e0f2\n"
                self.assertTrue(any(p.startswith(f"mods: for `{package}`") for p in problems(bare)))
                release = ("[integration release](https://github.com/RimWorld-mods-patches/"
                           "Multiplayer/releases/tag/integration-latest)")
                no_file = bare.rstrip("\n") + f": from the {release}\n"
                self.assertTrue(any(p.startswith(f"mods: for `{package}`") for p in problems(no_file)))
                direct = bare.rstrip("\n") + (", [download](https://github.com/RimWorld-mods-patches/"
                                               "Multiplayer/releases/download/integration-latest/x.zip)\n")
                self.assertTrue(any(p.startswith(f"mods: for `{package}`") for p in problems(direct)))
                linked = no_file.rstrip("\n") + ", download `Multiplayer-mod-integration.20261206+457e0f2.zip`\n"
                self.assertEqual([], problems(linked))

    def test_attribution(self):
        for line in ("Generated with Claude Code", "Requested by someone", "— Claude, Multica agent"):
            with self.subTest(line=line):
                found = problems(GOOD + "\n" + line + "\n")
                self.assertTrue(any(p.startswith("attribution:") for p in found))


if __name__ == "__main__":
    unittest.main()
