# Shared RimWorld development skills

Authoritative workflows for `build-mod`, `run-rimworld-dev`,
`use-rimapi-debug-actions`, and `version-bump`. No mod-specific project, save, event, or package IDs
belong in these skills. Never embed a concrete username or home-directory path.

## Distribution

Each mod commits this repository as a squashed Git subtree at
`.shared/rimworld-dev-skills`. Individual folders under `.agents/skills` (Codex)
and `.claude/skills` (Claude) link to the **in-repository** skill folders. No link
points to a sibling checkout, so an ordinary clone contains the entire snapshot.
Unrelated local skills remain local. On platforms checking symlinks out as text,
enable native Git symlink support or copy the bundled skill folders into the
discovery locations; the payload itself does not depend on symlinks.

Each consuming mod owns `.rimworld-dev.json` and `.rimworld-dev.md`. These select
its build project, test projects, shipped DLL allowlist, reset save, active-mod
order, and scenario-specific evidence. `scripts/dev-env.py --check` validates the
configuration against its actual project and About metadata without launching,
building, installing, or editing anything.

## Setting up a consumer checkout

`scripts/setup-dev.py` prepares the disposable live-test environment that
`run-rimworld-dev` uses. It reports by default and changes things only with
`--apply`: the `.runtime/` profile and its `ModsConfig.xml`, `dev-<packageId>`
links in the game's `Mods/` folder, windowed/muted developer preferences,
GitHub-release test mods downloaded into `.runtime/mods`, and finally the
baseline save, created by launching the profile with `-quicktest` and saving
through RIMAPI Debug Actions. A consumer names where each non-official baseline
mod comes from:

```json
"mod_sources": {
  "brrainz.harmony": {"workshop": "2009463077"},
  "romangr.rimapi.debugactions": {"github_release": "RimWorld-mods-patches/rimapi-debug-actions"}
}
```

`github_release` takes an optional `"tag"`; without it the latest non-prerelease
is used, and the release must have exactly one `.zip` asset. Set `GITHUB_TOKEN`
if the anonymous GitHub API rate limit is hit, and `RW_WORKSHOP_DIR` when the
game is not inside a Steam library.

For RimWorld 1.7, use RIMAPI 1.12.0 and RIMAPI Debug Actions 0.3.1. Set that
companion's `github_release.tag` to `v0.3.1` to pin the release. For RimWorld
1.6, use companion release 0.2.0, the latest release tested with that version.
Leave `tag` unset to select the latest stable release automatically.

## Maintainer workflow

Edit, commit, and push skills to the shared repository, then update each clean mod from
its root:

```sh
sh .shared/rimworld-dev-skills/scripts/update-subtree.sh
```

The default source is
`https://github.com/RimWorld-mods-patches/rimworld-dev-skills.git`, branch `main`.
No sibling checkout or global skill installation is required. For an unpublished
local change or another source/ref, pass overrides explicitly:

```sh
sh .shared/rimworld-dev-skills/scripts/update-subtree.sh ../rimworld-dev-skills main
```

A managed worktree need not have the same parent; use the actual source path in
that case. Subtree updates require a clean checkout and create explicit commits,
never automatic changes to every mod. Changes inside a vendored snapshot must
be ported to the authoritative repository before synchronizing again.

## Validation

```sh
python3 -m unittest discover -s skills/use-rimapi-debug-actions/scripts -p 'test_*.py'
python3 -m unittest discover -s skills/version-bump/scripts -p 'test_*.py'
python3 -m unittest discover -s scripts -p 'test_*.py'
```

The setup tests use a fake game folder, Workshop folder and release zip.

The API tests use an ephemeral loopback HTTP server, not RimWorld; the version
guard tests use disposable Git repositories. Consumer
validation should include an ordinary fresh clone, every skill link, config
resolution from a nested directory, and the tracked subtree tree matching its
pinned shared commit.

## Migration scope

| Deliverable | Scope |
| --- | --- |
| Shared skills and existing helper programs | In scope |
| Opt-in Claude version guard hook, referenced from consumer settings | In scope |
| Per-mod configuration and runtime notes | In scope |
| Subtree snapshots and both agents' discovery links | In scope |
| Fresh-clone and helper verification | In scope |
| Normal game profiles, saves, installed mods, or game launches | Declined: not needed for distribution |
| Unrelated skill replacement or feature-branch merging | Declined: outside this migration |
| Publishing shared skills | Published to RimWorld-mods-patches/rimworld-dev-skills |
| Pushing consumer mod repositories | Deferred until explicitly requested |

## License

MIT, see [LICENSE](LICENSE). The skills are vendored into both MIT and Apache-2.0
mods, and each `.shared/rimworld-dev-skills` copy carries this LICENSE.

The build-mod decompile helper uses ICSharpCode.Decompiler (MIT), restored from
NuGet, not vendored. RimWorld and its assets belong to Ludeon Studios; this
repository ships no game code or assets.
