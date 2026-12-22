# Swiggy WhatToEat • presentation kit

Independent hackathon proposal. No affiliation or live Swiggy integration. Use the [full PowerPoint](Swiggy_WhatToEat_Hackathon_Pitch.pptx) for a 5–7 minute talk and five backup slides. The [PDF](Swiggy_WhatToEat_Hackathon_Pitch.pdf) preserves the layout. The [three-minute PowerPoint](Swiggy_WhatToEat_3_Minute_Pitch.pptx) uses slides 1, 2, 5, 8, 10, 11, 15, 16 and 18 with its own notes. Scripts are [short](PITCH_SCRIPT_3_MIN.md) and [full](PITCH_SCRIPT_7_MIN.md). [Judge briefing](JUDGE_QA.md) contains 26 questions.

## Before presenting

- Replace the bracketed team, members, college and event fields on the cover and team name on the close in both PowerPoints or edit source/build.py and regenerate. Install Noto Sans regular and bold for consistent PowerPoint layout.
- Keep slide 4 as a proposed study until you have consented data. Record participant count, campus, recruitment method, dates, assigned tasks, failures and raw denominators with findings. Remove unfilled research fields when reporting results.
- Use the local demo. The repository remote was verified with git ls-remote. The network blocked a public Vercel check, so there is no public demo URL or QR code in the slides. Confirm guest sign-in, results and simulated receipt end to end before distributing any live link.
- Money is synthetic. Only the test counts and local outputs describe executed results. The pitch’s 500 students, sessions, conversion rates, ₹180 basket and expansion economics are assumptions from the brief. The pilot thresholds are proposals. No external market statistics or student testimonials are used.

## Local demo

Follow [the repository setup](../README.md) with Node 24, pnpm 11.25.0, uv and Python 3.12. From the repo root run the following with the default local providers and no credentials.

```sh
pnpm install --frozen-lockfile
uv sync --project apps/api --locked
pnpm dev
```

At http://localhost:3000 choose **Try a private demo**. Select Nila Institute of Technology in Bengaluru. Ask “₹100 tak spicy veg khana chahiye”. Expand **Why this match?** on Sev Puri. Add it and open Cart → Checkout → Place demo order. No payment occurs. For a group demo go to Group → Try a group of four → Find group pick. The shared-screen preset differs from the custom four-person run on slide 10. Then show Mess menu and the Synthetic demo view in Analytics.

## Regeneration

The slide source uses editable native text and geometric shapes for diagrams and charts. PNGs are genuine local application captures with native slide crops. Reuse them for stable reproduction because the date, weekly menu and synthetic analytics change. Fontconfig, Noto Sans and LibreOffice are system dependencies on Linux. Run from the repository root.

```sh
python -m venv /tmp/whattoeat-slides
/tmp/whattoeat-slides/bin/pip install python-pptx==1.0.2 Pillow==13.0.0 PyMuPDF==1.26.6
/tmp/whattoeat-slides/bin/python presentation/source/build.py
soffice --headless --convert-to pdf --outdir presentation presentation/Swiggy_WhatToEat_Hackathon_Pitch.pptx
soffice --headless --convert-to pdf --outdir /tmp presentation/Swiggy_WhatToEat_3_Minute_Pitch.pptx
/tmp/whattoeat-slides/bin/python presentation/source/check.py /tmp/Swiggy_WhatToEat_3_Minute_Pitch.pdf
```

Optional evidence refresh, after local setup, from the repository root. For screenshots use a fresh local guest and fixture data. The original capture used the documented production start commands with isolated ports 3321 and 8321 to avoid an existing service. The following works with the default development ports.

```sh
PYTHONPATH=apps/api apps/api/.venv/bin/python presentation/source/group.py > presentation/assets/charts/group.json
PYTHONPATH=apps/api apps/api/.venv/bin/python presentation/source/evidence.py > presentation/assets/charts/solo.json
CHROMIUM_PATH=/usr/bin/chromium DEMO_URL=http://localhost:3000 node presentation/source/capture.cjs
```

Review the data and replace slide copy if the fixture changes. The group calculation pins the pricing date to December 22, 2026. Solo recommendations use the current fixture validity window. The arithmetic checks guard against changes to these examples. Always review and rerender after edits.

## Evidence and attribution

- [Scoring, constraints and charge allocation](../docs/AI_ENGINE.md), [catalogue, authentication and persistence](../docs/DATABASE.md), [analytics definitions](../docs/BUSINESS_MODEL.md), [release limits](../docs/ENGINEERING_AUDIT.md).
- [Solo data](assets/charts/solo.json) and [group calculation](assets/charts/group.json) use the Python implementation from b767df4. Screenshots include the prototype’s own illustrative images from apps/web/public. All other visuals are native shapes. No third-party photography or external dataset was added.
- Sixteen [Playwright captures](assets/screenshots) include desktop and mobile home, typed request, parsed assistant, shortlist, three cards, expanded score and price, cart, checkout, confirmation, default group, mess, memory and synthetic analytics. The guest and students are fictional. Menus may show scheduled meals outside service hours.
- Release check on the source revision with pnpm test gave 156 backend passes, three PostgreSQL skips and 11 Vitest passes. pnpm lint and pnpm typecheck passed. The scripted Chromium walkthrough completed. The entire browser test matrix and live providers were not rerun for this presentation.
- Both files were opened by python-pptx and rendered with LibreOffice. All 32 slides were visually reviewed. The checker verifies slide and note counts, bounds, the PDF repository link, common secret patterns and arithmetic. Native Microsoft PowerPoint was not available.
