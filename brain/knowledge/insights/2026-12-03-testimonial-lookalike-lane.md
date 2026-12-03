# Insight: lookalike lane seeded from the homepage testimonials
**Date:** 2026-12-03 **Status:** emerging

**What we learned:** loopster.ai shows testimonials from five agencies (Prospeqt, Workflows, Understory, Scalantec, SalesCaptain; see `context/case-studies.md`). They are the nearest thing to a closed-won list that is public, so they can seed the `lookalike` discovery lane when no CRM export exists. [source: https://loopster.ai testimonials, read 2026-12-03]

**What was done:** `seeds/testimonial-customers.csv` holds the four agencies whose website could be confirmed, each with a cited source in `notes`. Prospeqt is left out: prospeqt.com is a parked domain for sale (GoDaddy, read 2026-12-03) and no other domain was found. Industry, size and tech are blank where no source was found, so the win profile is thin (4 rows, 1 with an industry). `gtm-lookalike` uses `private/closed-won.csv` first and this seed second; the lookalike script drops the five public logos from its results.

**Proposed change for the user to promote:** add a `lookalike` lane to the "Discovery lanes" in `context/icp.md` (the ranker already gives it weight 4 as a default), and say there that the testimonial seed is the fallback. Confirm whether the testimonial agencies are paying customers or only reviewers before calling them "won".

**Open:** fill industry, size and HQ for Understory, Workflows and SalesCaptain from a cited source; find Prospeqt's real domain; test the lane on a first 20-account run and keep it only if it adds on-ICP agencies the other lanes miss.
