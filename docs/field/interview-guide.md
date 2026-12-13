# Field interviews: guide (owner: D; plan Task 7)

**Goal:** two real conversations, one with a **jeweller** and one with a **karigar**, before the demo. They
check our assumptions and put real numbers into `seed/shop_prior.json`. Each takes about 30–40 minutes.
Bring the printed calibration sheet (`prior-calibration.md`) and the notes template (`notes-template.md`).

> The plan refers to "the six field questions" from the original pitch deck, which was not available to D.
> The six below are **reconstructed** from the design doc's open questions (sections 2.1–2.6 and 3.2).
> If the team has the original list, swap it in; the three extra questions come from the plan word for word.

## Before you start (say this, in their language)

> "We are students building an app for gold job work. We would like to learn how you work: how gold is
> weighed, how wastage is agreed and how payment happens. We will not use your name or your shop's name,
> and we will not record unless you say yes. You can stop at any time or skip any question. Is that okay?"

- Record audio **only** with a clear yes. Otherwise take notes.
- Never ask about income in rupees, tax, or anything that could get someone into trouble. Ask about
  percentages and practice.
- Don't pitch SonaSetu until the end. First listen; then show the J-1042 screen and ask what's wrong with it.

## The six questions (reconstructed)

Ask everyone. **J** = ask the jeweller this way; **K** = ask the karigar this way.

1. **Handover.** "Walk me through the last job, from the gold leaving the counter to the piece coming back.
   Whose scale? Who writes the weight, and where?"
   *Listen for:* notebook or slip; one scale or two; does the karigar see the display; helpers carrying gold.
2. **Wastage (ghat).** "How is the wastage percentage decided? What is normal for a 22K necklace, a bangle, a
   chain, a ring?" *(fill the calibration sheet here)* "What happens when the loss is more than agreed?"
   *Listen for:* fixed per design or negotiated; does it differ by karigar; who is believed.
3. **Scrap and dust (katran, dhool).** "What happens to filings and sweepings? Who sells them to the
   niyariya, how often, and does any of that gold come back to a particular job?"
   *Listen for:* months between sales; whether recovered gold is credited to anyone.
4. **Payment (majoori).** **J:** "When do you usually pay labour after a piece comes back?" **K:** "How long
   after delivery are you usually paid? Cash or UPI?"
   *Listen for:* weeks, not days; month-end squaring; disputes held back from payment.
5. **Deadlines.** "In the last wedding season, what made pieces late?" **K:** "How many pieces did you have
   in hand at the busiest time? How do you say no to a jeweller?"
   *Listen for:* overload across jewellers; stone supply; hallmarking time; fear of losing the relationship.
6. **Records and trust.** "If there is a disagreement about a weight, how is it settled today? What record
   would you trust?" "Do you use WhatsApp voice notes for work?"
   *Listen for:* who has the last word; whether a phone record would be believed; literacy and voice use.

## The three extra questions (from the plan, word for word in meaning)

7. **Who keeps what a karigar saves under the wastage allowance?**
   **K:** "If the allowance is 3% and you only lose 2.4%, who keeps the 0.6%?" **J:** the same question from
   his side. *This decides how SonaSetu labels the "wastage margin" (design doc 2.4).*
8. **How many jewellers does a karigar serve in wedding season?**
   **K:** "How many shops gave you work last season?" **J:** "Do your karigars work for other shops too?"
   *This is the case for the capacity radar.*
9. **Would he accept a weight he did not read himself?**
   **K:** "If the shop's scale says 100.000 g and you can't see the display, would you sign?" **J:** "Would
   you accept the karigar sending his own reading of the same scale?"
   *This tests Do-Kaanta's blind dual capture.*

## Hindi (for a Hindi-speaking karigar; D's draft, check with the language reviewer)

1. पिछला काम शुरू से बताइए: सोना काउंटर से कैसे निकला और गहना कैसे लौटा? किसका कांटा था, वज़न कौन और कहाँ लिखता है?
2. घटत का प्रतिशत कैसे तय होता है? 22 कैरेट के हार, कंगन, चेन, अंगूठी में आम तौर पर कितनी घटत होती है? तय से ज़्यादा घटत हो तो क्या होता है?
3. छीलन और धूल का क्या होता है? नियारिया को कौन बेचता है, कितने समय में, और क्या उसमें से निकला सोना किसी काम के हिसाब में लौटता है?
4. गहना देने के कितने दिन बाद मज़दूरी मिलती है? नकद या UPI?
5. पिछली शादी के सीज़न में काम देर से क्यों हुआ? सबसे व्यस्त समय में आपके पास कितने गहने थे? किसी ज्वेलर को मना कैसे करते हैं?
6. वज़न पर झगड़ा हो तो आज कैसे सुलझता है? किस रिकॉर्ड पर भरोसा करेंगे? क्या काम के लिए WhatsApp वॉइस नोट भेजते हैं?
7. अगर तय घटत 3% है और आपकी घटत 2.4% हुई, तो बचा 0.6% किसके पास रहता है?
8. पिछले सीज़न में कितनी दुकानों ने आपको काम दिया?
9. अगर दुकान के कांटे पर 100.000 ग्राम दिखे और आप डिस्प्ले न देख पाएँ, तो क्या आप हस्ताक्षर करेंगे?

## Ending

- Show J-1042 on a phone (`.\infra\up.ps1 -Fixtures`, or the deployed link): "What would you change? What
  is wrong for your shop?"
- Thank them. Leave nothing to sign and take no photos of their books.
- Within 24 hours: fill `notes-template.md` as `docs/field/notes/<date>-jeweller.md` (or `-karigar.md`), with
  no names, and update the calibration sheet.
