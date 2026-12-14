# What the pack does, and why

Each part below says what went wrong without it, what the pack does, how it works, and how it was tested. Everything was tuned in real daily use (in the Hermes app and over iMessage) on Hermes 1.0.3 with a local Qwen model, and checked against a hosted ChatGPT model where it mattered.

How the pack is built:

- **An add-on, not a fork.** It only uses Hermes's own extension points: a plugin, plain text files, two skills, one routine and a few settings. Hermes updates keep working.
- **Works with any model.** Nothing is tied to one model.
- **No outside accounts or payment cards.** Nothing in the pack needs a sign-up on another website or a payment card on file.
- **Principles, not special rules.** No trigger words and no rules like "for bike prices, do X". The pack uses general principles such as "check what can change", which work on any topic and in any language. When something goes wrong, the matching principle gets better wording; no rule is added for that one case.
- **Built from what already works.** Where Hermes already has a part, the pack uses it. Where a problem is already solved elsewhere (memory, for example), the pack follows the proven approach.
- **Transparent and reversible.** Every text is a plain file you can read and edit. The setup is explained before it's applied, backed up, and can be undone.

---

## 1. Checks facts instead of guessing

**The problem.** In its first days of daily use, Hermes:
- quoted prices from another country, taken from search previews without opening the pages
- said a test of its backup model worked, when the main model had actually answered
- said four models were loaded when only one was
- threw out its own source's weather (about 1 °C) because a warmer figure "seemed more normal for December"
- repeated an earlier answer about which model it was running, after the model had changed
- said it ran "on a remote server in the cloud", when it ran on a computer at home

Each time, the right information was there. Hermes either didn't check it, or trusted something said earlier in the chat over fresh facts.

**What the pack does.** At the start of every conversation, Hermes gets 11 short principles about being trustworthy. The theme: a clear "I couldn't confirm this" is a good answer, and a confident wrong answer is the worst one.

1. **Know what time it is:** use the real date and time of each message.
2. **Look up what can change:** prices, weather, opening hours, news, rules, who holds a role, and its own setup.
3. **Show where numbers come from:** open the page before quoting a price or date, and say so when a figure only came from a search preview. Do sums with a tool and check the result makes sense.
4. **Only real links:** never invent one.
5. **Only real actions:** never say something was sent, saved or fixed unless it can see it happened.
6. **Be honest about itself:** check its model and tools before describing them.
7. **Think local:** your country, currency and language. Until it knows them, it goes by your time zone and language, and says so.
8. **Remember, openly:** search past chats before saying "I don't know", and when asked what it knows about you, show your profile word for word.
9. **Ask about what only you know** (part 3).
10. **Do what was asked:** answer in the chat, and make a file only when asked.
11. **Know when to stop:** don't fight sites that block robots, and don't fill gaps with guesses.

**How it works.** The principles live in `texts/guidance.md`, under 2,000 characters so the model actually reads all of it. The plugin adds it to the instructions of every new conversation.

**Tested.**
- Prices quoted from a retailer matched the shop's pages.
- Two prices turned out to come from search previews. Principle 3 now asks Hermes to say so; in the retest, Hermes opened the product page first and quoted exact prices with their source.
- A savings question once gave the interest with the wrong sign. Since "check it makes sense" was added, the same question comes out right.

## 2. Reads web pages and searches properly

**The problem.** Hermes chooses its search tool automatically. On the setup where the pack was built, a hosted model's login was set up as a backup, so Hermes chose that provider's search, which only works when that provider is the main model. With the local model, every search fell back to a weaker free service, and reading a page failed every time, so Hermes opened a full browser instead: slow, sometimes minutes, and sometimes fighting robot checks.

**What the pack does.** The setup switches search and page reading to Firecrawl's free mode, which needs no account and no key, unless you already chose a web service or have a key for one.

**How it works.** One setting: `web.backend: firecrawl`. See [settings.md](settings.md).

**Tested.**
- A Wikipedia page was read in about 3 seconds.
- A library's opening hours came back in about 1.5 minutes, from the official source, with a mismatch between sources pointed out.
- A hotel search on a booking site came back in under 1.5 minutes without opening a browser, and shop product pages read fine.
- Some sites still block it. Hermes then reads an archived copy, or says it couldn't get in.

## 3. Asks before guessing what you want

**The problem.** Hermes answered vague requests straight away:
- "Recommend me a 32-inch OLED monitor" got a gaming monitor immediately; only at the end did Hermes ask what it was for and the budget.
- A hotel search asked only about the budget, then guessed the rest: one night, two adults, kids aged 8.
- A car problem got "it's almost always the brake pads" before Hermes knew which car.

Writing "ask first when it matters" into Hermes's instructions didn't help, with a local model or a hosted one. The reason is placement: those instructions are long and full of "act now, keep going" rules, and models treat the newest message as a task to act on.

**What the pack does.** It attaches a short note to each of your messages, right where the model decides what to do next. If a good answer depends on things only you know (who it's for, dates, how many people, ages, budget, taste, what exactly is happening), Hermes asks about the two or three that matter most, all in one go, before it starts searching. It asks for specifics ("which nights?", "how many adults and kids?"), not categories. If you skip the questions or say "you choose", it picks and says what it assumed. Clear questions (the weather, a price) and quick rewrites are still answered straight away.

**How it works.** `texts/ask-first.md`, one paragraph, added next to every message a person sends. It isn't added to routines or helper agents, since they can't ask anyone.

**Tested.**
- The monitor request asked first in 0 of 3 tries with the rule in the instructions, and in 5 of 5 with the note.
- Ten requests that should get a question first all got one.
- The hotel search then looked for exactly the right guests and nights.
- A birthday speech asked for real details about the person before writing.
- Weather, price and rewrite requests were still answered directly.

## 4. Knows when to stop searching

**The problem.** Asked for a pharmacy's Sunday opening hours, Hermes spent 6 minutes and 31 browser steps, including trying to click through a robot check, before admitting it couldn't find them. The note on your message (part 3) fades after dozens of steps.

**What the pack does.** After 12 steps on one request, and again every 8 steps, Hermes gets a short reminder where it decides its next step: answer now if you can; otherwise stop now, not after one more try, and say what you found, what it couldn't confirm and how the user can check. Long jobs you explicitly asked for carry on. Its principles also say to use sites the way a visitor would: no digging into a site's code or hidden addresses to get around a robot check or a login.

**How it works.** `texts/step-reminder.md`, added to the result of the latest step.

**Tested.** On the same pharmacy question, the reminder appeared at step 12 and Hermes answered within about a minute (before: 4.5 to 6 minutes). It said honestly that it couldn't confirm the Sunday hours, and gave the national on-duty pharmacy number plus two nearby pharmacies from real search results.

A later test on a brand-new assistant found a gap: on the same kind of question, both plain Hermes and Hermes with the pack started reading the official site's code to find its hidden address, then tried to get its access token, which the site only gives after a robot check. The reminder at step 12 got "one more shot" in reply. Hence the firmer wording ("stop now, not after one more try") and the line about a site's code.

## 5. Doesn't get stuck repeating itself

**The problem.** A 15-second voice message led to a 28-minute run. Hermes transcribed the same audio again and again, about 130 times, each time saving it under a new file name and getting the same text, and it ignored the step reminder. Hermes has its own loop guard, but it only counts *identical* steps, and here the file name changed each time.

**What the pack does.**
- When one tool keeps giving exactly the same result in one request, Hermes is told so the 3rd time.
- From the 5th time, that tool isn't run again for the rest of the request, and Hermes is told to answer with what it has.

**How it works.** Inside the plugin. Steps that check on something still running, and very short results ("done", empty output), never count, so normal work isn't affected. Hermes's own step limit is left alone, because long jobs may need it.

**Tested.** A stand-in replay of the incident: noted at the 3rd repeat, stopped from the 5th. Empty outputs, progress checks, other requests and other tools were unaffected.

## 6. Understands voice messages

**The problem.** Hermes turns voice messages into text by itself, on your own computer. But it hands the model that text as a bare quoted line next to the audio file, with no label saying "this is what they said". Asked "can you understand my voice messages?", the model set out to prove it: it searched the computer for speech software (which triggered "allow access to your files?" pop-ups), re-transcribed the clip itself, then looped (part 5). Voice messages were also set to English only.

**What the pack does.**
- When a message is a transcribed voice message, a one-line note tells Hermes the quoted text is what you said. It answers it like a typed message and leaves the audio alone.
- The setup sets the language to automatic.

**How it works.** `texts/voice-note.md`, and the setting `stt.language: ""` (automatic).

**Tested.** A similar voice message was transcribed in about a second and answered in 30 seconds, in one step, with no searching.

## 7. Lets you know it's on it

**The problem.** In any good interface, an action gets feedback. Over iMessage, Hermes gave none: you send a message, then nothing, sometimes for a minute or more. Did it arrive? Is it working? Is it stuck? That uncertainty breaks trust faster than a slow answer does.

iMessage's own "typing…" bubble needs a helper that requires turning off a core macOS security feature. Hermes's built-in alternative posts a new "Working" message every few minutes, which gets noisy.

**What the pack does.** If an answer is still being worked on after 10 seconds, Hermes sends one short line, once, such as "⏳ Hang tight, I'm on the case." That's enough to know the message landed. Quick answers get nothing extra. The line is picked at random from 20 short ones, never one of the last 5, so it doesn't feel robotic.

**How it works.** Inside the plugin, with the lines in `texts/status-lines.md`: edit them freely, or remove them all to switch the feature off. It only runs in chats that have no "typing…" bubble (iMessage without BlueBubbles' Private API helper, SMS), and never for commands like `/new`.

**Tested.** It went out on every slow answer and not on quick ones. The wait was tuned from 20 seconds to 15, then 10: at 15 the silence still felt awkward, while quick answers still finish well within 10.

## 8. Remembers what matters about you

**The problem.** Hermes keeps two short notes that it reads at the start of every chat: one about you, and one for itself. On the setup where the pack was built, its own note was nearly full of setup details, the note about the user held a single line, and its built-in "anything worth saving?" check only ran every 10 messages within one chat. Most chats are shorter than that, so it almost never ran.

**What the pack does.** It follows the approach of the big assistants (a short profile read at every chat, past chats searchable for details, and a review while nobody is using the assistant):
- **Your profile gets the room:** 2,500 characters for your profile, 1,200 for Hermes's own notes.
- **Every night at 3:17 (only after a day you chatted),** Hermes reviews that day's chats and updates your profile: it adds lasting things you told it about yourself, updates what changed, and removes what's no longer true.
- **You see what changed:** a short note lands in the Hermes Inbox. Nothing is sent when nothing changed.
- **Mistakes can be undone:** both notes are backed up before each review, and the last 30 backups are kept.
- **It's told what memory is for, not trigger words.** It keeps what you said is true about yourself. It leaves out things you were only considering, and things it looked up (it can look them up again). Conflicts are marked "(to check: …)", and dates are written as dates, never "yesterday".
- **Saving on request still works:** you can say "remember that…" any time.

**How it works.** The routine "Memory night review" (created by the setup) runs the skill `memory-night-review` with only the memory tool. Two small scripts come with it: one checks whether anyone chatted since the last run (if not, the review is skipped and the model never runs), the other backs up the notes and gathers the chats. The first night after setup starts from that night; earlier chats stay searchable.

**Tested.** The night review added lasting facts the person mentioned in passing. After one wording fix, it stopped saving things it had looked up, like a drive time or a sunset time.

## 9. Gets the basics about you right, and shows you what it keeps

**The problem.** An assistant that has to guess the basics gets them wrong (your gender from your name, your family, how you get around), and you can't see what it believes about you or where that's kept. Trust comes from understanding, not just from good answers.

**What the pack does.** A short first conversation, offered once (Hermes asks at the end of its first answer after installing, and starts only if you say yes; "let's do the setup" works any time):

1. Hermes says what's about to happen: a few minutes, every question optional, everything stays on your computer in plain files.
2. It asks in three short rounds, 2–3 questions at a time (so it works over iMessage), and only what it doesn't already know:
   - **who you are:** what to call you; how to refer to you (he, she, they, or something else, never guessed from a name); where you live and which languages to use
   - **your life:** the people and pets you might mention; what you do with your days; what should shape suggestions
   - **how you work together:** short or detailed answers, casual or formal, what it should always check with you first, anything else to keep in mind
3. It shows your profile exactly as saved.
4. It teaches what you can always say: "what do you know about me?", "update my profile", "forget that", "be more detailed".
5. It explains the pack's settings and the nightly review, and applies them only if you agree.
6. It offers a visible **Hermes** folder.

**One home for every answer.** If an answer were kept in two places, Hermes would get two contradicting instructions. So each answer goes to exactly one place:

| Answer | Where it's kept |
|---|---|
| Name, how to refer to you, home and language, people, your days, what shapes suggestions, casual or formal, what to check first, anything else | Your profile (`memories/USER.md`), in labelled entries: About, People, Days, Suggestions, How to work with them, Keep in mind |
| Short or detailed answers | Hermes's own personality setting (`display.personality`), changed with `hermes config set` after a backup |
| Hermes's voice and character | `SOUL.md`, shown during the tour |

What to check first is honest about what it is: a request Hermes follows, not a lock. Hermes's approval settings are the real stops, and the setup chat says so. It never asks about health, money details or ID numbers.

**The visible Hermes folder.** Hermes keeps everything in a hidden folder. The pack doesn't move anything; it adds one visible folder, **Hermes**, in your home folder, with shortcuts to the real files, so there's only ever one copy:

| In the Hermes folder | Points to |
|---|---|
| Start here.md | A plain explanation of what's here and how to change it |
| My profile.md | Your profile (`memories/USER.md`) |
| Hermes notes.md | Hermes's own notes (`memories/MEMORY.md`) |
| Hermes personality.md | `SOUL.md` |
| Everyday guidance.md | The 11 principles |
| What changed.md | The pack's change log |
| Memory backups | The nightly backups |

Each Hermes assistant on the computer gets its own folder ("Hermes" for the main one, "Hermes (name)" for the others), so two assistants never point the same folder at each other's files.

Some apps quietly replace a shortcut with a copy when you save. Saying "check the Hermes folder" (or `/everyday folder`) reports any shortcut that became a copy, and never overwrites it.

**Easy to take elsewhere.** These files are in the format other agents use: OpenClaw keeps the same three (`SOUL.md`, `USER.md`, `MEMORY.md`).

**Tested.** The first real run over iMessage: the offer came once, the current answer-style setting was shown and kept, the profile was saved in labelled entries, and the folder was made with all its shortcuts. The person said it "felt like getting to know someone". Two fixes came out of it: Hermes now reads the live profile before changing it (the copy in its instructions can be out of date), and it no longer writes a note about answer length in the profile.

---

## Tried and dropped

- **Replacing Hermes's built-in "act, don't ask" instructions with an edited copy:** made no difference, because the real issue was where the instruction sits (part 3).
- **A paid scraping service for sites that block robots:** its free tier needs a business email or a payment card on file, which the pack doesn't allow.
- **iMessage's real "typing…" bubble:** needs a core macOS security feature turned off.
- **Hermes's built-in repeating "Working" message:** a new message every few minutes.
- **Hermes's every-10-messages memory check:** almost never ran. Replaced by the night review.

## Left out on purpose

- Reminders, morning briefs, and buying or sending things on your behalf.
- A lower step limit: long jobs may need it, and the repeat stop (part 5) handles loops.
