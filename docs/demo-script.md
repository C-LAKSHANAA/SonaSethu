# SonaSetu demo script: six minutes (owner: D; plan Task 7)

The design doc's three demo moments (section 4.1) are the spine: **a mismatch caught live**, **the water
test**, and **the karigar's view**. J-1042 ties them together, and its numbers are the same on every screen,
PDF and message. Rehearse until the six minutes fit with 30 seconds spare. Plan IC5: the full script runs
three times in a row without help.

## Cast and setup

| Role | Who | Holds |
|---|---|---|
| **Narrator** | best speaker | clicker; never touches the demo |
| **Jeweller (counter)** | team member 1 | laptop or tablet on the counter screen, the scale |
| **Karigar (Manjunath)** | team member 2 | a phone in Kannada (or Hindi), the WhatsApp simulator |
| **Backup** | team member 3 | backup video cued, both URLs open, watches the clock |

**On the table:** a 0.001 g jewellery scale with its check weight; a **brass** piece of about 10 g
(the "gold"; never real gold on stage); a small cup of water; thread.

**30 minutes before:**
- `.\infra\up.ps1 -Fixtures`, or the deployed Vercel URL. Open both `/health` URLs, because Render's free
  plan sleeps.
- Log in on the counter as `+919000000002` and on the phone as `+919000000003`. Leave both screens on the
  dashboard.
- Open a second counter tab as the owner, `+919000000001`, on **Karigars**. Only the owner sees that page.
- Agents: the simulator on http://localhost:8100. Send one test message so it's warm.
- Weigh the check weight once. Write down the brass piece's air weight.
- Backup video (`docs/backup-video/sonasetu-demo-backup.mp4`) open and paused at 0:00.

## The script

| Time | Who | Say | Do |
|---|---|---|---|
| **0:00–0:40** | Narrator | "In India's gold job work, a jeweller hands a karigar 100 grams of 22-carat gold and gets back a necklace, a packet of scrap, and an argument. Where did the 3 grams go? The record is the jeweller's notebook. The karigar signs someone else's number, gets paid weeks late, and his 'wastage' is really part of his wage. SonaSetu is a gold ledger both sides create together." | Title slide, then the counter screen |
| **0:40–1:50** — Moment 1: **Do-Kaanta** | Jeweller | "Issuing gold for job J-1043." | Weighs the brass on the scale. Types **100.000** g, sends. |
| | Narrator | "The karigar weighs it too, on his own phone, and neither can see the other's number." | |
| | Karigar | "Mine says ninety-nine point nine six." | Types **99.960**, sends. |
| | Narrator | "SonaSetu blocks it. Both screens show only the difference, 0.040 grams, never the other person's number, so nobody just agrees with the shop. Re-weigh together." | Point at "Readings differ by 0.040 g" on both screens |
| | Both | | Check weight first, then the brass again; both send **100.000**; "Both readings match"; both sign; "Locked. Both sides signed." |
| **1:50–2:50** — Moment 2: **Paani Pariksha** | Jeweller | "The piece is back. Before we settle, the water test." | Open J-1042's issue entry > Water test. Tare the cup, weigh in air (**10.000**), hang it in water (**0.580**). |
| | Narrator | "Density from weight in air over the water it pushes aside. 22-carat gold sits around 17.8. This reads lower: a possible purity drop. A phone and a cup of water, no lab." | "Possible purity drop" |
| | Jeweller | | Start again, water **1.173**: "Not consistent with gold jewellery". "And that one was brass." |
| **2:50–4:10** — **J-1042 settlement** | Narrator | "Now J-1042: 100 grams of 22-carat out, a 95.2-gram necklace and 1.5 grams of scrap back. Everything is in fine gold, so a karat change can't hide as wastage." | Counter: Open settlement |
| | Narrator | "Fine gold issued 91.600, returned 87.203 plus 1.374. Actual loss 3.023 grams, 3.30 percent. They agreed 3 percent, which is 2.748. So 0.275 grams over." | Point at each number |
| | Narrator | "Panch, the neutral agent, checks the loss against what is normal for this kind of work and says **Borderline**, with its reasons, and never names a person. A single bad job never gets anyone flagged; only a pattern does." | Point at Borderline and its reasons. Don't read out the usual range: see "Numbers to know cold". |
| | Narrator | "Labour 42,840 rupees. The 0.275 grams over is valued at the day's rate, which is shown with its source: effective earnings 39,196 rupees 25. Wastage is wages, and both sides see it." | |
| | Jeweller, then Karigar | | Jeweller picks "Deduct at the stated rate", Review, **Yes, I sign this**. Karigar opens the same settlement on the phone, sees the same numbers, signs. |
| **4:10–5:20** — Moment 3: **the karigar's view** | Karigar | (in Kannada or Hindi, to the simulator) "J-1043 casting ho gaya." | Voice note in the simulator |
| | Narrator | "His agent, Saathi, reads it back in his language and waits. Nothing is saved until he says yes. Silence is never consent." | Read-back with yes / no |
| | Karigar | "Haan." | "Saved as a draft, with your confirmation." |
| | Karigar | "Mera hisaab?" | Balances with **three** jewellers |
| | Narrator | "He works for three jewellers. Only SonaSetu sees his whole week: next week is 56 of his 48 hours. So it warns him first, and the job due soonest has a 72 percent chance of being late. Each jeweller sees only 'Fully booked until 27 December', never the other shops." | Phone: My work load (56 of 48 h, 117%). Owner's phone: Karigars shows "Fully booked until 27 Dec 2026". |
| **5:20–5:50** | Narrator | "Signed work becomes his **Sona Patra**, a record he chooses to share, which helps with PM Vishwakarma credit. For the jeweller, the GST job-work challan and ITC-04 come out of the same entries. That's his reason to start." | Show the Sona Patra QR, then the challan PDF |
| **5:50–6:00** | Narrator | "Two scales, one truth. SonaSetu." | Closing slide |

## If something fails

| Problem | Say | Do |
|---|---|---|
| Live screen freezes or the network drops | "Let me show you the recording from this morning." | Backup plays the backup video from the same beat |
| Scale reads something odd | "Real scales drift; that's why the check weight goes first." | Use the noted value |
| The simulator is slow | "The agent is thinking; it's answering in Kannada." | Wait 10 s, then show the reply in the backup video |
| A judge interrupts | Answer in one sentence (`judge-drill.md`), then "and you'll see it in a moment" | Keep the clock |

## Numbers to know cold

These are the numbers **on screen in the demo data** (`-Fixtures`). Say what the audience sees.

**J-1042:**
- **Issued:** 100.000 g at 916, fine 91.600 g.
- **Returned:** piece 95.200 g at 916 (fine 87.203 g); scrap 1.500 g (fine 1.374 g).
- **Loss:** 3.023 g = **3.30%**. Allowance 3.00% = 2.748 g. Excess **0.275 g**. Band **Borderline**.
- **Usual range:** the demo data shows 2.00–3.20%. The live benchmark (D's analytics on the shop prior)
  gives 1.90–3.10%, with an upper limit of 3.49%. The band is Borderline either way. Don't quote the range
  until C's demo data is aligned (D-006).
- **Money:** labour ₹42,840.00. Rate ₹13,250/g (demo rate). Deduction ₹3,643.75. Effective **₹39,196.25**.

**The other two moments:**
- **Water test:** air 10.000 g, water 0.580 g → density 17.19 against 17.84 at issue, "about 21K"; brass
  1.173 g → 8.50.
- **Capacity:**
  - Manjunath this week: 50 of 48 h (104%).
  - Next week: 56 of 48 h (**117%**). The owner sees only "Fully booked until 27 Dec 2026".
  - J-1043: **72%** chance of being late.
