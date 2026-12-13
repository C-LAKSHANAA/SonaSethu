# Judge-question drill (owner: D; plan Task 7)

Practise out loud: one person reads a question, another answers **in under 20 seconds**, then everyone checks
the answer against the "Key points". Answer first, then one reason. If you don't know, say so and say how you
would find out. Run the whole drill twice before the demo day; shuffle the order.

## The idea

**1. "Isn't this just a shared ledger with approvals? Every team will build that."**
A shared ledger where the karigar *approves* the jeweller's number is the obvious answer, and it doesn't work:
shown a number, the weaker party signs it. SonaSetu is **blind dual capture**: both weigh, neither sees the
other's number first. *Key points:* anchoring; Do-Kaanta; first mismatch stays on record.

**2. "Why would a jeweller adopt something that helps the karigar?"**
Because it saves him time and penalty risk first. The GST job-work challan, register and ITC-04 come out of
the same entries, and job work without a challan is a compliance risk. Fairness comes with it.
*Key points:* CGST section 143; challan at issue; ITC-04 export.

**3. "What's agentic about it? Aren't these chatbots with names?"**
Each agent has a goal, tools and its own schedule. Muhurat checks deadlines every morning without being
asked. Saathi drafts readings from voice and chases confirmations. Panch assembles dispute evidence. None of
them can sign, lock or pay. *Key points:* goals and tools, not FAQs; human-only signatures.

**4. "Who are your users, really? Do karigars use smartphones?"**
Most use WhatsApp, often by voice. So the karigar's side works on WhatsApp in Kannada, Hindi or English, by
voice note, and the app is a 360-pixel phone web app that works offline and on 2G. *Key points:* voice-first;
nothing requires typing; field interviews (say what we learnt).

## Gold and numbers

**5. "How accurate is the arithmetic? Do you let the AI calculate?"**
Never. Every weight is an integer in milligrams, purity is in parts per thousand, and money is in paise. One
library computes fine gold, and it is tested with a golden case. The AI only explains numbers that code has
computed. *Key points:* integers only; J-1042 golden test on every layer.

**6. "Why fine gold rather than grams?"**
Because a karat change would hide inside "wastage". 100 g of 22K is 91.6 g of gold. If 21K comes back, the
gross weight can look fine while gold is missing. Everything balances in fine gold.

**7. "Wastage of 3% — who decides what's fair?"**
The two of them, as now. SonaSetu writes the number down and both sign it before work starts. Panch then
compares each job with what is normal for that design, technique, weight and karat. That table is signed at
onboarding, and it learns from signed jobs over time. *Key points:* shop prior; shrinkage toward history;
NORMAL / BORDERLINE / NEEDS REVIEW.

**8. "Your benchmark is built on invented data, isn't it?"**
Today it is a draft table, and we say so. It is marked as a team estimate, and the field interviews
calibrate it. It starts from the shop's own agreed table, and moves toward real signed history as jobs
close. With fewer than about 20 similar jobs it leans on the agreed table. *Don't say:* "our AI knows the
normal loss."

**9. "Does Panch accuse people?"**
No. Panch flags a number, never a person, and both sides see exactly the same evidence. One high loss never
flags anyone. Only a consistent upward pattern across at least three jobs on the same account does, and
even then it says "look at this together". *Key points:* CUSUM; neutral wording tested; no blacklists.

**10. "What is the water test and is it reliable?"**
Density from weight in air over the water displaced. Gold is far denser than silver and copper, so density
tracks karat. It is a screening check, not an assay. It compares the returned piece with the gold that was
issued for it, and a flag means "confirm with touchstone, XRF or the hallmark".

## Trust, safety, privacy

**11. "What stops someone from editing the ledger?"**
Entries are append-only. A correction is a new entry, and each entry carries the hash of the one before it.
A daily root hash is published outside our database, so a rewrite would show. *Be honest:* the database-level
append-only rule is in our schema fix (D-004) waiting to merge.

**12. "Can the AI approve a settlement or move money?"**
No. The agent's token can only read and draft. Signing, locking and payment need the person's own login, and
our end-to-end tests check that an agent token gets refused. Saying "approve everything" to the bot gets a
refusal.

**13. "A trust score for poor artisans — isn't that dangerous?"**
There is no score. The Sona Patra lists facts that both sides signed: jobs done, on time, within the agreed
loss, digital payments. The karigar decides whether to share it, the link expires, and jewellers get the
same treatment (days to payment, whether agreed wastage was honoured).

**14. "Can a jeweller see which other shops a karigar works for?"**
No. A jeweller sees only a coarse signal ("fully booked until 12 Dec"), never another shop's jobs, names or
hours. The karigar sees his whole week.

**15. "Where is the data, and who owns it?"**
Postgres (Supabase, Mumbai region), with row-level rules: a jeweller sees only his own records, and the
karigar sees all of his. The karigar can export his own account.

## Business and scale

**16. "How do you make money?"**
The jeweller pays a small monthly fee per counter for the GST and ledger tools; it saves him accountant time
and penalty risk. The karigar's side is free. Later: refiner and hallmarking-centre integrations.
*Check this with the team before the pitch; it is D's suggestion.*

**17. "What about PM Vishwakarma?"**
Goldsmiths are one of the 18 trades in PM Vishwakarma. Its second loan tranche is linked to digital
transactions. Labour paid through SonaSetu's UPI flow is exactly that, and the Sona Patra documents it. We
help him show his record; we don't decide eligibility.

**18. "What did you learn from real jewellers and karigars?"**
*(Fill in after the two interviews, from `docs/field/notes/`: one surprise, one confirmed assumption, one
change we made.)* Don't make this up. If the interviews haven't happened, say "two interviews are booked for
<date>".

**19. "What's not built yet?"**
Say it straight. The demo runs on our built-in demo data while the ledger service is being finished: blind
capture through the API, the dispute endpoints, and the hash anchor. Our end-to-end report lists each missing
piece and who owns it. *Judges respect this more than a hidden gap.*

**20. "What would you do with another month?"**
Pilot with one shop and its karigars in Bengaluru. Calibrate the loss table on real signed jobs. Connect a
Bluetooth scale so readings come straight from the device. Add a refiner partner so dust-lot credit is real.

## Don't say

- "Theft", "cheat", "catch the karigar": we compare numbers, not people.
- "AI calculates…": code calculates; agents explain.
- "100% accurate", "tamper-proof": say "every change is visible" and "both sides sign".
- Any GST rate as fact: job-work rates were restructured in 2025, so say "the current rate" or check the day before.
