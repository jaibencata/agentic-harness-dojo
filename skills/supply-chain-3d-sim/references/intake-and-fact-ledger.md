# Intake and the fact ledger

Everything the page shows must trace to a fact or to a marked assumption. Clients and reviewers check for exactly that difference, so the ledger comes before any code.

## Read in this order

1. **The conversation** (transcript or notes). Number the lines first (`nl -ba call.txt > call.numbered.txt`) so every fact gets a `T123` reference. Note who said what: an operations lead and a salesperson describe the same plant differently.
2. **The planning files** (MRP or ERP exports, production plan, demand plan, PO lists). For each, record:
   - its name, owner and run time;
   - what one row means, what each column computes, and its colour rules;
   - what it pools, and what it leaves out.
   The way it computes weeks of supply is the raw material for `references/plan-vs-floor.md`.
3. **Process maps and site lists.** The step names become the board's column titles and the badge numbers.

Then read the conversation again with the files in mind. Many "the system says X but we actually do Y" remarks only make sense the second time.

## What to extract (checklist)

| Area | Questions the ledger answers |
|---|---|
| Sites | Which sites exist, who owns each (own, co-manufacturer, 3PL, repacker), what each one does, its shifts, its rough size |
| Products | SKU families, the pack hierarchy (unit → inner → case → pallet), which lines can run which SKUs, changeover rules |
| Materials | The BOM per family, who supplies each material, delivery cadence, lead time, storage needs (cold, frozen, hazmat) |
| Lanes | Who ships what to whom; customer pickup or delivered; which lanes are stated and which are implied |
| Customers | Channels, which warehouse serves which channel, order cadence, appointment practice |
| Planning chain | Every file or system, its owner (a role), when it runs, what it hands to whom, what happens off-file (for example "buyers decide quantities by hand") |
| Pains | Where they said it hurts: these are the candidate stories |
| Numbers | Rates, volumes, lead times, colour thresholds, minimums: anything quantitative, with its source |

## Tags

| Tag | Means | Source reference |
|---|---|---|
| `C` | Stated in the call or meeting notes | `T123` (transcript line) or `notes p2` |
| `W` | Read from the client's files | `file › sheet › column`, plus the export date |
| `A` | Assumed for this simulation | A short reason ("typical 3-shift plant", "no time given") |

Rules:
- **A number inferred from a stated fact is still `A`.** "Two shifts" stated plus "16 hours a day" computed is `C` for the shifts and `A` for the hours, unless they said the hours.
- **A pattern can be `W` while its number is `A`.** For example: "the file pools all locations" (`W`), "3PL overflow 1,560,000 can lids" (`A`). Write both tags when it matters: `[W pattern, A numbers]`.
- **When sources contradict each other, keep both in the ledger, pick one, and tag the pick `A`** with the reason and the alternative ("Picked: grocery is served from both DCs, because T455 says \"both DCs\" after T301 named only DC East; the alternative is DC East only"). The pick then shows in the assumptions panel.
- **Use roles rather than personal names**, unless the client's people are the audience and want their names. Even then, never put names in anything that leaves the client's folder.

## The ledger file

Keep it as `ledger.md` in the client's project folder, using `templates/fact-ledger.md`. One row per fact:

`# | fact | tag | source | process step | used in (scenario field) | note / pick`

The "used in" column closes the loop. When the build is done, every scenario number either has a ledger row or carries an `A` tag in `scenario.js`. Grep for both.

## Map the process steps

Use the client's own process map when one exists; its numbers become the badge numbers (step.substep, for example `3.2` for the second plant's lines). Without a map, use a default such as `1 Procure · 2 Plan · 3 Make · 4 Pack · 5 Distribute · 6 Sell`, and say in the assumptions that it is a default.

The planning step is information. It becomes the 2D files panel, not a column on the board.

## Ask, or assume?

If the user said "don't ask, build", assume everything and list the assumptions at the end. Otherwise, ask at most five questions, and only ones whose answers change the story, not the decoration:
- the real bottleneck, if the materials point at two;
- how the planning file treats held, 3PL or supplier-held stock;
- which warehouse serves which channel, if it's unclear;
- what a planner is allowed to change on Monday (locked POs, frozen windows).

Shift times, truck sizes and transit times are fine to assume. Tag them `A`.

## Confidentiality (read before saving anything)

- The client's materials, ledger and build live in that client's project folder. They never go into this skill folder, the shared scaffold or a different client's project.
- To start client B, begin from a fresh copy of this skill's `scaffold/`, never from client A's folder. If A's build improved the generic code (`model.js`, `app.js`, `ui.js`, `people.js`, `core.js`, `layout_lib.py`, `build_world.py`, `index.html`, the audit and build tools), port those changes into the skill first, with no client content. Never copy A's `scenario.js`, `layout.py`, `client.json`, ledger, `build/`, `dist/` or `preview/`. Then grep B's folder for A's names.
- For a demo outside the client relationship, show the scaffold's fictional example, not a client build.
- Published pages start private. Don't share or publish anything containing client facts unless the user asks.
