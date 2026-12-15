# Maintaining the pack

Notes for whoever changes or releases the Everyday Service Pack.

## How it's laid out

```
plugin.yaml              name, version, the hooks it uses, the Hermes version it needs
__init__.py              register(): hooks, the guidance section, the two skills, /everyday, `hermes everyday`
hooks.py                 the notes next to messages and step results, the repeat stop, the "on it" text
pack_setup.py            setup, undo and status: the settings, the routine, the copied scripts
commands.py              /everyday and `hermes everyday` (same actions, same words)
folder.py                the visible ~/Hermes folder of shortcuts
paths.py                 where everything lives
texts/                   every text Hermes reads (edit freely; no code change needed)
skills/                  everyday-onboarding (the setup chat), memory-night-review (the nightly review)
scripts/                 the night review's two scripts; setup copies them into Hermes's scripts/ folder
docs/                    features.md (what each part does and why), settings.md (each setting)
tests/                   loads the pack the way Hermes does, in a throwaway Hermes home
```

What the pack writes on a computer, and only there:

| Where | Written by | What |
|---|---|---|
| `plugin-data/service-pack-everyday/` | the plugin and the night review | `setup.json` (what setup changed, for undo), `settings-backups/`, `onboarding.json`, `memory-night-state.json`, `memory-backups/` |
| `config.yaml` | setup and undo, on a yes | the settings in docs/settings.md, nothing else |
| `scripts/everyday_memory_night_*.py` | setup | copies of the files in `scripts/` |
| the routine "Memory night review" | setup | through Hermes's own routine tool |
| `memories/USER.md` | Hermes, with its memory tool | the person's profile, during the setup chat and the nightly review |
| `~/Hermes/` | `/everyday folder` | shortcuts only |

## Words

- **"Your profile"** is what Hermes knows about the person: Hermes's user profile, the file `memories/USER.md`, the `user` target of the memory tool. That's the only meaning of "profile" in anything the person reads.
- Hermes also uses "profile" for a separate assistant on the same computer (`hermes profile create <name>`). In texts for the person, call those "assistants" ("each Hermes assistant gets its own folder").
- Earlier versions called the profile "the card". Don't bring that word back: it means nothing to most people.

## Rules the pack keeps

- **Principles, not special rules.** No trigger words, no "for X do Y". When something goes wrong, the matching text gets better general wording.
- **No outside accounts or payment cards,** and nothing paid.
- **One home for every answer.** A setting Hermes already has (answer length, for example) is changed there, never repeated in the person's profile.
- **Nothing changes without a yes,** and everything setup changes can be undone.
- **Generic.** No names, places or chats from anyone's own setup in the repository: not in texts, examples, tests, issues or the changelog.

## Changing a text

Edit the file in `texts/` or the skill's `SKILL.md`. It applies from the next conversation (`/new`); no restart. Keep `guidance.md` under 2,000 characters, so the model reads all of it (Hermes caps a plugin section at 4,000). Add one line to `CHANGELOG.md` saying what changed and why.

## Running the tests

With Hermes's own Python (the one in Hermes's virtual environment), from this folder:

```
<hermes python> -m unittest discover -s tests -t .
```

The tests never touch the computer's own Hermes: each one makes a throwaway Hermes home and user home. `test_with_hermes.py` installs the pack there and loads it through Hermes's real discovery, runs `hermes everyday`, builds the night routine's prompt the way the scheduler does, and runs `hermes plugins validate`.

Run them after every Hermes update, before telling anyone the pack still works.

## The Hermes internals the pack depends on

`hermes plugins validate` passes with one warning: a few imports aren't on Hermes's published plugin API (`hermes_cli/data/plugin_api.json`). Plugins are normally limited to their own settings; changing Hermes-wide settings and routines has no public seam yet. They're all in `pack_setup.py`:

| Import | Used for |
|---|---|
| `hermes_cli.config_backend.write_config_keys` | writing several settings in one go, keeping the rest of `config.yaml` (comments included) as it was |
| `tools.cronjob_tools.cronjob` | creating, updating and removing the routine, with the same checks Hermes makes when asked to set one up |
| `cron.jobs.list_jobs`, `cron.jobs.update_job` | reading the stored routine, and putting it back exactly as it was on undo |

Everything else uses public surfaces: `hermes_cli.config` (reading settings), `hermes_constants` (Hermes's home and the real user home), `agent.secret_scope.get_secret` (whether a web service key exists, for the active assistant), the `ctx` plugin API, and the hook payloads. The pack never opens `.env`, `auth.json` or any other credential store, and never reads credentials from the process environment itself (catalog rule 11); a test checks that `.env` is never opened.

If a Hermes update moves one of these, `/everyday setup` and `/everyday undo` stop with a plain error message and change nothing after that point; everything else (notes, guidance, skills, the "on it" text) keeps working. The tests show which one moved. The long-term fix is to ask Hermes for a public seam (a `ctx` method for "apply these settings with the user's consent").

Other things a Hermes update could change, and how they'd show:

- **The voice message format** (`"<transcript>"` then `[User sent audio: <path>]`): the voice note would stop appearing. `tests/test_hooks.py` holds the format.
- **Gateway attributes used by the "on it" text** (`_is_session_running`, `adapters`, `_private_api_enabled`): it would stay quiet. It's written to fail silent.
- **The chat database layout** read by the night-review scripts (tables `messages` and `sessions`): the review would say it couldn't read the history, change nothing, and stay silent. `tests/test_scripts.py` writes a real history with Hermes's own store and reads it back.

## Why plugin.yaml has no `requires_hermes`

Hermes can skip a plugin whose `requires_hermes` doesn't match the running version. On a Hermes installed from its git repository, the running version is worked out from git tags with a 3-second time limit; on a busy computer that can time out and fall back to a much older-looking version, and the plugin is then silently skipped until Hermes restarts. That happened in testing. Without the line, an older Hermes shows a clear load error instead. The README says which Hermes version the pack needs.

## Releasing a version

1. Run the tests.
2. Raise `version` in `plugin.yaml` (and in the two `SKILL.md` files if they changed).
3. Add the version to the top of `CHANGELOG.md`.
4. Commit, tag (`v0.1.1` and so on), push.
5. People who installed it get it with `hermes plugins update service-pack-everyday` (Hermes also checks for updates once a day). If the scripts changed, `/everyday status` says the night review needs updating, and `/everyday setup` refreshes them.

If the pack is listed in the Hermes plugin catalog, a new version reaches people only after a pull request to `NousResearch/hermes-agent` that moves the entry's `sha` (and `version`) to the new commit; it's reviewed like the first one.

## Moving from the early version

The pack first ran as loose files in `~/.hermes/service-pack/`, a small plugin with the same name, two skills in `~/.hermes/skills/service-pack/`, and scripts named `memory_night_*.py`. To move such a setup to this plugin:

1. Back up `~/.hermes` (at least `config.yaml`, `cron/jobs.json`, `memories/`).
2. Replace `~/.hermes/plugins/service-pack-everyday/` with this folder (the plugin keeps its name, so it stays enabled).
3. Move the two old skills out of `~/.hermes/skills/service-pack/` (into a backup folder), so they don't appear twice next to the plugin's.
4. Restart Hermes, then run `/everyday setup` to see the plan: settings that were already changed by hand are left as they are; the existing routine is brought up to date (same schedule and time zone, new skill and scripts), and the old records are carried over. Then `/everyday setup yes`.
5. Run `/everyday folder`: the shortcuts are repaired to point at the plugin's files, and "About me.md" becomes "My profile.md".
6. The old `memory_night_*.py` scripts and `~/.hermes/service-pack/` can then be moved to a backup folder; nothing reads them any more.
