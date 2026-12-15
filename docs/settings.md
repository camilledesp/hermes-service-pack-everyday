# The settings the setup changes

`/everyday setup` lists what it would change before anything happens, and `/everyday setup yes` applies it. Before changing anything, it copies your settings file (`config.yaml`) into the pack's data folder (`plugin-data/service-pack-everyday/settings-backups/`). It writes with Hermes's own settings writer, so the rest of the file, comments included, stays as it was.

**It only changes a setting that's still at Hermes's default.** If you chose a value yourself, it stays, and the setup says so. It records each value from before (`plugin-data/service-pack-everyday/setup.json`), so `/everyday undo` can put it back. Undo leaves alone any setting you changed again after the setup.

| Setting (in `config.yaml`) | Hermes's default | The pack sets | Left alone when |
|---|---|---|---|
| `gateway.message_timestamps.enabled` | off | on | already on |
| `tools.tool_search.defer` | a list that includes `session_search` | the same list without `session_search` | `session_search` isn't in the list |
| `compression.idle_compact_after_seconds` | 0 (off) | 3600 (one hour) | you set any value |
| `web.backend` | empty (Hermes picks) | `firecrawl` | you chose a web service (`web.backend`, `web.search_backend`, `web.extract_backend`, `web.use_gateway`), or you have a key for one |
| `memory.user_char_limit` (your profile) | 1375 | 2500 | already 2500 or more |
| `memory.memory_char_limit` | 2200 | 1200 | already 1200 or less, or Hermes's notes already hold more than 1,200 characters |
| `memory.nudge_interval` | 10 | 0 (off) | already off |
| `stt.language` | `en` | empty (automatic) | you set another language, or it's already automatic |

## Why each one

**Message times.** Without them, Hermes knows the date the conversation started, not when each message was sent. In a chat that stays open for days (iMessage), "tomorrow" then means the wrong day.

**Past-chat search.** Hermes hides some tools until it searches for them, to keep its instructions short. Past-chat search is one of them, so "what did I tell you last week?" often got "I don't know" without a search. The setup keeps every other tool on the list as it was.

**Tidying long chats.** A chat that stays open for days keeps growing, and old answers get repeated as if they were still true. After an hour of quiet, Hermes summarizes the older part. Nothing is lost: the whole chat stays searchable.

**Reading web pages.** When nothing is chosen, Hermes picks a web service by itself, and its pick can depend on other logins (a hosted model's search that doesn't work when another model answers). Firecrawl's free mode needs no account or key and reads pages in seconds. It has rate limits; a free Firecrawl key raises them, if you ever want one. If you already have a key for a web service, Hermes uses it and the setup leaves this alone. The setup asks Hermes whether such a key exists, through Hermes's own secret lookup for your assistant; it never opens your `.env` file or sees where your keys are kept, and if Hermes can't tell, the setting stays as it is.

**Room for your profile.** Your profile holds what Hermes knows about you, read at the start of every chat (Hermes calls it the user profile; the file is `memories/USER.md`). 1,375 characters is a few lines; 2,500 leaves room for the people in your life, your routine and what to check with you first.

**Room for Hermes's own notes.** Hermes's own notes are read at every chat too. Kept short, they don't crowd out what matters. If they already hold more than 1,200 characters, the limit stays: Hermes can't save into notes that are over their limit, and the night review trims them over time.

**Daytime memory check.** Every 10 messages within one chat, Hermes asks itself whether anything is worth saving. Most chats are shorter, so it rarely runs, and when it does it sees only that chat. The night review does the job with the whole day in view. Hermes still saves straight away when you ask it to remember something.

**Voice message language.** Hermes transcribes voice messages on your computer. With the language set to English, other languages come out garbled. Empty means it detects the language by itself.

## The routine and its scripts

The setup also creates the routine **Memory night review**: every night at 3:17, only after a day someone chatted, with the memory tool only, reporting to the Hermes Inbox (and nothing when nothing changed). If a routine with that name already exists, it's brought up to date instead, and undo puts it back the way it was.

Hermes only runs routine scripts from its own `scripts/` folder, so the setup copies `everyday_memory_night_gather.py` and `everyday_memory_night_check.py` there. After the pack is updated, `/everyday status` says when they need refreshing, and `/everyday setup` refreshes them.

## When the changes apply

Start a new conversation (`/new`). If something doesn't seem to apply, restart Hermes once.
