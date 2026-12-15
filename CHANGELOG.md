# What changed

Every change to the Everyday Service Pack, newest first, with the reason for it. Texts in `texts/` apply from the next conversation (`/new`); changes to the code apply after Hermes restarts.

## 0.1.1 (December 15, 2026): keys stay with Hermes

Changes asked for in the review for the Hermes plugin catalog.

- **The setup no longer opens Hermes's `.env` file.** To decide whether to suggest Firecrawl, the setup checks whether you already have a key for a web service. It used to look for that key in the process environment and by reading Hermes's `.env` file itself. It only checked whether a key was there, and nothing was kept, shown or sent, but a plugin has no business opening the file where all your keys live. It now asks Hermes, through Hermes's own profile-scoped secret lookup, and only learns whether the key exists. If Hermes can't tell for this assistant, the web setting stays as it is. A new test fails if the pack ever opens `.env`.
- **A clearer README opening.** The first lines now lead with how Hermes behaves (it asks first, checks, knows when to stop, and only says "done" when it is), rather than a list of features.
- **The author is named.** `plugin.yaml`, the skills and the license now name the person who maintains the pack, Camille (camilledesp), instead of "Hermes Service Pack", so it's clear this is a community plugin, not part of Hermes.

## 0.1.0 (December 2026): first packaged version

Everything the pack did on its first setup, gathered into one Hermes plugin that anyone can install.

- **One plugin.** The code, the texts Hermes reads, the two skills, the night review's scripts and the docs now live in one folder, installed with `hermes plugins install`.
- **A setup you can see and undo.** `/everyday setup` lists what it would change in Hermes's settings and what it leaves alone; `/everyday setup yes` applies it after backing up the settings file; `/everyday undo` puts it back. It only changes settings that are still at Hermes's defaults. Before, these settings were changed by hand.
- **The nightly review is created by the setup,** with its scripts and skill coming from the plugin. If a "Memory night review" routine already exists, it's brought up to date rather than duplicated.
- **The setup chat offers the settings,** and explains the nightly review before turning it on, instead of only describing it.
- **`/everyday` in any chat, `hermes everyday` in a terminal:** status, setup, undo, and the Hermes folder.
- **Generic wording.** Examples and notes from the first setup were replaced with neutral ones.
- **"Your profile" instead of "the card".** What Hermes keeps about you is now called your profile everywhere, the word Hermes itself uses and one everyone understands. In the Hermes folder, "About me.md" becomes "My profile.md" (`/everyday folder` renames it).
- **One Hermes folder per assistant.** A second Hermes assistant on the same computer gets its own folder, "Hermes (name)", instead of pointing the shared one at its files.
- **The pack's own records moved** to Hermes's plugin data folder (`plugin-data/service-pack-everyday/`). Setup carries over the records of the earlier version (the night review's bookmark, the memory backups, whether the setup chat was offered).
- **"What do you know about me?" shows your profile word for word.** This was only in the setup chat's instructions, which Hermes doesn't always open for that question; it's now part of the everyday principles (principle 8), so the answer is the real profile, not a summary.
- **The night review is clearer about plans.** Something you're considering or researching stays out of your profile however often it comes up, until you say you decided, bought, booked or started it. (A review had kept a purchase someone was only comparing, because they had asked about it three times.)
- **Questions first, then pick if you skip.** The "ask first" note used to end with "plus an offer to just pick", which clashed with Hermes's question form (the form already has a Skip button): on a fresh assistant the model spent almost three minutes deciding how to word that offer. Now: if you skip the questions or say "you choose", Hermes picks and says what it assumed.
- **The setup offer no longer says "answer normally".** On the first chat after installing, "first answer their message as you normally would" read as "don't ask questions this time". It now says to handle the message as Hermes otherwise would, questions included, and offer the setup at the end.
- **Thinking local without a profile.** A new assistant that knew nothing about the person priced one answer in euros (from the time zone) and the next in dollars. Principle 7 now says: if you don't know their country yet, go by the clues you have (time zone, language) and say what you assumed.
- **The folder's name is quoted.** A second assistant's folder is called "Hermes (name)"; reported unquoted, Hermes read "(name)" as a remark and told the person their folder was "~/Hermes". The report now quotes the full path.
- **No digging into a site's code to get around a robot check.** On a new assistant, asked for a Sunday on-duty pharmacy, plain Hermes and Hermes with the pack both ended up reading the official site's code to call its hidden address directly, and went for the access token the site only hands out after a robot check (stopped by hand both times). The principles and the "ask first" note now say not to dig into a site's code or hidden addresses to get around a robot check or login, and the step reminder says "stop now, not after one more try" (the model had answered it with "one more shot"). The opening line and principles 1, 2 and 6 were shortened so the guidance stays under 2,000 characters.
- **A README for everyone**, rewritten for people who run Hermes as an everyday assistant: before-and-after results from the clean-agent test, the install steps, everything the pack changes on your computer, privacy (including that the setup routes web searches through Firecrawl's free mode), and honest limits. Plus a banner image (`assets/banner.png`) in the Hermes style, built on a public-domain photo of the *Hermes Logios* statue by Jastrow.
- **Tests** that load the pack the way Hermes does, in a throwaway Hermes home that is removed afterwards (Hermes is told not to download anything into it).

## Before 0.1.0 (December 11 to 13, 2026): built in daily use

The pack was built one change at a time on a single setup (Hermes Desktop on macOS, iMessage through BlueBubbles, a local Qwen model), each change tried in real chats before the next.

- **Dec 11.** First version: everyday principles added to every conversation.
- **Dec 12.** "Ask first" never worked from Hermes's instructions, with a local or a hosted model: the instructions are long and full of "act now" rules, and models act on the newest message. Moved it to a short note next to each message: requests that need it now get the two or three right questions, in one go, with specifics.
- **Dec 12.** Rewrites and edits are done straight away, with an offer to adjust, instead of a question about tone.
- **Dec 12.** A pharmacy's opening hours took 6 minutes and 31 browser steps. Added the step reminder (after 12 steps, then every 8): the same question now ends in about a minute with an honest answer. Principles now say to stop after a few tries and never fight robot checks.
- **Dec 12.** Tried replacing Hermes's built-in "act, don't ask" instructions with an edited copy: no difference. Dropped.
- **Dec 13.** Web search and page reading switched to Firecrawl's free mode: Hermes had picked a search that only works with a different main model, and page reading failed every time.
- **Dec 13.** Tried a paid scraping service for sites that block robots: its free tier needs a business email or a payment card. Removed the same day; the pack must not need outside accounts.
- **Dec 13.** Memory redone the way the big assistants do it: a short profile read at every chat, more room for the profile, Hermes's own notes kept short, and a nightly review that adds, updates and removes, with backups. Hermes's every-10-messages memory check, which almost never ran, switched off.
- **Dec 13.** Sums: "check it makes sense (sign, size, units)" added after an interest figure came out with the wrong sign.
- **Dec 13.** The one-time "on it" text for chats without a "typing…" bubble, with 20 rotating lines. The wait was tuned from 20 to 15 to 10 seconds.
- **Dec 13.** A 15-second voice message led to a 28-minute loop: Hermes transcribed the same audio about 130 times, each time under a new file name, which Hermes's own loop guard doesn't catch. Added the voice note (the quoted line is what they said) and the repeat stop (noted the 3rd time, stopped from the 5th).
- **Dec 13.** Voice messages detect their language by themselves.
- **Dec 13.** The assistant guessed someone's gender from their name, and got it wrong. Added the setup chat (who you are, your life, how to work together, never guessed), the labelled profile, and the visible Hermes folder.
- **Dec 13.** After the first real setup chat: Hermes now reads the live profile before changing it, and keeps answer length only in its own setting, never in the profile.
