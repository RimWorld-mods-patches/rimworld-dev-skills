# Example: Nice Health Tab 1.7 changes settings for one player only

A finished draft from a real finding, the `nice-health-tab` live-test suite in
Multiplayer-Compatibility. The mod has no public repository, so the draft went
to a person to post on the Workshop page. A GitHub version would be the same
text with the repository's template, if it has one.

Notes on choices made here:

- Title: the feature first, the problem second, and `in multiplayer` because
  the bug needs multiplayer.
- Terms explained once: Multiplayer (MP), desync, sync method, tick.
- Steps say which player acts. Code names live only in backticks, mainly in
  Evidence and Cause, which each open with one plain sentence.
- The "Environment" lines come from the installed files: `Version.txt`,
  `About/About.xml`, `PublishedFileId.txt` and the `1.7/Assemblies` folder.
  Workshop IDs are links. Our Multiplayer build links its GitHub release page
  and names the exact file that was tested, so a reviewer can install the same
  mods. Multiplayer Compatibility is left out because this bug does not need it.
- The save is attached, and the Savegame section says what is in it.

---

```markdown
Title: Health tab settings change only one player's game in multiplayer

## Summary

With the Multiplayer (MP) mod on RimWorld 1.7, four health tab controls change one player's game only.
Only the player who clicks sees the change.
The two players' games then stop matching, which MP calls a desync.

## Environment

- RimWorld 1.7.5041 rev1065
- Downloadable content (DLC): none
- Operating system: Windows 11
- Mods, in load order:
  1. Harmony (`brrainz.harmony`), Workshop [2009463077](https://steamcommunity.com/sharedfiles/filedetails/?id=2009463077)
  2. Core
  3. Multiplayer (`rwmt.Multiplayer`), build 20261206+457e0f2: from the [integration release](https://github.com/RimWorld-mods-patches/Multiplayer/releases/tag/integration-latest), download `Multiplayer-mod-integration.20261206+457e0f2.zip`
  4. Nice Health Tab (`Andromeda.NiceHealthTab`), Workshop [3328729902](https://steamcommunity.com/sharedfiles/filedetails/?id=3328729902), `1.7/Assemblies/NiceHediffTab.dll` dated 2026-12-11

## Savegame

The attached `nice-health-tab-self-tend.zip` holds one save made with exactly these mods.
The colony has one colonist and nothing else.
The colonist has self-tend off and one surgery waiting.
Load it in single player to check the mods, or host it to reproduce the bug.

## Steps to reproduce

1. Host: host the attached save as a multiplayer game.
2. Client: join the game.
3. Client: select the colonist and open the Health tab.
4. Client: tick the self-tend box.
5. Host and client: look at the self-tend box.

The same happens with three more controls.
The medicine row in the Icons style is one.
The pause button on a surgery is another.
Dragging a surgery to a new place in the list is the last.

## Expected and actual

**Expected:** both players see self-tend turned on.

**Actual:** only the client sees it turned on. The host still has it off.

## Evidence

Our automated two-player tests show the four controls change one game only.

| Test case | Control | Host keeps | Client has |
| --- | --- | --- | --- |
| NHT01 | Self-tend box, `NHTSync.SetSelfTend` | `selfTend` False | `selfTend` True |
| NHT02 | Medicine row, `MedicalCareUtility.MedicalCareSetter` in `OverviewTabWidget.DrawMedicineRow` | `medCare` Best | `medCare` NoMeds |
| NHT05 | Surgery pause, `NHTSync.SetBillSuspended` | `suspended` false | `suspended` true |
| NHT05 | Surgery drag, `NHTSync.ReorderMedicalBills` | old order | new order |

These controls stay in step and work as checks: the Legacy-style medicine dropdown, the food policy, and adding or deleting surgeries.

Runner command: `--suite nice-health-tab --port 30500`, run twice with the same result.

## Cause

The 1.7 build no longer tells MP which of its methods to run on both players.
The 1.6 folder ships `0MultiplayerAPI.dll` and registers the `NiceHealthTab.NHTSync` methods as sync methods (methods MP runs on every player's game).
The 1.7 folder has no `0MultiplayerAPI.dll` and registers nothing.
The new health tab also replaces `HealthCardUtility.DrawPawnHealthCard` with a prefix that skips the original.
So `HealthCardUtility.DrawOverviewTab`, where MP watches `medCare` and `selfTend`, never runs.

## Suggested fix

Ship the Multiplayer application programming interface (API) again for 1.7.
With it, register `NHTSync.SetSelfTend`, `SetBillSuspended`, `ReorderMedicalBills` and `SetAutoExtract` as sync methods.
Send the medicine row change through the same kind of synced call.
We are glad to test a build, or to send the change if the source is public.

## Links

- Live-test suite: https://github.com/RimWorld-mods-patches/Multiplayer-Compatibility/pull/11
```
