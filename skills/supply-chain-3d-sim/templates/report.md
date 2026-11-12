# Report template (the message to the user after the build)

Keep it short. The page is the deliverable; the message says what the week shows, what is assumed, and what was checked. Use the audit's numbers exactly.

---

**<Client> week replay** is published at <link> (private until you share it). If it isn't published: `dist/week_replay.html`, built locally.

**What the week shows**
- Baseline: <the main bottleneck in one sentence: where, when, why, and the file-vs-floor gap behind it>. <The event> then <its consequence>. **<N> of <M> orders late, <H> line hours lost.**
- What-if, <the Monday move in one sentence>: **<N'> late, <H'> line hours lost**, <the event outcome>.
- What's still late: <the next constraint in one sentence>, which would be the next Monday move.

**Assumptions by process step** (C = from the call, W = from the files, A = assumed)
- **1 Procure:** <C …> · <W …> · <A …>
- **2 Plan:** …
- **3 Make:** …
- **4 Distribute:** …
- **5 Sell:** …
- Picked contradictions: <pick> (alternative: <other>).

**Checked:** <the audit passed (determinism, EXPECT), the previews, 1440×900, 1024×768 and phone, night, the what-if toggle, the CSP copy, no console errors>.
**Not checked:** <for example: the published page in the viewer itself; performance on low-end phones>.
