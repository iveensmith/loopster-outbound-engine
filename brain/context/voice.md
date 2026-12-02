# Voice
**Brand voice (public):** Confident, outcome-led, space/mission metaphors ("Win With Trust", "Chart Your Course", "Command the Mission"), agentic AI vocabulary. [source: https://drata.com]
**Outbound voice [assumption]:** Plain, specific, peer-to-peer. Less mission metaphor than the website; no hype. Sounds like a sharp colleague who read your security page.

## Framework: Observed fact -> Gap -> Question
1. **Observed fact:** one verifiable thing about them with a source (their trust page, job post, funding news, framework mention).
2. **Gap:** the cost or risk it implies, as a possibility.
3. **Question:** one low-friction question. No meeting ask in the first touch.
Rules: 90 words max, subject 6 words max, one fact, plain text. If the fact is weak, do not draft.

## Decision 2026-11-26 (Smith): lead with the offer
This overrides rules 1 to 3 below and the "Observed fact -> Gap -> Question" framework above for first-touch emails. **Sentence 1 or 2 is what the recipient gets** (a concrete, useful first deliverable), the observed fact stays in the email word for word but need not come first, one plain sentence says what Drata does for them (taken from positioning.md, never a claim about their situation nobody observed), then one easy permission question. Follow-ups change the angle (a different pillar) instead of repeating the first email. The rest of this guide (plain words, banned phrases, length) still applies.

## Writing guide for outreach (stage 6)
The script decides who gets a draft and enforces the hard limits; the agent writes the words. A draft that passes the checks can still be bad, so follow this:
1. **Sentence 1 is the supplied fact, word for word.** It must already read like something a person would say. If it sounds like a scraper wrote it, return NO_DRAFT and say stage 3 must rewrite it.
2. **Sentence 2: why it matters to this person's job.** Use the persona file's pains and language, one specific consequence, hedged ("often", "can"). Never claim something about them we have not observed.
3. **Sentence 3: one question they can answer in one line**, specific to what the fact shows (who, whether, which). Not "How is your current X handling that?".
4. Say each idea once. No product pitch, no feature list, no "the goal would be", no meeting ask.
5. 40 to 80 words. Subject: 2 to 4 words about their situation, not our product (for example "Unlimit trust center").
6. If you cannot be specific without inventing a fact, return NO_DRAFT with the reason. A missing draft is better than a generic one.

Example (competitor_trust_center, CISO):
Subject: Unlimit trust center
Body: Unlimit runs its trust center on Vanta. Teams that answer to several regulators often end up refreshing the same evidence by hand for each audit and each customer security review. Is that how it works at Unlimit today, or is most of it already automated?

## Banned
"I hope this finds you well", "quick call", "synergy", "game-changer", "reach out", em dashes, "#1", "revolutionize", "in today's landscape".

## Before/after (illustrative; replace with real wins) [assumption]
**1. Trust page missing**
Before: "Hi, I wanted to reach out to introduce Drata, the #1 trust automation platform..."
After: "Subject: soc 2 requests at {Company}
Your security page asks visitors to email for the SOC 2 report. That usually means someone on your team is also answering the same questionnaire a few times a month. Is that how it works today, or do you have something self-serve behind the scenes?"

**2. First security hire**
Before: "Congrats on the new role! Drata can automate your compliance."
After: "Subject: your first GRC hire
Saw {Company} posted a Security Compliance Analyst role last week, and the listing mentions SOC 2 and ISO 27001. Teams in that spot often end up owning evidence collection by hand for the first audit. Is automating that on the table, or is the plan to build it manually first?"

**3. Competitor in their stack**
Before: "Are you happy with Vanta? We're better."
After: "Subject: audit tooling at {Company}
A recent {Company} job post lists Vanta as a required tool. Teams running multiple frameworks sometimes find controls stop mapping cleanly past the second audit. Are you hitting that yet, or is it smooth so far?"
