---
title: "Features"
description: "Everything Inboxrake can do, by area, with where to find it in the app."
tableOfContents:
  minHeadingLevel: 2
  maxHeadingLevel: 2
---

# Features

Everything Inboxrake can do, by area. Each area starts with a screen from the app; the features follow, each with where to find it.

The [README](../README.md) has the short version; [Install](install.md) covers running it and [Security & privacy](security.md) the login, multi-user and secrets options.

<nav class="area-chips" aria-label="Areas">

- [Overview & navigation](#overview--navigation)
- [Senders & mails](#senders--mails)
- [Clean up](#clean-up)
- [Insights](#insights)
- [Rules & automation](#rules--automation)
- [AI (optional)](#ai-optional)
- [Safety](#safety)
- [Settings & more](#settings--more)

</nav>

## Overview & navigation

Everything you see first, and how you move around: the Overview, the sidebar and tab bar, search, accounts, phone gestures.

<div class="area">

![The Overview page on a phone: size, mails and senders, and what arrived last week](screenshots/phone-overview-light.png)

### Overview

<small class="where">Overview</small>

The start page and a balance of the active account (accounts
are never mixed): the main card shows size, mails and senders, how the size
changed against a month ago and an 8-week chart of mails that arrived versus
mails you cleaned (lighter bars are estimates from the mails still in the
mailbox). Beside it a **Last week | Since last visit** card (new mails, new
senders, senders still mailing after you unsubscribed, mails in Junk, new AI
verdicts and - only when there is one - which [senders got louder or came
back](#sender-changes)), "Next steps" (the [Suggestions](#suggestions), a line
for [mail past its date](#mail-past-its-date) and, last, the [weekly
check-in](#weekly-check-in)), "Biggest
senders" with a storage bar and "What fills your inbox" (the last 30 days by
kind). Everything else is one click away in the sidebar (on screens 1024 px
and wider) or the tab bar at the bottom (phones and tablets: Overview,
Senders, Clean up, Insights). A fresh load without a route in the address opens on the Overview.

### Sidebar and tab bar

<small class="where">Sidebar (1024 px and wider) · tab bar (phones, tablets)</small>

On screens 1024 px and wider a sidebar holds the
account switcher, "Search all mails", Overview, Senders, All mail, **Clean up**
(Triage, Duplicates, Attachments, Rules, Junk, Trash, Your folders, Snoozed), **Insights**
(Statistics, Space map, Your year in mail, Trackers, Subscriptions, Your addresses, Waiting for a reply and,
with two accounts or more, All accounts, then Your documents) and, at the bottom,
Activity and Settings. Junk and Trash show their mail counts. On wide screens
each tool opens as a page in the content column next to the sidebar (and has
its own address, e.g. `#/triage`, so reload and the browser's Back / forward
keep you there); below 1024 px they open as a window (full
screen on phones). Tool pages have a large title and a back link on phones.
On phones and tablets the same things sit behind a bottom
tab bar (Overview, Senders, Clean up, Insights); the Clean up and Insights
tabs are pages with a tile per tool and a glance at its last result, and
search and the account menu (your avatar) are in the top bar. AI review and
Export CSV live in the Senders toolbar's
More (…) menu; once something is selected they scope to the selection,
otherwise they act on everything.

### Search

<small class="where">Search all mails (sidebar) · magnifier (phone top bar)</small>

Shows matching senders and mails as you type (from two
characters), with a **Recent** list (kept in this browser only) and ready-made
"Try" searches with their live counts (big attachments, unread for over a
year, people you replied to, older than 5 years) that open Senders with the
matching filter. Scope: "Subject & sender" or "Also mail text" (see "Local
mail-text search index" below for how that is searched); results can be
narrowed by time and folder, selected and moved to Trash with the usual
confirm, and a mail opens in the reader. At most the newest 500 matches are
shown. With two accounts or more a second choice sits beside the scope: **This
account | All accounts** (default: this account). **All accounts** searches
every mailbox of your workspace: the hits (and the matching senders) carry an
account chip, opening one switches to its account like the account switcher
does, and **Select / Select all / Trash selected** run one step per account
through one confirm (see [All accounts](#all-accounts)); pinned mails and mails of
protected senders are taken out first. With "This account" Search is exactly as
before.

### Multiple accounts

<small class="where">Account switcher (top of the sidebar, avatar on a phone)</small>

Connect several providers at once (e.g. Proton
Bridge + Gmail). Every account is strictly separate: its own scans, groups,
rules, saved presets, digest settings, statistics, folder exclusions,
duplicate and label choices and replied/verdict/known-senders caches - nothing
is ever mixed. The account switcher (top of the sidebar; the
avatar on a phone) shows a card per account with its sign-in state, last scan,
mails and size and switches the whole view between accounts; a card whose
sign-in is broken leads straight to that account's settings. With two
accounts or more, one more row after the cards - **All accounts** - opens the
[All accounts](#all-accounts) page; it is a page, not an account, and it never
changes the selected account. The switcher also holds
"Add account" (always the setup wizard, also from Settings), Appearance and
the links to Activity and Settings. Accounts can be renamed (all their data
follows) and removed in settings, and each has its own folder-discovery
picker.

### Move to another account

<small class="where">Settings → an account → Move to another account…</small>

Switching providers, or merging two mailboxes: copy what matters from one of
your accounts into a new folder of another (named `From <account name>` by
default, editable). Step 1, *What to bring*, lists the Smart kinds with their
mails and sizes - people you write to, orders, account mail, bookings,
protected senders and pinned mails are ticked, newsletters and the rest are
left behind - and sums them up (a mail in two kinds counts once) next to the
free space of the target when its server reports a quota. Step 2, *Copy*,
runs on the server like a scan, with progress, Pause / Resume / Cancel, and
carries on after a restart without copying a mail twice. Every mail keeps its
date, read / unread, starred and answered flags; a mail already in the
target (same Message-ID - or, for a mail without one, the same date, size and
subject) is skipped, mails over 50 MB are skipped and reported, and each batch
is checked in the target afterwards. The new folder is created where the
target's server wants folders; a folder the server uses for something else
(Inbox, Trash, Junk, Sent, Drafts, Archive - in any language) is refused, an
existing ordinary folder is added to. Two accounts that are one mailbox (the same
server and login, or an alias the copy recognises by a read-only look at both
Inboxes before it writes anything) cannot be copied between. The copy only
reads the source: nothing is deleted, moved or marked read there - the
originals stay until you clean up with the usual tools. Step 3, *Tell them*,
lists the senders that still wrote to the old address in the last 90 days as
a checklist; newsletters lead to the unsubscribe review of the old account
instead. Mail only travels between your own servers; both accounts must belong
to you (the same user), and each copy is recorded in the Activity log (counts
only).

### Phone layout

<small class="where">Phones</small>

The same app on a small screen: touch-sized controls, a
bottom tab bar, filters and confirmations as bottom sheets, a compact list.

### Gestures on phones

<small class="where">Phones and tablets</small>

Swipe a sender row left for Trash (a full swipe),
Block and More (Open details, Select, Archive, Not now…), right for Protect and
Read; swipe a mail row left for Trash, right for Pin and Read. Every swipe
action asks the same confirmation as its button. Below 1024 px (phones and tablets), pull down from the top of Overview, Senders or All mail to scan
(the header shows the scan's progress). Sheets close with a swipe down. In the
installed app (PWA), where no browser chrome answers it, a swipe from the
left edge goes back from a tool page, a sender or a Settings section.

### Back closes overlays

<small class="where">Below 1024 px</small>

Below 1024 px every full-screen window, bottom
sheet and opened mail or conversation takes one browser-history step while
it is open, so the browser's Back, Android's system Back and Safari's back
swipe close the top-most one and land on the page underneath instead of
leaving the app.

### Fast to open

<small class="where">Every start</small>

Each account's last scan is cached on disk and shown
instantly after a restart or account switch (with its age); a rescan
refreshes it. Live updates stream only small status deltas - the full
group list is re-fetched just when it actually changed.

</div>

## Senders & mails

The core of the app: the list of senders (or subjects, or threads), what each row tells you, and what you can do with one sender or one mail.

<div class="area">

![The Senders page on a phone: every sender with its mail count, size and signals](screenshots/phone-senders-dark.png)

### Views

<small class="where">Senders → grouping control</small>

Five of them: Sender, Smart (every big sender keeps its own row;
the long tail of small senders is pooled by company - all `noreply@`,
`news@`, … of one domain - and by what their mails are about: orders &
deliveries, appointments & bookings, job applications, support & inquiries,
accounts & security, newsletters, people you write to, …, so hundreds of
rows become ~50. A company row says what its mails are about; open a pooled
row to see its senders and act on just some of them. The per-account
threshold is "Own row from N mails", default 10), Subject (normalized:
merges `Order 123` / `Order 456`, strips Re:/Fwd:), Thread (whole
conversations) and a flat "All mails" list. The grouping control sits in the
Senders toolbar; "All mail" is its own sidebar item on wide screens. The
grouping starts at Sender.

### Cleanup signals

<small class="where">Senders → every row</small>

Mail count, total size (find attachment hogs),
unread percentage, first->last date range (short dates, e.g. "7 Oct"), category tags
(shipping, finance, shopping, social, travel, newsletters,
automated…).

### Sender detail

<small class="where">Senders → open a sender</small>

Every mail of a group with date/size/unread, per-mail
selection and deletion ("Trash selected", or "Move N mails to Trash" for the
whole group, the button at the bottom). Under the name sit the figures
(Mails, Size, Opened), the sender's signals (new, replied, protected,
blocked, how it is unsubscribed) and the actions for the sender as a whole:
Unsubscribe (when the sender offers it), Block, Protect, Move (all of the
sender's mails to a folder, with the same confirm, protected-mail handling
and Undo as moving selected mails), **Edit labels** and a More menu (rate
with AI, read the conversation, protect all mails of the group, Sieve
export). Mails sort by date or size, and a "Select…" menu picks all
or none or the mails older than 6 months / 1 year / 2 years. On screens
1280 px and wider the group opens in a **side pane** next to the list, so
you can keep scanning the list while you read; below that it is a dialog
(full screen on a phone).

### Edit labels

<small class="where">Sender detail → Edit labels</small>

In a sender's detail: set its AI verdict (Safe to delete /
Review / Keep) and its categories yourself, and see or change how it is
filed in Smart. Your choice wins over the AI and over the keyword rules,
survives rescans and shows as "set by you"; "Reset to automatic" puts verdict
and categories back. A protected sender is still never "safe to delete" and
a row that contains a sender you put on hold is never offered as AI-safe.
Your labels are part of the settings backup.

### Mail reader

<small class="where">Sender detail · Search → open a mail</small>

A mail opens like in a mail app: sender, readable date, a
big subject, chips for attachments and tracking, quoted history folded away
("Show quoted text") and, when the mail carries an unsubscribe link, a card
that says how it unsubscribes. The body is always plain text: HTML is
converted, no remote content is loaded and no tracking pixel fires. A
toolbar acts on the open mail: Trash, Pin, Move, Conversation and a More
menu (Open sender, Copy address, Show headers, Block sender, and for a mail
in a conversation [Mute this conversation…](#mute-a-conversation)); tapping an
attachment chip opens a menu with **Remove the file, keep the mail…**
([Attachments](#keep-the-mail-remove-the-file)); previous / next
arrows walk the list you came from. **Conversation** shows the whole thread
as cards, oldest first, with your own replies from Sent marked "from Sent";
a card's text is fetched when you expand it. Mails in Sent are read-only.

### Selection bar

<small class="where">Senders → Select</small>

A floating capsule at the bottom, there only once
something is selected: how many groups and mails you picked, Clear
selection, Unsubscribe, Archive, Move, a More menu (Mark read, AI review,
Export CSV, "Limit to…" - the retention limiter, shown as a removable token
while active - and **Not now…** last) and the **Trash N** button. Tick rows with **Select** in the
Senders toolbar (round checkboxes appear until you press Done; on a wide
screen they also show when you hover a row, on a phone only in Select mode),
or press `x` on the focused row. Destructive actions ask first in an in-app confirmation
that names what they affect (e.g. "618 mails from 6 groups will be
affected"), mentions skipped protected senders and mails, and focuses
Cancel; on a phone it is a bottom sheet.

### Filter menu

<small class="where">Senders → Filter</small>

The Filter button in the Senders toolbar (a sheet on
phones) holds the one-tap filters: quick filters (AI-safe groups, Not yet
unsubscribed, plus New senders and Still mailing when there are any),
**Inactive for: 6+ months | 1+ year | 2+ years**, your saved filters,
"Save current filter…", "Build a filter…" and "Describe a filter (AI)…".
Each row shows how many groups it matches. The Filter button lights up and the
active filter shows as a removable token next to the filter box; filters never
combine - use the filter box for that. Pick a filter to apply it, pick it
again to switch it off. While a filter is active, a **Select all N matches**
bar tops the list: it selects every match (across all pages; protected
groups stay unselected and are counted), and once they are all selected it
reads "All N matches selected" with a Clear that un-selects exactly those.

### Filter builder

<small class="where">Senders → sliders button</small>

The sliders button next to the filter box (Senders
toolbar) opens a click-together builder (category, AI verdict, age, unread
%, attachments, flags such as "not yet unsubscribed", "rarely engaged
with" or "graded C or worse"); on phones it opens as a bottom sheet. It writes the same filter
syntax you can type, and the result can be saved as a preset.

### Saved filters

<small class="where">Senders → Filter → your saved filters</small>

Save the current filter query under a name and
recall it with one tap from the Filter button's menu (a sheet on phones),
next to the built-in quick filters; edit a saved preset's query later with the same filter builder, or
delete it. Account-scoped like everything else.

### Sort menu

<small class="where">Senders → sort control</small>

The sort control next to the filter box (an icon on phones)
opens a menu with "Sort by" (the columns of the list) and "Order"
(Ascending / Descending); the column headers still toggle with one click.
In the Sender grouping the keys end with [Grade](#sender-grade) (Descending =
worst first). The mail lists use the same menu pattern for Date / Size.

### New senders

<small class="where">Senders → Filter → New senders</small>

A sender new to the mailbox since your last few
scans gets a 🆕 badge and shows up under a one-tap "New senders" entry in the Filter
menu (`is:new`), so it doesn't get lost among a thousand others - block,
protect or unsubscribe right from there. Purely a read-only signal (first
scan seeds silently, nothing is ever auto-actioned); the window it stays
flagged for (default 7 days) is configurable in settings.

### Sender changes

<small class="where">Overview → Last week · Senders → `is:louder` / `is:back` · Insights → Statistics</small>

A sender waking up often means your address was passed on, or a win-back
campaign. Each scan keeps a small number per sender and week (how many mails
reached the mailbox - no subjects, about 26 weeks, per user and account) and
the time of the sender's last mail, because the mail still in the mailbox cannot
tell: a sender you cleaned would look "louder" next to the few mails left.

- **Got louder** - in the window of the card (the last 7 days, or the part of
  "since your last visit" inside them) the sender sent more than twice its usual
  week (the median of its counted weeks, up to 26) and at least 4 mails. A sender
  needs three weeks of history to have a usual week at all.
- **Came back** - the first mail after 6 or more months of silence.
- Before 8 weeks of counts exist, only senders you never cleaned are compared
  (Inboxrake remembers whose mail it moved out; for what happened earlier the
  audit log is read). A "came back" that rests on mail from before the counting
  began is held to the same rule.

The Overview's **Last week** card gets up to two more rows after its other ones -
"2 senders got louder" and "1 came back after 14 months" - only when there is
something. Each opens Senders with the new filter word `is:louder` or `is:back`
(group filters in both parsers, so [rules](filters.md) can use them too; `in:`
narrows the window). The rows stay as they are, no new pill; one line above the
list says why they are there, and the sender's arrival strip gets one line ("Last
7 days: 4 mails - more than twice its usual week"). **Statistics** gets a card
**Changes in the last 30 days** after When mail arrives, with the fitting action
per sender - Unsubscribe…, Block… (asks first, as everywhere) or Show mails
(protected senders and people you have written to only get Show mails); senders already named in What stands out
are left out, and without a change there is no card. "Went quiet" is left out on
purpose - Inactive, the quiet-senders card and Subscriptions' "Looks unused"
cover it. Nothing changes by itself; there is no AI in it. An older release
ignores the new file (`SENDER_CHANGES_PATH`).

### Never replied signal

<small class="where">Senders → every row · filters</small>

Each scan also reads the To/Cc headers of
your Sent folder (headers only, cached across scans): groups you have
written to get a ↩ replied tag, filter with `is:replied` /
`is:noreply-ever`, and the AI leans towards keeping senders you actually
correspond with.

### Engagement score

<small class="where">Senders → every row</small>

Every group gets a 0-100 score for how much you
actually engage with it, computed locally from what a scan already
knows: the share of its mails you read (the backbone), a strong boost if
you have written to its senders, a damping factor for newsletters/bulk
mail, and a fade for senders that have been silent for months. It shows
as a small three-step meter on each row (tap or hover for the breakdown), sorts
via "Sort: engagement", and filters with `eng:low` / `eng:medium` /
`eng:high` (tiers <=33 / 34-66 / >=67) - usable in rules and saved
presets, e.g. `eng:low age:>1y`. The score is never sent to the AI.

### Sender grade

<small class="where">Senders → a sender → report card · Senders → Sort → Grade · Insights → Statistics</small>

Every sender gets a grade from A to F and one plain sentence ("loud and
ignored", "quiet and useful", "tracks you, but you read it"), so a sender you
have never thought about shows what it is. The grade lives where you ask for
it and nowhere else: the sender pane gets a **report card** box - after "What
they send" and the waiting line, before the Mails list - with the grade, the
sentence and the six checks behind it, each with its value and a ✓ / ✗ / –:

- how much of the sender's mail you open,
- how often it mails (mails a week over the time it has been mailing),
- tracking (a pixel or click-tracking links; from the local body index, "not
  checked" without it),
- whether it offers a one-click unsubscribe (an https link plus the `List-Unsubscribe-Post`
  header - the way Inboxrake unsubscribes in one step; a mailto or plain http link is not),
- whether it stops when asked (the unsubscribe watchdog: "stopped" only after 48 hours
  without mail since you unsubscribed, "too early" before that),
- the average mail size.

Each good sign is +1, each bad one -1, a sender that **keeps mailing after you
unsubscribed counts -2**; 3 points or more is an A, 2 a B, 0-1 a C, -1 to -2 a
D and -3 or less an F. People you have written to never grade below C. The
weights are fixed in the app and printed under **How grades work** in the box;
there are no switches, no AI and nothing leaves the server - the grade is worked
out again whenever the list loads, nothing is stored, and a grade never acts on
its own (protected senders and pinned mails stay out of every cleanup as before).

In the Senders list (Sender grouping) the sort menu ends with **Grade**;
Descending is worst first. Only while you sort by grade does each row show its
letter, after its status pill; in every other sort the rows are exactly as
before. Filter with `grade:d`, `grade:<=c` (C or worse) or `grade:>=b` (B or
better) - also in rules and saved filters, and in the filter builder - and see
how your senders spread over A-F, and how much of your mail the D and F senders
send, in the last card of Statistics ("Show them" opens the list filtered to
them).

### Filing senders in Smart

<small class="where">Senders → Smart → pooled row</small>

Tick senders in a pooled row and choose
"File in Smart as…" (a kind, or one of your own categories) to decide
where a sender - or its whole company - belongs. It only places the
sender: no mail is moved, it is remembered (per user, on your server
only, never sent to an AI), undoable, and a sender's detail view shows
how it is filed and why. After an AI sorting run you can keep its answers
as your own rules too; clearer mail still wins over a kept answer.
Settings -> Filed senders lists everything Inboxrake knows this way as a
grouped list - searchable, filterable (All / By you / AI / Unused), with
"Change group" and "Forget" per entry and, in the "…" menus, "Remove unused",
the AI-answer actions, sorting (Sort by / Order) and download / upload of
just this list.

### Moving mails (folder picker)

<small class="where">Move (sender, selection or opened mail)</small>

Every Move (a sender's mails, selected
mails, one opened mail) uses a searchable folder list with mail counts and
your folder hierarchy; "Suggested" offers your Archive folder and the folders
you moved to recently (remembered per account in this browser, and only once a
move really went through). It is a popover on wide screens and a bottom sheet
on phones. When you move everything from one sender or domain you can switch
on **Always move new mail from <sender> here**: after the move this creates a
rule (manual schedule: it runs only when you run it) that starts in report
mode, so nothing is moved automatically until you arm it in Rules. The last
row under All folders is **New folder…**: it makes the folder on the mail
server and picks it for this move (and for the rule, if you switched that on).

### Keyboard shortcuts

<small class="where">Senders (wide screens)</small>

On the Senders page (grouped views), `j`/`k` (or
↑/↓) move through the list, `Enter` or `o` opens the group, `x` selects it,
`#` trashes the selection (or the focused group; it still asks first), `/`
jumps to the filter box and `Esc` closes the side pane. In the All mails
view only `/` and `Esc` apply.

</div>

## Clean up

The tools that remove mail: suggestions, swipe triage, copies, attachments, Trash and Junk, and unsubscribing.

<div class="area">

![The Duplicates page on a phone with the button that removes the extra copies](screenshots/phone-duplicates-dark.png)

### Suggestions

<small class="where">Overview → Next steps</small>

After a scan, the Overview's "Next steps" suggest a few cleanups (old
newsletters you never open, quiet low-engagement senders, mail from senders
you already unsubscribed from, big old attachments, what the AI rated safe)
with how much each frees. Review opens the Senders page with the step's
filter in the box and its matches selected ("Review N" in the header does
that for the steps you ticked); Clean up goes straight to the
usual Trash confirm (protected senders skipped, Undo afterwards); the x
("Not now" on phones, in the More menu) hides a step until a later scan finds
25 % more.

### Mail past its date

<small class="where">Overview → Next steps (one more line) · All mail → `is:expired`, `expired:`, `is:auto`</small>

Some mail is only useful until a date. Under the suggestions, Next steps gets
one more line, **Mail past its date** (like the subscriptions line: only a
**Review** button, outside the top three and outside "Review N"; it is shown
from 10 mails or 5 MB, like the cards). Review opens a sheet with one ticked
row per reason:

- **Sign-in codes and links, older than a day** ("Your sign-in code",
  "Confirm your email address").
- **Updates for parcels that have arrived** - a shipping update whose order
  (the order number in the subject) has a *later* "delivered" mail of the same
  sender, delivered 3 or more days ago. "Out for delivery" or "will be
  delivered" is not "delivered".
- **Appointments and events that are over** - a reminder whose date in the
  subject has passed ("on 12 Nov", "12.11.", a weekday, "tomorrow"); a reminder
  without a date counts after 30 days.
- **Offers that have ended** ("Deal ends at midnight", "Sale ends Sunday") -
  **unticked** by default, because a coupon code in it may still be wanted.

Three more rows come last, for **automatic mail** - mail a machine sent in
answer to yours, useful for a day and clutter for years. All three wait a week
before they are listed:

- **Out-of-office replies, older than a week** - a mail program's own subject
  at the start of the mail ("Automatic reply: …", "Abwesenheitsnotiz: …"), or
  the mail's `Auto-Submitted: auto-replied` header when the subject says
  nothing else (a ticket confirmation, a parcel update, a read receipt or a
  calendar answer is no out-of-office reply). "Out of office: 23-27 Dec" alone is
  somebody's mail, and so is a reply or forward ("Re: Automatic reply: …"): they
  only count with that header.
- **Delivery failures, older than a week** - a delivery status report, or a
  mail server's exact subject ("Undelivered Mail Returned to Sender",
  "Undeliverable: …", "Unzustellbar: …"). A looser phrase ("Mail delivery
  failed", "Returned mail: …") counts only from a mailer-daemon sender or
  with a machine's `Auto-Submitted` header; a reply or forward is
  somebody's mail; a subject about a parcel is never one.
- **Read receipts and calendar answers** - **unticked**, like offers. Only
  with the matching header: a read receipt (a disposition-notification report)
  or a calendar answer (an invitation reply, a `text/calendar` part with
  `METHOD:REPLY`). A subject such as "Read: …" or "Accepted: your application"
  is never enough on its own. The scan reads these headers (`Auto-Submitted`
  and the report type of the `Content-Type`; for mail it already knows it does
  so on the next scan, in the same request that refreshes the flags), and the
  calendar answers are recognised by the [Attachments](#attachments) analysis -
  run it once and they appear.

It is found from the subject and the date (and, for automatic mail, the
headers), on your server, with no AI; English and German. The receipt, invoice
or booking of the same order or appointment is never listed - the sheet says
how many it keeps ("Kept: N", **Show them** opens All mail on them). Protected
mails and mail from protected senders are never listed either, and neither is
automatic mail that is in one of [Keep-safe's](#keep-safe) classes (a job
application, an invoice, a booking, a contract or policy notice, an account
notice): "Automatic reply: Your application for …" stays.

**Move N to Trash…** is the same per-mail step as All mail's
"Trash selected": the usual confirm (with the Keep-safe box on a big move - the
"Account & security mails" class stays off by default), the background job and
Undo. **Open in All mail** shows the mails of the ticked rows (`expired:events`,
`expired:codes,offers`, ...); with every row or none ticked it shows the whole
list, `is:expired` (it narrows with other per-mail words, see
[Filter syntax](filters.md)); `is:auto` is the same list narrowed to the
automatic mail (out-of-office replies, delivery failures, read receipts and
calendar answers), and the filter builder's "automatic mail" button writes it.
Nothing is stored: every answer is worked out from the scan, so a later scan or
a new pin changes it at once.

It sits next to the recipe "Only the newest shipping update": that one keeps
each sender's newest shipping mail, delivered or not; this one only lists
updates whose parcel has arrived, across senders, and keeps the receipts.

### Weekly check-in

<small class="where">Overview → Next steps (the last line) · the activity digest mail · Settings › Notifications</small>

Inboxrake has several places that ask for a look. The **Weekly check-in**
walks through them in one go, about two minutes, once a week. Next steps gets
one more line at its very end - "6 things this week · about 2 minutes ·
**Start**" (after the suggestions, the subscriptions line and mail past its
date; outside "Review N" and the top three). **Start** opens a stepper with one
step per place that has something, skipping the empty ones, always in this
order:

- **New senders** - the list of Senders › `is:new`; **Keep** (leave it), **Unsubscribe…**, **Block…**.
- **Still mailing after you unsubscribed** - Senders › `is:still-mailing`; **Block…**, **Trash…**.
- **Mail past its date** - the reasons and ticks of that sheet, with **Move N to Trash…**, **Show them**, **Open in All mail**.
- **Replies overdue** - the overdue mails of [Waiting for a reply](#waiting-for-a-reply), with **Remind me** and **No answer needed**.
- **Rule checkup** - the findings of the [Rule checkup](#rule-checkup), with **Edit…**, **Delete…**, **Compare**, **Show the N senders** and **Ignore**.
- **Junk waiting** - the senders in your Junk folder, with **Not junk**, **Block…** and **Trash**.

Nothing new happens inside a step: every action is the one that place already
has, with its own confirm, its own Undo and its own entry in Activity (the
sender, reply and Junk steps list their first eight rows and point at the full
page for the rest).
**Skip** moves on, **Back** goes back, and closing keeps your place until the
week is over (this browser, per account; the line then says **Continue**). The
closing card only counts what you did - "5 steps · 47 mails past their date to
Trash · 2 senders blocked · 1 reminder set" - and says nothing for what you
skipped.

The window is the one of Overview's **Last week | Since last visit** card: the
last 7 days, or the time since your last visit (new senders and senders still
mailing are counted over it; mail past its date, replies, the checkup and
Junk are as they are now). The count is local, with no AI, and nothing is sent
anywhere.

Two more ways in: the [activity digest mail](#activity-digest-email) gets one
more button, **Start your weekly check-in** (the last one, after the others,
which keep their targets), and - unless you switch it off - a push on **Monday
at 09:00** (Settings › Notifications → *Remind me of my weekly check-in*, on by
default for everyone who has notifications set up; the server's clock, like the
digest). It says only "Your weekly check-in: 6 things" and how long that takes -
no sender, no subject, no address - and is not sent when there is nothing, nor
to a device that is looking at Inboxrake. Both links name the account, so they
open that account's check-in whichever one the app has selected (with several
accounts, the push also names the account in its second line). They work in a
browser that has never opened Inboxrake, too: the app first settles on the
account, then opens the check-in. Tapping the notification while Inboxrake is
open in the background brings it to the front and follows the link, without a
reload (this goes for every notification, not just this one).

### What they send

<small class="where">Senders → a sender → What they send · Rules → Apply to → only one kind of mail · All mail → `kind:`</small>

Many senders mix mail you need with mail you don't: the same shop sends order
confirmations, shipping updates and ads. The sender pane gets a **What they
send** box - between the arrival strip and the Mails list - for a single sender
(a Sender row, or a Smart row that is one sender; not a pooled Smart row) that
sends **two kinds or more**. One row per kind, with its mails, size and how much
you open (for shipping updates: when the last one came).

The kind is read from the subject, on your server, with no AI, by the patterns
Smart and Keep-safe already use, and stored with the scan:

- **Order confirmations**, **Shipping updates**, **Invoices and receipts**,
  **Appointments and bookings**, **Job applications**, **Support and
  inquiries**, **Account and security** - the purposes of the Smart patterns
  (a shipping update is the shipping pattern; a return or a refund is none).
- **Ads and offers** - newsletter-style mail that has no purpose at all and a
  promotional subject ("20% off", "New arrivals", "Deal ends at midnight").
  The List-Unsubscribe header alone is not enough: shops, banks and travel sites
  send receipts and codes through the same system.

A mail has one kind or none. Where it is not clear, it has none: a subject that
matches two purposes, mail from a freemail address (people, not shops), and
anything that talks about an order, a parcel, a payment, a booking, a trip, a
code, a contract or an account never becomes an ad - an ad that says "order
now" is left unclassified. A pickup code or a PIN is never a shipping update. Mails of
no kind are not in any row (they are the gap in the bar above the rows).

Each row has:

- **Show** - narrows the Mails list below to that kind, as a chip next to the
  heading that you can remove (the same button again turns it off).
- **Trash N** - the same step as "Trash selected": the usual confirm, the
  Keep-safe box above 20 mails, the background job, Undo and the Activity log.
  Protected (pinned) mails are never counted or moved.
- **⋯** - **Archive these N**, **Move these N…**, **Mark these as read** and
  **Protect these N** (they pin the mails of the kind; the same shield as
  everywhere), all through the usual confirm and Undo; and, apart,
  **Always trash their <kind>…** (see below).

On a phone a row is one button with a chevron that opens a sheet with the same
actions.

**Always trash their ads…** asks first, then makes an ordinary rule: *When Sender
groups match `from:<address>` then move to Trash, only ads and offers, daily*. It
starts in **Report only** like every rule (nothing moves until you have seen
its report and switched it on). The rule editor has a third choice in the slot
where "keep newest N" and "only mails older than N days" sit: **only one kind of
mail**, with the kind to pick. The three are exclusive. A rule limited to a kind
acts on the mails of that kind only, takes protected senders, pinned mails and
Keep-safe like any other trash rule, and is compared by the
[Rule checkup](#rule-checkup) on the mails it really acts on. A kind a rule does
not find (the sender never sent it) shows up there as "never matches".

The filter word `kind:ads` (also `orders`, `shipping`, `invoices`,
`appointments`, `jobs`, `support`, `accounts`) narrows **All mail** to one kind;
see [Filter syntax](filters.md). It is not a group word and not a rule word.

Rolling back to an older version is safe: it ignores the kind in the index (the
next scan reads it afresh). A rule limited to a kind is stored - and exported -
with an action an older version does not know, so that version refuses to run,
arm or edit it ("bad action", nothing is queued) instead of running it on all of
the sender's mail, and skips it when you import a backup. After a rollback,
delete such rules or leave them off; this version reads them as before.

### Swipe triage

<small class="where">Clean up → Triage</small>

Triage (sidebar: Clean up; phones: the Clean up tab)
deals out the groups of the current list as a stack of cards: swipe left to
Trash, right to Keep, up to Unsubscribe - or use the round buttons or the
arrow keys; a running tally shows your decisions and "Undo last decision"
takes the previous card back. Nothing happens while you decide; at the end
one confirm names every decision, then protects, unsubscribes and trashes
(with the usual Undo).

### Duplicates

<small class="where">Clean up → Duplicates</small>

Opens with one number
and one button: **Remove N copies** keeps the newest copy of every identical
set and moves the rest to Trash through the usual confirm and Undo (sets that
contain a pinned mail or a protected sender are left alone and counted).
**Review each** switches to manual selection. Three sections, switched with
"Identical | Versions | Possible". **Identical copies**: mails with
the same Message-ID and the same size (e.g. copies across folders),
grouped into sets with one click to select everything but the newest
copy - the only place that button and the "reclaimable" figure apply.
**Same mail, different versions**: the same Message-ID but different
sizes (a mailing-list copy next to a direct one, a copy whose attachments
another client stripped), plus mails without a usable Message-ID (missing,
or junk such as `<>`) that share sender + subject + size (and the
identical id text, if there is one); the largest copy is tagged, nothing
is selected for you. Two mails with their own, different Message-IDs (say,
two monthly statements) are never copies or versions of each other; at
most they show up under **Possible duplicates**: the same sender and
subject sent within ten minutes of each other (so they may differ in
content), never repeating a mail from the first two sections. Nothing
there is selected for you either. **Compare** opens two mails of a set side
by side with the differences highlighted (received, size, folder, read,
Message-ID; a pair switcher walks bigger sets) and lets you move all but the
newest to Trash or choose **Keep all**: that hides the set from the list
(remembered per account; "Show hidden" brings it back). "Select all but
newest" only changes the identical sets - rows you ticked in the other two
sections stay ticked.

### Attachments

<small class="where">Clean up → Attachments</small>

An on-demand
BODYSTRUCTURE pass (structure only, no content downloaded). It shows how much
space each kind of file (PDF, images, video, archives, …) takes, which files
were sent again in several mails, and one tile (or list row) per file that
you can filter by kind and age. It adds a 📎 aggregate to groups and
enables the `att:>10m` filter. Selecting a file selects its mail(s); **Move
to Trash** moves the whole mail (reversible as always), and **Keep the mails,
remove the files…** (before it in the selection bar) frees the space and keeps
the messages - see below.

#### Keep the mail, remove the file

An IMAP mailbox cannot change a mail, so Inboxrake makes a new one: it reads
the full mail from your server (never anywhere else, and never sent to an AI),
builds the same mail without the chosen files - every header, the Message-ID,
the text and the files you keep are as they were, a short note says what was
removed and when - and saves it in the same folder with the original's date and
flags. Only after it has read the copy back and checked it (same Message-ID, the
kept parts byte for byte, the files gone, flags and date) does the original go
to Trash, as any other move, with one **Undo** step that swaps them back (the
original out of Trash, the lighter copy into it) until Trash is emptied. Space
is freed when Trash is emptied, as today.

The confirm lists each file with a tick (files in mails that Keep-safe covers -
invoices, contracts… - start unticked, with the reason) and offers **Download
the files first** (.zip, built on your server from the originals; nothing
leaves it otherwise). In the mail reader, tapping an attachment chip opens a
menu with **Remove the file, keep the mail…** for that one file. The mail shows
chips for the removed files and a note under its text.

What it will not do: a **pinned** mail or one from a **protected sender** stops
the whole action and is named (untick or unpin first, as for Move to Trash);
**signed or encrypted** mail (S/MIME, PGP) is left as it is, because taking a
part out would break the signature; a mail over 64 MB, one without a
Message-ID, one flagged for deletion, and a Proton Bridge mail that also sits in
a `Labels/…` folder (or lives in one) are left too, each with its reason. **Gmail
accounts are off**: Gmail keeps one mail per Message-ID, so a copy that has to
share the original's Message-ID cannot be made there without risking the mail.
A mail is cut only of the files the confirm listed for it, and the feature waits
while a scan, a move or a folder operation runs. A copy that does not pass the
check is taken out again so the original is the only one - and so is a copy a
crash left behind (Inboxrake writes down each copy before it makes it and
settles what is left at the next start or the next removal - holding the
mailbox like a folder operation, so no removal can start meanwhile - and only ever
a copy whose original is still there). The copy carries an `X-Inboxrake-Removed` header
(one line per file): that - not the shared Message-ID - is how Undo, the Time
machine and Duplicates tell the copy from the original (a copy never counts as
an identical copy; Duplicates tags it **Files removed**). A Time machine restore
that went back through such a step cannot be undone as one step - it is refused
with a reason, nothing moves, and the originals stay in their folders.

### Trash

<small class="where">Clean up → Trash</small>

Trash in the sidebar (Clean up; on a phone the Clean up
tab), with the count as of the last scan, opens the real Trash (also mail
deleted outside the app). A card shows how much space it holds and the
**Empty automatically** switch (see [Purge rules](#purge-rules-trash-and-junk)). You can search
it, **Restore** any mail with the button on its row (back to the Inbox),
use **Select** to restore several to any folder, or empty it with "Empty
Trash" at the bottom, which always asks first, naming how many mails will
be deleted permanently.

### Junk

<small class="where">Clean up → Junk</small>

Junk in the same place lists the junk mails by sender, as
checked by your mail server. Each sender has **Not junk** (moves its mails
back to your inbox, undoable; your mail server learns from that too if it
supports it, and Inboxrake then offers to protect the sender), **Block** and
a move to Trash. Senders you have replied to before are tagged "known" and
gathered under a banner ("N senders you know - you replied to them before,
probably not junk") with a "Show" button that lists only them.

### Not now (snooze)

<small class="where">Sender detail › More, mail reader ⋯, selection bars › More · Clean up → Snoozed</small>

**Not now…** hides mail until a time you pick. It is the **last item** of three
menus that were already there: a sender's **More** (it snoozes that sender's
**unread** mails), the mail reader's **⋯** (that one mail, e.g. an invoice
"until 1 Dec", so it is on top when you have to pay it) and the **More** of a
selection bar (the ticked senders' unread mails in Senders, the ticked mails
in All mail and in a sender's mail list). It opens a small popover beside the
menu: *Later today* (18:00), *Tomorrow morning* (08:00), *Monday morning*
(the coming Monday, 08:00), *Next weekend* (the first Saturday, 09:00, that is
more than two days away - on a Friday not tomorrow but the Saturday after) or
*Pick a date…*; the times are your own clock. On a phone it is a bottom sheet
(four tiles, *Pick a date…*, the batch switches), opened from the same menu
item or from **More** on a swiped sender row.

Snoozed mail waits in a folder named **Snoozed** on your mail server (so your
phone's mail app does not show it either). Inboxrake creates it the first time
you snooze, where your server wants your own folders (below `INBOX.` or your
namespace; on Proton Bridge below `Folders/`, so it is `Folders/Snoozed`), and
remembers which folder it made: only that folder is the Snoozed folder. A folder
that merely has the name - one of your own, or one your server owns - is never
taken for it and keeps showing up in scans and Your folders as before (Inboxrake
then makes `Inboxrake Snoozed` beside it). So does a server that keeps the name
for itself: Proton has its own Snoozed folder, so on Proton Bridge it is
`Folders/Inboxrake Snoozed`. The mail's record is written before
the mail moves, so a restart in the middle of a move strands nothing. At the
time you picked, each mail goes back to the folder it came
from (the inbox when that folder is gone), **unread**, on top. Pinned mails are
never snoozed, and mail of a protected sender is skipped when you snooze a
whole sender or a selection (one mail you name yourself is fine). Snoozing is a
move like Move to Trash: it shows in Activity (and the Time machine), and
**Undo** puts the mails back where they were. Mail that waits in **Snoozed** is
not counted anywhere while it is away, like mail in Trash, and **Snoozed** is a
special folder: it is locked in Your folders (no rename, merge or delete, no
mail merged into it), and Move to another account, the copies across accounts
and Remove the file never touch it.

For one sender the popover also has **Every new mail from *sender***: *Deliver
once a day* (18:00) or *once a week* (Saturday 09:00), in the time zone of your
browser. Every new inbox mail from that sender (mail that arrives after you
switched it on; pinned mails excepted, protected senders cannot have a batch) is
held after each scan and the pile arrives together at the next slot, with one
push "Your *sender* batch is here: N mails" if you enabled
[notifications](#settings). Turning a batch off returns what it holds. A batch
only sees new mail when Inboxrake scans, so turn on Auto-scan (Settings →
Auto-scan) for it to catch mail every few minutes. "New" is measured against
the **last scan**: when you switch a batch on, mail that Inboxrake has not
scanned yet (arrived since the last scan) counts as existing, not as new, and is
not held; a changed folder identity on the server (UIDVALIDITY) restarts the
count from the next scan. A mail Inboxrake delivers is not held again while it
stays in the inbox (one you move out and, more than a day later, back in counts
as new again), and a mail that shares its Message-ID with one that is already
snoozed stays where it is.

**Clean up → Snoozed** (the last item of Clean up in the sidebar, the last tile
of the Clean up tab on a phone) lists everything out of sight: the senders and
single mails that wait, each with when it comes back and **Back now**, and the
batches ("*sender* · batch - weekly batch, Sat 09:00 · holds 2 mails") with
**Turn off…**, which asks first and returns what the batch holds. While some of
a sender's mail is snoozed, its pane shows one line - "3 mails snoozed until
tomorrow 08:00" - with **Back now**, after What they send and the waiting line.
The rows get no extra pill. The page checks the folder when it opens: a mail
you moved away in another app is forgotten, not brought back twice. If the
**Snoozed** folder cannot be found (hidden or renamed on the server), the page
says so and keeps what it remembers instead of dropping it
(and makes no second folder while mail waits in the first). Mail that sits in the
folder with no record of it (a record lost, or mail put there by another app)
is listed last, with **Back now** to the inbox - it is never out of sight. A
return that keeps failing - a full or read-only folder - tries three times, then
sends the mail to the inbox, and is not retried every minute. One account holds at
most 5,000 snoozed mails; beyond that Not now refuses before anything moves.
Nothing here uses AI.

### Delete permanently (Trash and Junk)

<small class="where">Clean up → Trash / Junk</small>

On the Trash and Junk pages,
select mails or a sender, delete everything received more than N days ago
("Delete older than…"), or use "Empty Junk". The count is read live from the
server, the confirm shows it (plus the mails from protected senders and the
protected mails that are skipped - they are never deleted; remove the
protection first to delete them) and only exactly those mails are deleted,
on the server, irreversibly. That skipping applies to these actions only:
**"Empty Trash" deletes everything in Trash, protected or not**, and its
confirm says so. Junk mails go through Trash first. Refused while
Trash/Junk is ambiguous and not confirmed in Settings. Nothing is ever
deleted without your click and the confirm.

### Your folders

<small class="where">Clean up → Your folders (on a phone: the last tile of the Clean up tab)</small>

A page for the folders you made yourself. Each folder is a row with its mails,
size (summed from the last scan), newest mail and the rules that use it
(including the "Always move new mail here" rules); a folder the scan does not
read - its switch is off, or an exclude pattern like `Labels/*` keeps it out -
is listed without numbers. Three cards say what looks worth tidying, with the
reason: **look-alike names** (Receipts, Receipts 2019, receipts-old), **empty
folders** and folders that have **gone quiet** (nothing new for three years).
A tap on a card shows just those folders. Inbox and Archive are listed with a
lock; Sent, Drafts, Junk, Trash and the mail provider's own folders (Gmail's
`[Gmail]/…`, All Mail, Starred, Proton Bridge's Folders / Labels parents) are
named in the footer and cannot be changed here - set them in Settings →
Account.
A folder with a special folder below it (a Trash folder inside "Mail") is
locked too: renaming it would rename the special folder with it.

A folder's pane has four actions and the scan switch:

- **Merge into…** moves every mail of the folder into another one (any
  ordinary folder, the Archive folder or the inbox; a similar-named folder is
  suggested) as **one step with an Undo**, through the same reversible move as
  everywhere else. The confirm shows the live count from the mail server. Tick
  **Then delete the empty folder** to remove it afterwards; it only goes on a
  fresh count of 0 (no new mail, no subfolders, no rule pointing at it) and
  Undo creates it again before the mails go back. Mails you pinned or from
  protected senders move along and keep their pin / protection.
- **Rename…** renames the folder (and its subfolders) on the server. Your
  exclude list, the folder's scan switch, the stored Undo steps and the Time
  machine's points follow the new name, and a scan starts.
- **Delete folder** is only offered for empty folders. The mail server is
  asked at that moment (not the scan): any mail left, a subfolder or a rule
  that moves mail into it refuses the delete. Undo steps that would put mail
  back into the deleted folder recreate it first.
- **Open in All mail** shows the folder's mails (`folder:"…"`, see
  [filters](filters.md#words-only-the-all-mail-list-knows)).
- **Part of the cleanup scan** is the same setting as Settings → Account →
  Folders to scan, in a second place (a folder an exclude pattern covers shows
  the pattern instead of a switch).

**New folder…** (top right; also the last row of the folder picker) creates a
folder below your namespace (`INBOX.…` where the server wants it, `Folders/…`
on Proton Bridge).

**Rules are never changed silently.** When a merge or rename changes where a
rule moves mail, the confirm names the rule; it points at the new folder and
goes back to **Report only**, as every change of a target does, and Undo of a
merge points it back. **Labels** (Gmail labels, Proton Bridge `Labels/…`) can
be renamed, created and - when empty - deleted, but not merged: a mail can
carry several labels and a merge could take the others away, so the page says
so instead of guessing. Nothing runs while a move job, a scan, an Undo or a
copy to another account is running - for the account and for any account that
is the same mailbox under another name - and none of those starts while a
folder is being changed. Every folder action is in Activity.

### Unsubscribe

<small class="where">Sender detail · mail reader · Triage · selection bar</small>

From a group's detail view, from an opened mail, from
Triage or in bulk (select any number of groups), always through one sheet
that shows **how each sender is unsubscribed before anything is sent**:
one click (RFC 8058 one-click POST, done right away), a mail sent from your
address through the account's SMTP server, or a web page you confirm
yourself ("Open page", then "Mark as done"); a sender without a usable link
is listed as not unsubscribable. Optionally tick "Also move their N mails to
Trash" (off by default): once the run finishes, the mails of the senders
that are done are moved to Trash (protected senders, pinned mails and
senders that still need you on their page stay; undoable). The run goes on
in the background with live progress and cancel, and the sheet lists what
happened per sender. Every
outcome (done / needs a confirmation page / failed) is remembered per
sender and survives rescans and restarts, shown as a badge on the
group and filterable with `is:unsubscribed` / `is:not-unsubscribed`
(and `is:still-mailing`, see [Unsubscribe watchdog](#unsubscribe-watchdog)).
Protected senders are always skipped.

### Unsubscribe watchdog

<small class="where">Senders → Filter → Still mailing</small>

A sender you unsubscribed from successfully that
still delivers mail more than two days later is flagged "Still mailing" on
its row, collected under a one-tap Filter-menu entry and the filter
`is:still-mailing`, and can be blocked from its detail view. Based on when
the mail arrived, not its Date header; the digest counts them.

### Bulk workflows

<small class="where">Everywhere</small>

Background deletion queue with live progress and
cancel, global mail search (optionally inside the message text, a
per-account setting: your mail server does that search per query and nothing
is stored, or an opt-in local word index for instant searches - see [Local mail-text search index](#local-mail-text-search-index-opt-in)),
Empty Trash (Trash page), cancellable scans and AI runs.
Results and errors arrive as toasts instead of a status line you have to
scroll back to.

</div>

## Insights

What your mailbox looks like, without changing anything.

<div class="area">

![The Trackers page on a phone: the share of mails with a tracking pixel and who is behind it](screenshots/phone-trackers-dark.png)

### Statistics

<small class="where">Insights → Statistics</small>

Four figure tiles and cards all the way down, with a period
switch (30 days / 12 months / all time) for the volume chart and the mail,
size and unread figures. You also get a category donut (each category has its own colour,
the same on the Overview), top senders with bars (click one to open it), top
domains by size, mails per year, engagement, the AI verdicts, a per-month
cleanup table ("moved to Trash" and, for permanent deletes only, "freed") and
the scan history; it is all persisted across restarts.

**When mail arrives** is a card of its own: 7 weekdays by 24 hours in your
own time zone, one colour in five steps from "fewer" to "more" (a legend always
shows, and **Show as table** lists the same numbers for screen readers and
copying). It follows the period switch and narrows to Newsletters, People or
Orders. Hover a square (tap on a phone) to see the hour, the count and the top
senders; a click opens All mail for exactly that slot. **What stands out**
turns the grid into sentences with an action - most newsletters arrive before
8:00, a sender that mails at the same hour every day (with Unsubscribe), the
weekday evening your shop mail piles up (with Show them), when the people you
write to write to you - and four shares (before 8:00, office hours, after
18:00, weekend). A sender's detail shows the same for that sender: the usual
hours, the weekdays and how many mails a day. Counts only; nothing leaves the
server.

The last card, **Your senders' grades**, shows how your senders spread over A to F
([Sender grade](#sender-grade)), how much of your mail the senders graded D or F
send, and **Show them** (the Senders list filtered with `grade:<=d`).

### Space map

<small class="where">Insights → Space map</small>

The whole mailbox by size,
opening with a sentence ("61 % of your space is mail you barely engage
with") and the space per colour. Switch between **Tiles** (readable tiles
with gaps and names, sized by mail size) and **Rings** (domains inside,
their senders outside; the "Biggest here" list beside it holds every figure).
Tiles are domains; tiny ones fold into an "Other" tile. A tap or click shows
a tile's details (size, share of the mailbox, how often opened, last mail,
AI verdict) with "Show in Senders"; double-tap, double-click or the zoom
button zooms in to its senders. Color by engagement, age of the last mail or
AI verdict. "Select" ticks tiles (protected senders are skipped), and
"Review in Senders" hands exactly those senders to the Sender list's normal
selection for Trash / Archive with the usual confirmation - the map itself
never moves mail.

### Your year in mail

<small class="where">Insights → Your year in mail</small>

A full-screen story of one calendar year, one coloured card per
topic with charts for months, weekdays and hours: how many mails you
received, your loudest senders, the month that buried you, your busiest
weekday and hour, ghost senders (10+ mails, none ever opened), your biggest
mail and what you cleaned up (moves, permanent deletes, unsubscribes, rule
runs). Tap right/left, swipe or use the arrow keys, hold to pause; the intro
has a year switcher. The last card
saves a summary image, generated in your browser with sender names hidden
unless you tick "Show names". Based on the mail in the mailbox now; metadata
only, nothing is uploaded.

### Subscriptions

<small class="where">Insights → Subscriptions</small>

Finds the senders that bill you on a schedule and shows what you still pay
for. A sender whose receipts or invoices arrive monthly (28-35 days, give or
take 4) or yearly (365 days, give or take 10), at least three times, is a
subscription. Each row shows how often, since when, the **next expected
receipt** (a yearly renewal gets an "in N days" pill from 60 days out), the **amount** when
the receipt's subject names it ("Your receipt - €7.99"; euro, dollar, pound
and Swiss franc, both decimal styles) and **Still in use?**: green when
there was a sign-in or security alert from the same company, or you opened
one of its other mails, in the last 90 days; orange ("Unused since Mar",
"Never opened") when not. The tiles above sum the monthly cost of the ones
with an amount (a yearly price divided by twelve; other currencies are named,
not added), count the ones that look unused and the yearly ones renewing
within 60 days. The pane of a service shows the receipts so far, the total since the
start, one square per month (the next one outlined), the latest receipts and
four actions: **Remind me 3 days before** (a notification when the next
receipt is due, through the same Web Push and in-app channels as the job
notifications; once per expected date), **.ics** (a calendar file built in
your browser), **Keep the receipts** (pins them, so no bulk action touches
them) and **Not a subscription** (hides it; "Show hidden" brings it back).
Inboxrake never cancels anything and never follows a link - "Open the latest
receipt" opens the mail, which usually links to your account. When something
looks unused, the Overview's Next steps gets a line for it.

It is all read from mail already in the scan - no AI, no mail text. Where
the subject names no amount the column says "not in subject"; the link
"Find amounts in the receipt text" (or Settings · General) switches on an
**opt-in**: Inboxrake then reads the text of the **latest receipt** of such a
subscription, on your own server through your own mail connection, and keeps
only the amount and its currency. Nothing is sent anywhere, and switching it
off forgets the amounts it found. It is off by default.

### Waiting for a reply

<small class="where">Insights → Waiting for a reply</small>

Lists the mails **you sent** where the last word is yours - nobody has
answered. It is **off until you switch it on per account** (Settings ›
Account → **Watch my sent mail for replies**); an account that does not
switch it on reads nothing more than before. Switched on, the scan also reads
your Sent folder's headers (Message-ID, date, subject, From, To / Cc,
In-Reply-To, References; never a mail body) for the last 90 days, and after
that only what is new each time. **The first scan after switching it on reads
those 90 days.** Switching it off deletes that index again, together with the
reminders you set on it.

A sent mail is **open** when it went to at least one person (your own
addresses, `no-reply` style addresses and list or newsletter senders are not
people), it is your **latest** mail of its conversation (the same In-Reply-To
/ References matching as the Conversation view) and nothing newer in that
conversation came back from one of those people. Their newsletters are never
an answer. An answer you moved to Trash or that landed in Junk still counts:
while it is switched on, each scan also brings the cached Junk and Trash up to
date (headers only; the first time it reads what is in them, as opening those
pages does) so a reply that went straight to Junk is seen. A
reply in a folder Inboxrake does not scan (for example Gmail's All Mail only)
is not seen, so that mail stays on the list until you mark it "No answer
needed".

It is **overdue** when it has waited longer than that person usually takes to
answer you: the median over their earlier answered conversations (at least
two of them, never less than a day), shown in the pane as "They usually answer
you within 3 days (2 earlier conversations)". Without that history - or when
you choose **Fixed days** (Settings › Notifications) - it is overdue after 2,
3 or 7 days (3 by default).

The page has three tiles (overdue, open, and how fast your contacts usually
answer) and the list in three views - **Open** (most overdue first),
**Answered** and **No answer needed**. Each row shows the days and the
person's usual time ("9 days · usually 3"). The pane tells the conversation
as a timeline and offers **Remind me** (tomorrow 09:00, Monday, in a week or a
date you pick; a push to your devices with notifications on, plus a line in
the activity digest; it fires once and clears itself when the answer
arrives), **Read conversation** (the Conversation view - it now also shows
your open sent mail), **No answer needed** (takes it off the list; "Bring it
back" undoes it) and **Open sender**. On a phone swipe a row left for No
answer needed and right for Remind me (tomorrow). A sender's pane gets one
line - "You're waiting for their reply since 16 Nov · usually 3 days" - while
you wait on that sender, Overview's Last week card gets a row "3 replies
overdue" after its other rows (only when there are any), and the phone's
Insights tab gets a card after Recent activity.

**Settings › Notifications → Waiting for a reply**: *Tell me when a reply is
overdue* (a push for every mail that becomes overdue after you switch it on,
at most a few per check; needs Notifications on, greyed out with the reason
otherwise), *Overdue after* (their usual time | fixed days), *Days* (2, 3 or
7; used while there is no history yet, or always with Fixed days) and *Show
the subject in the notification* (off by default). The push says who and how
long - the person's name, else the company, else "Someone" - and never an
address; the subject only when you switch that on.

Inboxrake never sends mail for you - you reply from your own mail app. It is
all read from headers, with no AI.

### All accounts

<small class="where">Insights → All accounts (from two accounts) · the row after the account cards in the account switcher</small>

One page across your mailboxes - **a page you open, never a mode the app goes
into**. Opening it, or anything you do on it, does not change the account that
is selected; its Overview, Senders, All mail, rules, tools and Settings stay
exactly as they are, for the selected account, with every action. Only
**Open** (a card) and **Open in &lt;account&gt;** (a sender's pane) switch
account, the way the switcher does; **Fix it** opens that
account's settings without switching. With OIDC sign-in each person sees only
their own accounts there; without it everyone shares one set, as everywhere
else. On a phone the page is a card at the end of the Insights tab and a row in
the Accounts sheet.

- **Every mailbox side by side**: size, mails, how many are new since you last
  looked at that account's Overview (else this week), the result of its last
  scan - a failed scan is shown in orange with the time and a **Fix it** -
  and **Open**. **Scan all** scans the accounts one after the other (it goes on
  when you leave the page; an account that is busy or fails does not stop the
  rest and is named). A bar shows where the space is, by account.
- **Same sender, several accounts**: the newsletters and shops that write to
  more than one of your accounts, matched by company domain (also the very
  same address) - or by the exact address for freemail and shared hosts - with
  the mails per account. Protected senders and the people you wrote to are left
  out. The pane offers **Unsubscribe / Trash / Archive / Block in N**: one
  confirm lists every account with its own tick and count (a Trash also with
  the Keep-safe result of that account - "6 look worth keeping - they stay"),
  then **one step per account**, each with its own Undo and Activity entry; the
  toast says "Moved 339 mails to Trash in 3 accounts" with **Undo all 3**.
  Anything else - Move, Protect, labels, rules - is **Open in &lt;account&gt;**.
- **Unsubscribe runs separately in each account**: that account's own method
  (one-click, a mail from that address through that account's SMTP settings, or
  a page you confirm), its own unsubscribe record and its own "still mailing"
  check. **Block in N** creates one daily Block rule per account (existing mail
  stays; use Trash in N for that).
- **Safety, per account**: the confirm reads the numbers again when it opens, so
  a sender you protected after the page loaded is shown as protected and left
  out - and the server refuses a protected sender on these paths whatever the
  page said. Pinned mails stay, the usual Keep-safe applies to a Trash, an
  account that was removed meanwhile is skipped and said so, a failing account
  never stops the others, an unticked account is never called, and Esc does
  nothing while the steps run.

- **Same mails in several accounts**: **exact copies** - the same Message-ID **and**
  the same size - held by two of your accounts, typically a forward (old →
  proton) or mail that was sent to two of your addresses. Per pair of accounts
  the page counts them and offers **Review…**: *keep them in A, trash the copies
  in B*, the other way round, or *just show them* (All mail in the account,
  narrowed to those mails, with a link to the same view in the other). A move to
  Trash is **one step in the account that gives them up**, with its own Undo and
  Activity entry; the account that keeps them is never touched. The step is worked
  out again on the server from both accounts as they are then, and **each copy is
  looked at on both mail servers (read only) right before it moves** - one that is
  no longer there with the same Message-ID and size stays - and it is refused while
  either account is moving mail, or when there are more copies than the number
  you confirmed. Left out, always: two accounts that are **one mailbox** (the
  same login added twice, an alias, a second host name: they are not offered and
  never trashed), a mail without a Message-ID, a Message-ID that is in one account
  more than once (Duplicates handles that), pinned mails and mails of protected
  senders (in the account that would lose them), and every mail that **Move to
  another account** copied - Inboxrake keeps a lasting record of those Message-IDs
  for both accounts (`copied_mails.json`; the job's own ledger keeps only the last
  job), and the page says how many it left out. A copy is trashed, so it is
  reversible; the page reads the scan each account last ran, so scan first if you
  moved mail elsewhere meanwhile.

No AI, no mail server contacted to draw the page (it reads what each account's
last scan holds); only the step that trashes copies looks at the two mailboxes,
read only. Nothing is stored for the page except the record of copied
Message-IDs.

### Your addresses

<small class="where">Insights → Your addresses</small>

Lists every address mail arrived on - your main address, `+tag` addresses, a
catch-all on your own domain, aliases from an alias service (or Firefox Relay's alias domain), an old address
that forwards to you - read from the To / Delivered-To / X-Original-To lines
of the scanned mails (headers only). Per address: who it was given to (its
first sender), how many mails and senders, and a status. **Leak** means an
address that one sender (and the senders you marked "same company") used for at
least 60 days, after which at least two unrelated senders started to write to
it; the row turns orange and the pane tells the story as a timeline with the
strangers and their mail counts. Main addresses and `+tags` never count as
leaked. **Strangers to Junk** and **Block the N** use the normal paths (confirm
with the count, Undo, protected senders and pinned mails are skipped); "Not a
leak?" marks them as related. The first scan after the update also reads the
address of the mails already scanned, with a light header-only request.

With an optional [alias service](configuration.md) (SimpleLogin or addy.io, API
key in Settings → Alias service, off until you add one) you can also **Retire
this alias** (switched off at the service - mails already here stay - and
**Turn back on** any time), make a fresh alias for the sender and move the
strangers' mails to Junk in the same step. Without a service everything else
works; Retire then explains how to switch the alias off by hand. The API key is
stored like the other secrets; the only outbound hosts are the services' API
hosts.

### Trackers

<small class="where">Insights → Trackers</small>

Shows which senders put tracking pixels or click-tracking links in
their mail: a ring with the share of checked mails that carry a pixel, the
hosts behind them ("Who is watching"), the senders that
track most (tap one to see its mails) and "Show all in Senders", plus a small eye badge on each row (tap
for the breakdown) and the `has:tracker` filter. It is detected locally from
the HTML of mails while the local body index is built (generic heuristics,
no vendor lists - hosts are read from your own mail); nothing is loaded,
sent or given to the AI, and only two flags plus plain tracker domains are
kept per mail. Mails indexed before this existed show up under "Check older
mails" (a rebuild of the index, with the usual confirm).

### Your documents

<small class="where">Insights → Your documents (the last item) · a card at the end of the phone's Insights tab</small>

The papers that matter are spread over hundreds of senders. This page lists,
**year by year**, the mails that carry a file **and** read like a document -
four kinds, each a tile you can press to narrow the list:

- **Invoices & bills**, **Contracts & policies** and **Bookings & tickets**:
  the classes [Keep-safe](#keep-safe) already knows, read from the subject the
  same way (plus the contract and insurance-policy words of its own for the
  contract kind).
- **Tax & official**: a new pattern set of generic words in English and German
  (assessment and tax notices, tax certificates, notices from authorities and
  fines, forms such as a W-2, permits). A subject that asks you to rate
  something, and newsletters or promotions, are never tax mail. A subject that
  names an invoice or receipt is an invoice; the contract words win over the weak
  bill words; the first kind that fits is the one shown.

A row shows the day, the sender, the file names and sizes and the kind, and
has three things: **open the mail** (the usual reader, with Previous / Next
through the list), **download its file** (a mail with several files offers a
menu) and **keep it safe** - the same "Protect this mail" pin as everywhere
else, so no bulk action or rule will move it. The file is read from your mail
server when you tap download (the one mail, `BODY.PEEK` - nothing is marked
read), checked to be the mail the scan saw and handed to your browser; nothing
is sent anywhere else and nothing is changed or deleted. The list itself is
built from the scan and the **attachment analysis** - until that has run the
page offers **Analyze** first (the same analysis as on the Attachments page).
Tiny pictures (logos, signatures) and signature, calendar and contact files do
not count as documents; a mail kept in two folders is one document.

**Download 2026…** (the button in the page header, on a phone beside the year)
makes **one `.zip` of the year** on your server for tax time: a dialog lists
the four kinds with what each holds (files, mails, size) - invoices, contracts
and tax mail are ticked, bookings are not - and offers two more choices.

- **The files** go into folders **by kind and month** (`Invoices and bills/2026-11/...`,
  in your language), named as the mail named them (made safe: no paths, no
  reserved characters; a second file of the same name is numbered).
- **Add a list** (ticked): an **`index.csv`** in the root - date, sender,
  subject, file (its place in the `.zip`) and amount. The amount is read from the
  **subject only** (`24,90 €` or `EUR 24.90` next to a currency; never an invoice
  number, never the mail's text or a file) and left empty when the subject names
  no amount or several different ones. Every cell is made safe for a spreadsheet
  (a text starting with `=`, `+`, `-`, `@`, a tab or a line break - or such a
  character right after a `;`, which German and other European Excel settings
  split on - cannot become a formula; the app's other CSV exports got the same
  guard) and the file is UTF-8 with a byte order mark so Excel reads umlauts.
- **Also keep these mails safe** (unticked): the mails that went into the `.zip`
  are protected in the same step - the ordinary "Protect this mail" pin, so the
  rows show them as protected.
- Each mail is read from your mail server once, read only (nothing is marked
  read, changed or deleted); a mail that cannot be read just now (it moved, was
  replaced, is over 64 MB, or has a damaged file) is left out whole and counted in
  the toast. Above the cap of 256 MB the year comes in **several downloads** (the
  dialog says how many, as the server counts them; your browser may ask to allow
  more than one) that belong to one plan: if a scan changes the list between two
  of them the next is refused rather than leaving a mail out or taking it twice -
  start again. A part that fails is tried again at that part (the ones before are
  not saved twice), **Stop after this download** ends the run after the part that is
  running, and closing the dialog after some parts were saved says what was saved
  (and protected). One `.zip` of an account is made at a time, held until the
  download is over, and nothing is left on the server's disk afterwards.

Good to know: it reads only what the last scan and analysis hold (scan again
after new mail arrives), and the year is the date the mail arrived. A download
is refused, with the reason, when the mail on the server is not the one the scan
saw (the folder was renumbered or the mail replaced), is bigger than 64 MB or
is gone. Nothing is stored for the page.

</div>

## Rules & automation

Do it once, then let it repeat - rules, blocking, scheduled digests. Everything automated starts in report mode.

<div class="area">

![The Senders page, where a rule starts from a filter](screenshots/phone-senders-dark.png)

### Rules and scheduler

<small class="where">Clean up → Rules</small>

Save a filter query (same syntax as the filter
box) plus an action as a rule, run it manually or daily/weekly. Rules read
like sentences with a **Report only / Active** switch on each card; a rule is
built from pop-ups in a side panel (a dialog on small screens) with a live
preview of how many senders and mails match. Rules
always start in **report mode** (they only tell you what they would do);
execute mode can be enabled after at least one report run. Every run is
capped at 500 mails, skips protected senders, and uses the normal
Trash/undo pipeline - the scheduler is a background loop inside the
container, no cron needed. The one rule that runs **after each scan** instead
is [a mute](#mute-a-conversation).

### Rule checkup

<small class="where">Clean up → Rules</small>

A **Rule checkup** card on the Rules page - below the assistants' proposals,
above your rules - looks at all of a mailbox's rules together after every scan
and every rule change. It runs on your server, from what is already scanned,
and only reports: nothing is changed by itself, every fix is a button you
press. It finds rules that **overlap** (one leaves mails alone on purpose -
"except the newest N", "if older than N days" - and another takes exactly
those), rules that **conflict** (two rules send the same mails to different
places: archive or Trash, two folders - the one created first acts first),
rules that **point nowhere** (the target folder is gone, so the run would
fail), rules that **never match** (nothing in their last runs, read from
Activity, and nothing now), rules that **only meet protected senders or
mails**, and report-only rules whose last report is **30 days old**. Block
rules are included; Junk and Trash rules are compared with each other only.
The overlap check counts what a run would really touch: the newest-N and
older-than limits, the 500-mail cap, protected senders, protected mails and
Keep-safe.

Each finding names the rules and the senders and says what happens today.
**Edit…** opens the rule in the usual editor (a changed target puts a rule
back in Report only, as every change does), **Delete…** asks first,
**Compare** shows two rules side by side with the senders they share, **Show
the N senders** / **Show the N mails** open Senders / All mail narrowed to
them, and **Ignore** hides a finding until it changes - a rule is edited,
the missing folder is another one, an old report has been renewed and has aged
again (a quiet "N ignored" line brings an ignored finding back at any time). Affected rule cards get a small badge
at the end of the sentence ("overlaps 1", "folder gone") that opens the
finding; when all is well the card shrinks to one line, "Rule checkup: all
fine". On a phone the card is one row that opens the same list.

### You keep doing this

<small class="where">Clean up → Rules (below the Rule checkup) · Overview → Next steps (one more line) · Settings › General</small>

Every cleanup you do by hand is written to Activity. A small local check (on
your server, no AI, nothing sent anywhere) looks at the last 60 days for **the
same action on the same sender, done by hand, at least 3 times on at least 3
different days** - trash, archive, move to the same folder, or mark as read -
and turns each find into a ready rule: *Deals Daily → move to Trash if older
than 3 days · daily*. The age is the youngest mail you moved each time, rounded
down to 1, 3, 7, 14 or 30 days; the schedule is daily when you did it every few
days and weekly otherwise. Steps you undid never count, nor do the steps of
rules or assistants; a protected sender, a sender an existing rule already
covers, or one you hid is never suggested. Only cleanups you do after the
update count (older Activity entries do not say which sender they were about),
so the first suggestion appears with the third repeat.

The suggestions are a **You keep doing this** card on the Rules page, after the
Rule checkup and before your rules (on a phone, a box after the checkup row),
and one line at the end of Overview → Next steps (a **Review** button that opens
the card; outside the top three and outside "Review N"). Each suggestion shows
what you did and how often ("every 3-5 days · 41 mails · all unread"), the rule
as a sentence like the ones on your rule cards, and **Would catch N mails now**.
**Make it a rule** creates an ordinary rule - it starts in **Report only** and
its report runs once, so nothing moves until you switch it to Active - and
**Not this one** hides that sender for good. **Why these?** lists every step
each suggestion is based on, with its date. When the toast of a cleanup you just
did made a suggestion appear, it also offers **Automate…** next to Undo. These
suggestions come from your own Activity and are separate from the proposals an
AI assistant makes (those keep their card and **Approve…**).

**Settings › General** ends with **Suggest rules from what I do** (on by
default; off: no suggestions, no Overview line, no **Automate…** button) and
**Hidden suggestions · Show**, which brings back the senders you said "Not this
one" to.

### Rule recipes

<small class="where">Clean up → Rules → New rule → From a recipe</small>

**New rule** opens with three ways in: **Blank** (the editor), **From a
recipe** and **Describe it…** (the plain-words filter writer). Nine recipes
cover the common cleanups - newsletters that expire after 30 days, only the
newest shipping update, social pings after 14 days, receipts into their own
folder, quiet senders to the archive, shop mail marked as read, mail from
senders that kept writing after you unsubscribed, big old attachments, the
latest 5 of every newsletter. Each card shows what it would catch on your
mailbox right now; the list is sorted by that number and recipes that catch
nothing come last. **Add** creates an ordinary rule - it starts in **Report
only** and its report runs once - which you then edit, activate or delete
like any other. A new install with no rules sees the top three right on the
Rules page. A recipe that files mail needs its folder to exist (Inboxrake
does not create folders): if there is none, the editor opens so you can pick
one.

### Retention actions

<small class="where">Selection bar → More → Limit to… · Rules</small>

Restrict a bulk action or a rule to "keep the
newest N mails" or "only mails older than N days" per group instead of
the whole group - mutually exclusive, computed against the real mail
list rather than just the group count. A rule has a third choice, "only one
kind of mail" ([What they send](#what-they-send)); it excludes the other two.

### Block a sender or domain

<small class="where">Sender detail → Block</small>

From a group's detail view,
instantly creates a standing daily auto-trash rule for that sender or
domain (optionally trashing what's already there too). Reversible any
time by unblocking, which just deletes the rule; protected senders
can't be blocked.

### Mute a conversation

<small class="where">Mail reader → More → Mute this conversation… · Sender detail in Thread grouping → More</small>

A group thread ("Team dinner", a flat-share plan, a long reply-all) keeps
landing as new mail long after you are done with it. **Mute this
conversation…** (the last item of the reader's More menu, and of the detail
pane's More menu in Thread grouping) turns it off: the new mail of that one
conversation is **archived and marked as read after each scan**. The dialog
says what will happen and offers one extra step, **Also archive the N mails
already in your inbox**, which is one step with Undo.

A mute is a rule, the way [Block](#block-a-sender-or-domain) is: it starts
armed, is listed with your other rules (Last report, Edit, the
[Rule checkup](#rule-checkup), Activity and Undo work as for any rule) and
reads "When Thread groups match `thread:<key>` then archive and mark read,
after each scan". **Unmute** on its card - or **Unmute this conversation** in
the menus - deletes the rule; what it archived stays in Archive. Edit lets you
rename it and choose between *after each scan* and *manual*; the conversation
itself stays.

What a run touches is narrow on purpose:

- **Only this conversation.** Mails are joined by their reply headers (the same
  as the conversation view); subjects never merge them. A new conversation
  from the same people, even with the same subject, is not touched. A reply
  that lists only its parent can change the key Inboxrake gives a thread; the
  mute keeps the conversation's Message-IDs and follows it, so the menus still
  show it as muted.
- **Only new mail.** What was in the conversation when you muted it stays where
  it is (unless you ticked the extra step). Each new mail is handled once: if
  you put one back in your inbox - with Undo or by hand - it stays there.
- **Only from the people who were in it.** A mail from someone who was not in
  the conversation when you muted it is let through.
- **Only in the inbox**, and never **pinned** mail or mail from **protected
  senders**.
- **Nothing is trashed.** Without an Archive folder the mails are only marked
  as read and stay in the inbox.

The rule runs by itself only *after a scan* (manual, automatic or one a rule
asked for); a run with nothing to do leaves nothing in Activity. **Run now**
works as on any rule. The filter word `thread:<key>` ([filters](filters.md))
is the conversation's key; you will not type one by hand.

### Purge rules (Trash and Junk)

<small class="where">Rules → Applies to: Junk or Trash · Trash → Empty automatically</small>

An opt-in kind of rule (Rules ->
"Applies to": Junk or Trash) that deletes mail that has been in that folder for more
than N days (default 30, weekly) **permanently, on the server**. The Trash
page's **Empty automatically** switch is a shortcut for exactly such a rule
(Trash, every sender, by age, once a day): turning it on first shows what
it would delete right now, and only your confirm creates the rule, runs its
report and arms it; changing the age of an armed rule goes through the same
preview and confirm. Turning it off removes a rule the switch made, or only
disarms one you made yourself in Rules. The
days count from when Inboxrake first saw the mail there (so a mail you
trash by mistake today is safe for N days, whatever its date), and the
mail must also have been received more than N days ago; after an upgrade
or a folder reset the count starts again. Nothing creates one without your
confirm; a new one starts in report mode (counts and a sender-level preview, nothing
is deleted), may only be switched to execute after a report run of its
current definition behind a confirm, and goes back to report mode when
its folder, filter or age is edited - or when its account is renamed,
its server / login changes, or the Junk / Trash folder it resolves to
changes (also a folder deleted and re-created). Deleting an account
deletes its purge rules (its ordinary rules stay and stop running). Every run is
capped per run (oldest first; the confirm names the cap), skips protected
senders and protected mails with no override, and deletes through the
same exact-UID path as the manual delete above (refused when the role is
ambiguous, UIDVALIDITY changed or the server lacks UIDPLUS). An empty
filter means all senders in that folder. Audited as `rule:<id>`, counted as permanent
deletes in the digest and statistics.

### Sieve export (Proton only)

<small class="where">Sender detail → More</small>

Generate a Proton Sieve
filter for a sender or domain (move to folder / delete on arrival / mark
read) with a copy button, so future mail never clutters the mailbox
again.

### Activity digest email

<small class="where">Settings → Activity digest</small>

An optional daily/weekly summary per
account (Settings -> Activity digest), laid out like the Overview: mails that
arrived and were cleaned up, your mailbox size, what needs you (for example
senders still mailing after you unsubscribed) and what Inboxrake did since the
last digest (permanently deleted mails/bytes freed, rule previews still
awaiting review, unsubscribe outcomes), sent as a branded HTML +
plain-text mail at a time of day you pick; skipped entirely when
nothing happened, with a "send test digest" button to preview it
first and every send itself audit-logged. Two settings shape the mail:
**Language of the mail** (English or Deutsch; until you save the section it
goes out in English) and **Link to Inboxrake** - the address your Inboxrake is
reachable at (`http://` or `https://`, no `?` or `#`). With it the mail's
buttons open the right page; without it they are left out. When some place
wants a look, the mail ends with one more section, **Your weekly check-in**,
whose **Start your weekly check-in** button comes after all the others and opens
the [weekly check-in](#weekly-check-in) of that account; the other buttons keep
their targets and their order.

</div>

## AI (optional)

Off until you set a provider up. AI only ever sees metadata, never mail bodies - see [Security & privacy](security.md#what-the-optional-ai-review-sends) for exactly what is sent.

<div class="area">

![The Senders page with AI verdicts such as Safe to delete next to senders](screenshots/phone-senders-dark.png)

### AI review

<small class="where">Senders → More → AI review · Settings → AI review</small>

Coarse verdicts per group
(delete-safe/review/keep) and a fine-grained mode that rates every mail
*inside* a group, with selection by rating. Verdicts are cached (by group
key and Message-ID), so rescans and reopened groups cost nothing. Sends
only metadata (addresses, counts, subject lines) - never mail bodies.
Providers: Anthropic API, OpenAI, Claude on Microsoft Foundry, or any
OpenAI-compatible local endpoint (Ollama, LM Studio, vLLM). Token usage
and cost are tracked with a built-in price table.

### AI sorting of Smart's Other row

<small class="where">Senders → Smart → Other</small>

A button on that row
asks your AI to pick one of the fixed kinds (orders, appointments,
applications, support, accounts, newsletters, individuals, other) for the
senders the rules could not place. It shows the scope and cost first,
sends only the sender's name and address, mail count and up to three
recent subject lines (plus your own instructions from Settings, which you
can edit), places senders without moving or deleting any mail, caches each
answer until that sender's mails change, and can be removed again.

### Describe a filter

<small class="where">Senders → Filter → Describe a filter (AI)</small>

With an AI provider set up, "Describe a filter
(AI)…" in the Filter menu turns a sentence ("shop newsletters I have not
opened in a year") into a filter you can read and edit, with a live preview
of how many groups, mails and how much space it matches. Apply it, save it
as a preset, or start a rule from it (rules still begin in report mode).
Only your sentence, the filter syntax and your tag names are sent to the
provider - no mail data - and nothing is selected or changed.

### Connect an AI assistant (MCP)

<small class="where">Settings → AI assistants</small>

An optional endpoint (`/mcp`) so your own assistant (Claude Code,
Cursor, VS Code, Claude Desktop, Codex, ...) can ask questions about your
mailbox: who fills it, what a filter would catch, which rules exist. An admin
switches it on (off by default); each user creates access tokens limited to
chosen accounts, with subject lines opt-in and an expiry. It sees metadata
only - no bodies, no own tags - and cannot send, unsubscribe or delete for
good. With the Propose level it can also suggest a cleanup rule: it
waits in Rules, in report mode, until you approve it, and you are told about
a new one (toast, notification, optional email). With the opt-in Act level it
can also move mail (Trash, Archive, a folder, mark read) from a preview, never
protected or pinned mail, up to a daily limit per token, every step undoable
and shown "by <token>" in Activity; only use that with an assistant you watch.
What it reads goes to the
assistant's own AI provider. See [Connect an AI assistant](assistants.md) for
setup and the privacy notes.

</div>

## Safety

How Inboxrake keeps you from losing mail you wanted.

<div class="area">

![A mail open in the reader, shown as plain text](screenshots/phone-reader-dark.png)

### Safe by design

<small class="where">Everywhere</small>

Deletions are IMAP `MOVE` to Trash (reversible);
the only irreversible actions are the explicit permanent-delete ones in
Trash and Junk (manual, or an opt-in purge rule), which confirm with
counts. UIDVALIDITY is checked before every move, scans are read-only,
UID bookkeeping stays server-side, the container runs as a non-root
user.

### Undo

<small class="where">Toast after a move · Activity</small>

Every move to Trash ends in a toast ("Moved 618 mails to Trash")
with an **Undo** button; older deletions can be restored from the Undo list
in the status line above the list or from the Activity page ("Undo history",
above the audit log) (destination UID and UIDVALIDITY tracking). Undo steps
are kept for 30 days, also across restarts. If a server
cannot identify a moved copy safely, its Undo entry is kept for manual
recovery from the destination.

### Time machine

<small class="where">Activity › Time machine</small>

Go back to a point, not just one step. Activity has a second view next to the
log: the last 30 days as **sessions** (steps less than 30 minutes apart; a
small bar per session) and, for the chosen session, its steps with time,
what was done, by whom (you, a rule or an assistant token) and which senders.
Put the **restore point** line between two steps - drag it, move it with
the arrow keys, or tap a step (the step and everything above it comes back).
Everything above the line wears **Comes back**; what cannot come back says why
(emptied from Trash, deleted for good) and what stays (an unsubscribe the
sender already has) is named too. The card beside the list previews the
result before anything moves: mails and MB, to which folders, from how many
senders, and the rules that would move them again on their next run, with
**Pause** ticked (pausing switches the rule to Report only; it is listed in
the confirm and in Activity). **Restore…** confirms with verb and count and
runs as one job with progress; protected senders and pinned mails stay where
they are. **Pick senders…** brings back only some senders. The restore is one
step in Activity ("Restored N mails to ...") and can be undone like any other
step, which also makes the steps it undid undoable again.

### Protected senders

<small class="where">Sender detail · Settings</small>

Mark addresses or whole domains (a shield
toggle in a group's detail view, or a list in settings) as
never-bulk-delete: selection presets and bulk trash skip them
(trashing one explicitly asks first), and the AI is told - and
forced - to never rate their mails "safe to delete". Filter them with
`is:protected`.

### Protected mails

<small class="where">Mail row in a sender's detail</small>

The same safety net for a single mail: the pin
toggle on a mail row in a group's detail view ("Protect this mail")
makes it exempt from every bulk action - group actions (trash/archive/
move), saved rules and retention actions (also in their report
numbers), selection presets and AI picks (its AI rating is forced to
"keep"). Marking read still works; acting on a protected mail yourself
asks first. "Protect all mails in this group" (in the detail view's ... menu) pins everything currently in a group - later mail isn't covered, that's what the shield is for. It is remembered per account by Message-ID, so it survives
rescans and folder moves. Filter groups with `has:pinned`. (This is a
protection against accidental cleanup, not a PIN code or privacy lock.)

### Keep-safe

<small class="where">Trash confirm · Settings › Keep-safe · Rules</small>

Before any move to Trash of more than 20 mails (a selection, a Suggestion's
Clean up, Swipe triage's Apply, a Space map selection, Search, Attachments,
Duplicates) the confirm checks the mails for things you may need later:
**invoices & receipts, bookings & tickets, contracts & policy notices, job
applications**. They show as a green "N look worth keeping" box inside the
confirm, one row per kind, each ticked and expandable to its subjects. Ticked
mails are protected (see Protected mails) before the move, so it skips them;
the button counts only what really moves. Unticking a kind is the one-click
"no, it's fine". Account & security mail (sign-in codes go stale) is off by
default; **Settings › Keep-safe** switches each kind on or off. With "Check
rule runs too" a rule that moves mail to Trash skips these mails (without
protecting them) and its report and Activity line say how many it kept safe.
Block rules and moves by an AI assistant are not changed. The check reads
only subjects, senders and dates already in the index - no AI, nothing leaves
the server.

### Persistent audit log

<small class="where">Activity</small>

Every mailbox action (trash/archive/move/
mark-read, incl. rule-triggered ones, rule runs, unsubscribes, undo,
empty-trash) is recorded with a timestamp, actor, outcome and bytes
freed - browsable in-app and exportable as CSV.

### Activity

<small class="where">Sidebar bottom · account switcher</small>

This month's cleaning (what you restored with Undo is
subtracted), your undo history as cards, and a timeline of every mailbox
action grouped by month with an ok / failed status; undone actions are
marked "undone" and a failed unsubscribe can be retried right there. The
header switches between this **Log** and the [Time machine](#time-machine).

</div>

## Settings & more

Preferences, look and feel, and the small things around the edges.

<div class="area">

![The Overview page, which follows your appearance and number format settings](screenshots/phone-overview-light.png)

### Settings

<small class="where">Sidebar: the gear · account switcher on a phone</small>

A page with a section list and search; on phones it works like the iOS Settings
app, drilling into one section at a time. Sections: Account (sign-in and scan
status with "Scan now", connection, folders to scan as switches, the
password only shown when you choose Change…), General (appearance,
language, number format, how long the "New" badge stays, Smart's "Own row
from N mails", mail text search), Notifications, Protected senders and
Categories (lists with add and remove buttons), Filed senders, Activity
digest, Auto-scan, AI review and, for the admin, Sign-in & users and Backup
& restore. Changes are staged and saved from a floating bar that only
appears when something changed; leaving with unsaved changes asks first.
**Backup & restore** (config, your labels and AI verdict export + import; all
passwords, tokens and API keys are left out) is under Server for the admin
and under App otherwise.

### Appearance

<small class="where">Account switcher · Settings → General</small>

System (the default: follows your device), Light or Dark,
in the account switcher and under Settings -> General; remembered per browser.

### Number format

<small class="where">Settings → General</small>

Settings -> General -> Number format: Automatic (follows
the language: English "1,732", German "1.732"), or pin one style: `1,234.5`,
`1.234,5` or `1 234,5`. It applies to every count, size and percentage in
the app, is remembered per browser and leaves exports unchanged.

### Installable app and extras

<small class="where">First run · Settings</small>

Installable as a PWA (manifest + icon), optional notifications when
a scan or clean-up you started finishes (below), monthly AI budget cap, a welcome
screen and a short first-run setup (provider -> sign in and test, with
folders as an optional step -> optional password -> first scan; also behind
"Add account"), and error messages that are translated rather than raw
server text.

### Notifications

<small class="where">Settings · Notifications</small>

Switch them on once per device. When a job **you started** ends - Scan now,
a clean-up (move, delete, mark read), AI review or sorting, attachment
analysis, bulk unsubscribe - the server sends a real Web Push, so the
notification arrives with Inboxrake closed. The same goes for a
[subscription reminder](#subscriptions) you switched on (it names the service,
the expected date and amount) and a [reminder or "no answer yet" on a mail you
sent](#waiting-for-a-reply) that you asked for (it names the person - or just
"Someone" - and the days it has waited). Automatic scans and rules never
notify, nor does a cancelled job, and a device that is looking at Inboxrake
right now gets the in-app message instead. The text is short and generic
(for example "Scan finished", with the account and counts under it) and
travels encrypted through the browser vendor's push service; no mail subject
or address is in it - the one exception is a sent mail's subject, which
appears in a "no answer yet" push only when you switch **Show the subject in
the notification** on. "Send test
notification" checks a device. Under the two switches, a **Waiting for a
reply** group sets when such a push goes out, and the last row, **Remind me of
my weekly check-in**, controls the Monday 09:00 push of the [weekly
check-in](#weekly-check-in) - **on by default** for everyone who has
notifications on, and it names nobody (only "Your weekly check-in: 6 things").
Each device belongs to the signed-in user, and notifies about that user's
accounts only.

Requirements: Inboxrake served over **HTTPS**, and the server must be able to
reach the push services over outbound HTTPS (Apple, Google, Mozilla,
Microsoft). **iPhone and iPad** only deliver pushes to an app added to the
Home Screen (Share, then Add to Home Screen; iOS 16.4 or later): open it from
there and turn the switch on. A browser without Web Push keeps the older
in-tab notification while the page is in the background.

### Languages

<small class="where">Settings → General</small>

English and German. Translations live in
`frontend/src/locales/`; to contribute one, copy `de.ts`, translate the
values and register the locale in `frontend/src/i18n.ts`.

### Stack

<small class="where">Under the hood</small>

FastAPI backend (SSE live updates), React + TypeScript +
Tailwind frontend, single container, no external assets at runtime.

### Local mail-text search index (opt-in)

<small class="where">Settings → General → Search inside mail text</small>

Settings -> General -> *Search inside mail text* -> **Local word index**
(needs `INBOXRAKE_SECRET_KEY`) builds, on a button press, a small SQLite
index per account next to the scan snapshots. It stores **no readable mail
text**: for every mail only keyed hashes (HMAC-SHA256 with a key derived
from `INBOXRAKE_SECRET_KEY` plus a random per-index salt) of its distinct
words, and the same message handles the scan snapshot holds. A copied
`/data` therefore reveals no mail content, and an index built under a
different key is unusable until rebuilt. Searches match **whole words**
(case and accents ignored, several words are ANDed) - not word parts or
phrases - and are instant for any provider. The build reads the first
~256 KB of every scanned mail from your server once (cancellable, with
progress); later scans only add new mails and drop vanished ones. Before
anything is read, Settings shows the **estimated disk use** and the free
space of the data volume and asks for confirmation (about 5-6 KB per mail,
up to ~12 KB for text-heavy mail: roughly 0.5-1.2 GB for 100,000 mails; the
build is refused if even the typical estimate would not fit). It is meant
for large mailboxes and slow providers - for a few thousand mails the
server-side search is already fast.
Switching the mode off or deleting the account removes the index.

</div>
