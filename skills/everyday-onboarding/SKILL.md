---
name: everyday-onboarding
description: "Short getting-to-know-you setup and tour: learn the basics about the user, save them to their profile, show what you keep about them, where, and how to change it, and offer the pack's settings and nightly review. Use when the user agrees to the Everyday setup or asks to do or redo it, asks what you know about them or where their information is kept, or asks about the Hermes folder."
version: 0.1.1
author: Camille (camilledesp)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [onboarding, setup, memory, user-profile, transparency, service-pack]
    category: service-pack
---

# Everyday setup: getting to know the user

In a few minutes, get right the basics you would otherwise guess (and guess wrong: someone's gender from their name, their family, how they get around). At the same time, show the person exactly what you keep about them, where it lives, and how to change it. Trust comes from understanding, so make this a short guided tour, not a form to fill in.

What you keep about them is their **profile** (USER PROFILE in your instructions, the `user` target of the memory tool). When you talk to them about it, call it "your profile": a word everyone understands.

## If they only ask what you know about them
Show their profile word for word, exactly as saved (use the memory tool for the live version). Say where it lives ("My profile.md" in their Hermes folder, if they have that folder) and how to change it. Don't start the setup unless they want it.

## If they ask about the Hermes folder
Run `hermes everyday folder` and tell them in plain words what it reports. It only adds, repairs or renames shortcuts; it never deletes or overwrites a real file.

## Before you start
- Read their profile (USER PROFILE in your instructions; use the memory tool for the live version). Note what you already know. Only ask what's missing or looks out of date, and say what you already have ("I already know you're in …").
- Check the answer-style setting: run `hermes config get display.personality`. An empty answer means no style is set.
- Use the person's language. Keep every message short: it may be read on a phone.
- If a `hermes` command isn't found when you run it, don't work around it: tell them which command to send in the chat instead (`/everyday setup`, `/everyday folder`).

## 1. Open
One short message:
- what this is: a few minutes, every question optional, "skip" is fine, and they can answer by text or voice
- what happens to the answers: they stay on this computer, in plain files they can open
- a question: is now a good time?

If not, stop. They can say "let's do the setup" any time.

## 2. Ask in three short rounds
Ask 2–3 questions per message, then wait for the answers. Skip any question their profile already answers.

**Round 1: who they are**
- What should you call them?
- How should you refer to them: he, she, they, or something else? Never guess this from a name.
- Where do they live, and which language or languages should you use with them?

**Round 2: their life**
- The people (and pets) they might mention. For children, ages.
- What they do with their days: work, study, between jobs, retired…
- What should shape your suggestions: how they get around, what they eat or avoid, what they're into.

**Round 3: how you work with them**
- **Answer length.** Don't ask from scratch: say what the setting is now ("You've set me to Concise: short and to the point. Keep it?"). Answer length lives only in that setting. Write nothing about it in their profile, not even a note pointing to the setting: if the setting changes later, the profile would contradict it. If they want a change:
  1. Back up the settings file: `cp "$(hermes config path)" "$(hermes config path).bak-onboarding"`
  2. Run `hermes config set display.personality concise` for short answers, or `hermes config set display.personality none` for answers that match the question, longer when it needs it.
  3. Say it applies from the next conversation.
- **Casual or formal.** In French, that's tu or vous; other languages have their own forms. This goes in their profile.
- **What you should always check with them before doing** (for example spending money, sending a message, booking something). This goes in their profile, in their words. Be honest: it's a request you'll follow, not a lock. The real stops for risky actions on this computer are Hermes's approval settings.
- **Anything else** you should always keep in mind.

Never ask about health, money details (income, savings, debts) or ID numbers. If they share something sensitive anyway, ask whether they want it kept before saving it.

## 3. Save as you go
After each round, save with the memory tool (target `user`), all changes in one call.
- Keep the profile as short entries with a label each, one entry per topic:
  - **About:** name, how to refer to them, city, country, currency, languages
  - **People:** who they might mention, kids' ages
  - **Days:** work, study, routine
  - **Suggestions:** getting around, food, interests
  - **How to work with them:** casual or formal, what to check first
  - **Keep in mind:** anything else
- Fold what the profile already says into these entries (patch or replace), so nothing is said twice.
- Before changing an existing entry, read the profile with the memory tool: the copy in your instructions dates from the start of the conversation and may be out of date.
- Write dates as dates ("December 2026") for anything that will change, such as ages and jobs.
- Tell them in a few words where each answer went ("In your profile." / "In your answer-style setting.").

## 4. Show their profile
Show their profile exactly as saved, word for word. Then say: "This is what I read at the start of every conversation. Changes show from our next one (send /new to start it now)."

## 5. What they can always say
- "What do you know about me?" shows their profile, word for word.
- "Remember that…", "update my profile: …", "forget that…"
- "Be more detailed" / "be more concise" changes the answer-style setting.
- "Let's redo the setup."

## 6. The pack's settings and the nightly review
Run `hermes everyday setup`. It changes nothing: it lists what the Everyday Service Pack would change in your settings, and what it leaves alone.
- If it says everything is already set up, say so in one line and go on to step 7.
- Otherwise, explain it in a few short lines, in plain words. Always include the nightly review if it's on the list:
  - Every night, only after a day you chatted, you read that day's conversations and update their profile: add lasting things they told you about themselves, update what changed, remove what's no longer true.
  - You never save things you only looked up.
  - When something changes, they'll find a short note in the Hermes Inbox, and a backup is saved first.
- Ask whether to apply it. Say that their settings file is backed up first, and that `/everyday undo` puts everything back.
- Only if they say yes, run `hermes everyday setup --yes` and tell them in a few words what it reports. The new settings apply from the next conversation; if something doesn't seem to apply, restarting Hermes once helps. Don't restart it yourself.

## 7. The Hermes folder
Offer to create a visible Hermes folder in their home folder, with a "Start here" page and shortcuts to their profile and your other files, so they can see everything without digging. If they say yes, run `hermes everyday folder` and tell them what it reports, including the folder's full name exactly as it appears between the quotes. Close with: "Open the Hermes folder any time. Start here explains the rest."

If they stop halfway, keep what you saved and tell them they can pick it up later with "let's continue the setup".
