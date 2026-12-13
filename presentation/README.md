# HACKSTAGE 2026 hand-in: WBT Influence Room

Team **Formare AI** · Challenge 3: **Brand Partnerships** · [repository root](../README.md)

| File | What it is |
|---|---|
| [WBT-Influence-Room-pitch.pdf](WBT-Influence-Room-pitch.pdf) | **The presentation** (PDF, 21 slides; slide 4 is the feature map) |
| [WBT-Influence-Room-pitch.pptx](WBT-Influence-Room-pitch.pptx) | The same deck as editable PowerPoint, with speaker notes |
| [submission.md](submission.md) | Description, feature list for WBT, "built with" disclosure (Art. 5.2), how to run |
| [appendix/campaign-report-avon-colorup.pdf](appendix/campaign-report-avon-colorup.pdf) | A real report the app generated: the Avon "Color Up" campaign, from the facts ledger |
| [demo.gif](demo.gif) · [demo.md](demo.md) | The demo: live runs of brief → shortlist → plan → forecast → deck, agency benchmark, campaign results and radar, and how to repeat them |
| [screenshots/](screenshots) | The product in use, from live runs (its UI is in Romanian, like WBT's clients) |
| [pitch-script.md](pitch-script.md) | The 4-minute finalist pitch and the answers to likely questions |
| [ai-conversation-history.md](ai-conversation-history.md) | The AI conversation history of the build, with secrets and personal data redacted |
| [build/](build) | The scripts that rebuild everything above |

## The deck was made with the product's own exporter

[`pitch-deck.json`](pitch-deck.json) is a DeckSpec, the same format the agent writes when it exports a campaign report. [`build/render.ts`](build/render.ts) lays it out with the app's `layoutSlide` and writes the PowerPoint with the app's `buildPptx` (`src/web/src/deck-export/`). Chrome then prints the same layout to PDF. Every number on the slides comes from [`build/facts.json`](build/facts.json), which [`build/facts.py`](build/facts.py) counts from the repository.

```bash
.venv/bin/python presentation/build/facts.py   # figures, from data/ and the code
bash presentation/build/build.sh               # pitch + appendix: .pptx and .pdf
```

## Hand-in checklist (captain)

- [ ] The work is merged to the default branch, and CI is green.
- [ ] The repository is **public** and opens in a private window without login.
- [ ] The PDF is uploaded: `WBT-Influence-Room-pitch.pdf`.
- [ ] The description is pasted from `submission.md`, including the "Built with" section.
- [ ] The demo is attached (screenshots or GIF).
- [ ] `ai-conversation-history.md` is uploaded.
- [ ] Hand in is pressed **before 10:00**. The rules say 10:00, the e-mail says 10:05.
