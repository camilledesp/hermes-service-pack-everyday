![Everyday Service Pack, a community plugin for Hermes Agent](assets/banner.png)

# Everyday Service Pack for Hermes

**Turn Hermes into the personal assistant you'll want to text all day.**

It asks the one or two things that matter before it starts digging. It checks opening hours, prices and facts before it tells you. It knows when to stop, and says what it couldn't confirm. And when it says "done", it's done.

One free plugin, for the Hermes you already run.

Pair it with a local model and you get an everyday assistant with no monthly bill, whose chats never leave your home. No account, nothing hidden, and every change can be undone.

**[Install it in a minute ↓](#install-in-a-minute)**

---

## Same Hermes. Same model. Different assistant.

Out of the box, Hermes thinks like a tireless engineer: take the task, act, keep going. Brilliant for code. Exhausting for errands.

So we gave a brand-new Hermes the same everyday questions, on the same computer with the same local model. First without the pack, then with it:

| You ask | Plain Hermes | With the Everyday Service Pack |
|---|---|---|
| "Recommend me a 32-inch OLED monitor" | A gaming-leaning list, straight away, in US dollars | First: what's it for, and what's your budget? Then a pick that fits. Skip the questions and it chooses, telling you what it assumed. |
| "How much is a Kindle Paperwhite right now?" | US store prices | Your country's store, checked on the product pages, with any price it couldn't confirm flagged |
| "Which pharmacy is on duty this Sunday?" | 8 minutes, no answer, stopped by hand while it worked on getting past the site's robot check | Leaves the robot check alone, lists the pharmacies that take turns, and gives you a 30-second way to be sure |
| "What do you know about me?" | Almost nothing: it has no profile of you | Your profile, word for word |
| "What's the weather tomorrow?" | The right temperatures, plus internal jargon and no source | The same temperatures, in plain words, with its source |

The honest trade-off: research questions take a few minutes instead of seconds, because it opens the real pages instead of quoting search previews. Quick questions stay quick.

## What you get

**Answers that fit your life.** When the answer depends on you, it asks the two or three questions that matter, in one go, before it searches. "You choose" works too.

**Prices you can pay.** Your country, your currency, your shops, read from the real page. A number it only glimpsed in a search preview is labelled as such.

**No rabbit holes.** After a few honest tries, you get what it found and how to check it yourself. Robot checks and logins are left to you.

**Text it from anywhere.** On iMessage and other chats without a "typing…" bubble, it tells you it's on it when an answer takes more than 10 seconds.

**Talk instead of type.** Send a voice note in any language. It answers like you'd texted.

**It knows you, and shows you what it knows.** Your people, your routine, what to always check with you first, kept in a short profile it tidies every night. Change it just by saying so.

**"Done" means done.** It only says something was sent, saved or fixed when it can see that it was.

Every part, the problem behind it and how it was tested: [docs/features.md](docs/features.md).

## Install in a minute

You need Hermes Agent 1.0.3 or later, already running with a model, local or hosted.

**In the Hermes app**

1. Open **Hermes Market** and choose your assistant at the top right.
2. **Plugins** → **+** ("Install from Git").
3. Paste `https://github.com/camilledesp/hermes-service-pack-everyday` → **Review repository** → **Install**.

**Or in a terminal**

```bash
hermes plugins install camilledesp/hermes-service-pack-everyday --enable
```

Then start a new chat. No restart needed.

## Your first five minutes

Ask anything. After its first answer, Hermes offers a short getting-to-know-you chat, once. Say yes and, in three quick rounds (every question optional), it learns what to call you, where you live, the people you might mention and what to always check with you first. It shows you the profile it saved, explains the settings it recommends, and changes them only if you agree.

It never asks about health, money details or ID numbers. Start it again any time with "let's do the setup".

## Safe by design

**Your data stays yours.** The pack has no server, no account and no analytics. With a local model, your chats never leave your computer.

**Nothing changes without a yes.** The recommended settings are listed in plain words first, applied only if you agree, and only where you haven't chosen something yourself. Your settings file is backed up before anything changes.

**Everything is visible.** What Hermes keeps about you is a plain text file. Say yes to the optional Hermes folder and you get a *Start here* page with shortcuts to all of it.

**Everything it touches, and how to undo it:**

| What | When | Undo |
|---|---|---|
| Notes that guide Hermes (its principles, the ask-first note, the "time to wrap up" reminder) | Once installed | Switch the plugin off |
| 8 Hermes settings ([which, and why](docs/settings.md)) | Only if you say yes | `/everyday undo yes` |
| A nightly profile review: one routine, two small scripts, a backup of your profile before each run | Only if you say yes | `/everyday undo yes` |
| A visible "Hermes" folder of shortcuts in your home folder | Only if you say yes | Delete it |
| One "on it" line on iMessage or SMS when a reply takes more than 10 seconds | Once installed | Empty `texts/status-lines.md` |

**Two things to know.** If you accept the settings, Hermes's web searches go through Firecrawl's free service (no account needed), unless you already chose one. And the nightly review sends the day's chats to the model you use: with a local model they stay on your computer, with a hosted one they go to that provider, as your chats already do.

## Commands

| Say or send | What happens |
|---|---|
| "What do you know about me?" | Your profile, word for word |
| "Remember that…" / "Forget that" | Updates your profile |
| "Let's do the setup" | The getting-to-know-you chat |
| `/everyday status` | What's set up, and where things are |
| `/everyday setup` | The settings it recommends, and why. Nothing changes yet. |
| `/everyday setup yes` | Applies them, after a backup |
| `/everyday undo` / `/everyday undo yes` | Shows, then puts back, everything the setup changed |
| `/everyday folder` | Makes or repairs the Hermes folder |

To remove it completely: `/everyday undo yes`, then `hermes plugins remove service-pack-everyday`.

## The fine print

- **Made for an everyday assistant.** On an assistant you use for coding, its "ask first" and "wrap up" habits would get in the way. Plugins belong to one assistant, so install it only where you want it.
- **No text makes a model perfect.** The pack makes good behaviour much more likely, not certain. A small local model can still miss a note, and on long searches it sometimes needs a second reminder.
- **Tested on** Hermes 1.0.3 on macOS, in the app and over iMessage (through BlueBubbles), with a local Qwen model, and checked against a hosted ChatGPT model. Linux should behave the same. Windows hasn't been tried: the Hermes folder uses shortcuts Windows may refuse.
- **Built on Hermes's own plugin system**, with one exception: to write settings and create the nightly routine, the setup uses four Hermes functions that aren't part of the official plugin interface. `hermes plugins validate` passes with a warning about them, and the tests check they still exist after Hermes updates. Details in [MAINTAINING.md](MAINTAINING.md).

## Why it works

Writing "ask before you guess" into Hermes's instructions did nothing, on a local model or a hosted one. Models treat the newest message as the job. Attached to your message instead, right where the model decides what to do next, the same sentence worked 5 times out of 5. So the pack puts every nudge where the decision happens.

And it uses principles, never special cases: no trigger words, no "for bike prices, do this". "Check what can change" covers prices, opening hours and train times alike, in any language.

It grew out of daily use, one fix at a time, each tried in real conversations. Before release it was installed from scratch on a brand-new assistant and compared with plain Hermes; the issues that test found were fixed first. 49 automated tests load it the way Hermes does. The full story, including the ideas that didn't work, is in [CHANGELOG.md](CHANGELOG.md).

## Feedback

Hermes did something it shouldn't have? [Open an issue](https://github.com/camilledesp/hermes-service-pack-everyday/issues/new/choose) with what you asked, what happened and the output of `/everyday status`. Leave out anything personal.

Ideas and pull requests are welcome when they improve a general principle rather than add a rule for one case. [MAINTAINING.md](MAINTAINING.md) explains the layout and how to run the tests.

## License

MIT, like Hermes. See [LICENSE](LICENSE).

An independent community plugin, not made or endorsed by Nous Research. Hermes Agent is theirs, and this pack exists because they built it to be extended.

Banner statue: *Hermes Logios*, Palazzo Altemps, Rome. [Photo by Jastrow](https://commons.wikimedia.org/wiki/File:Hermes_Logios_Altemps_Inv8624.jpg), public domain.
