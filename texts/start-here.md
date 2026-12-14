# Start here

This folder shows what your Hermes assistant knows about you and how it's set up. Nothing here is hidden or complicated: it's all plain text.

Everything in this folder is a shortcut to Hermes's real files, which live in a hidden folder on this computer (`~/.hermes`). So there's only ever one copy. What you read here is exactly what Hermes reads.

## What's in this folder

| File | What it is | Who changes it |
|---|---|---|
| **My profile.md** | Your profile: what Hermes knows about you. Hermes reads it at the start of every conversation. | Hermes, when you tell it something, and during its nightly review |
| **Hermes notes.md** | Hermes's own short notes about its setup | Hermes |
| **Hermes personality.md** | Hermes's voice and character | You (or ask Hermes) |
| **Everyday guidance.md** | The 11 principles Hermes follows to be trustworthy (from the Everyday Service Pack) | The service pack |
| **What changed.md** | What changed in each version of the service pack, and why | The service pack |
| **Memory backups** | A copy of your profile and Hermes's notes from before each nightly review (the last 30) | Hermes |

## Things you can always say to Hermes

- **"What do you know about me?"** shows your profile, word for word.
- **"Remember that…"** or **"Update my profile: …"** adds or changes something.
- **"Forget that…"** removes it.
- **"Be more detailed"** or **"Be more concise"** changes Hermes's answer-style setting (one setting, so it never contradicts itself).
- **"Let's redo the setup"** runs the short getting-to-know-you chat again.
- **"Check the Hermes folder"** repairs the shortcuts in this folder.

Changes to your profile take effect from your next conversation. To start one now, send `/new`.

## How your profile stays up to date

Every night, but only after a day you chatted, Hermes reads that day's conversations and updates your profile:

- It adds lasting things you told it about yourself.
- It updates what changed and removes what's no longer true.
- It never saves things it only looked up (it can look them up again), or things you were just considering.

When something changes, you'll find a short note in the Hermes Inbox. A backup is always saved first, in **Memory backups**.

## What the Everyday Service Pack does

It's an add-on that makes Hermes dependable for everyday life. Hermes:

- **Checks facts** instead of answering from memory, and says where numbers come from.
- **Reads web pages properly**, with no extra account needed.
- **Asks the two or three questions that matter** before answering a vague request.
- **Knows when to stop searching**, and doesn't get stuck repeating the same step.
- **Understands voice messages** in any language.
- **Lets you know it's on it** when a request takes more than a few seconds.
- **Remembers what matters about you**, without filling up with clutter.

**What changed.md** lists every change, with the reason for each.

## The /everyday command

Send these in any chat with Hermes:

- `/everyday status` shows what's set up and where things are.
- `/everyday setup` shows which Hermes settings the pack would change, and why. Nothing changes until you send `/everyday setup yes`.
- `/everyday undo` shows what undoing the setup would put back. Nothing changes until you send `/everyday undo yes`.
- `/everyday folder` makes or repairs this folder.

## Editing by hand

Reading these files is always safe. The easiest way to change something is to tell Hermes.

If you'd rather edit a file yourself, that's fine. Hermes sees the change from your next conversation. In **My profile.md**, keep the `§` lines: they separate one entry from the next.

Some apps save a copy instead of editing through the shortcut. If that happens, Hermes won't see your edit. Say "check the Hermes folder" and Hermes will tell you, and help you fix it.

## More than one Hermes assistant?

Each one gets its own folder: "Hermes" for the main one, "Hermes (name)" for the others.

## Turning it off

Send `/everyday undo` to see what putting Hermes's settings back would change, then `/everyday undo yes`. Then switch off the plugin called `service-pack-everyday` in Hermes's plugin settings. Your profile stays as it is.

You can delete this folder at any time: it only contains shortcuts, so nothing is lost.
