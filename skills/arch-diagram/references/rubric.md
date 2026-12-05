# Rubric: the bar every diagram meets

Fifteen rules from C4, the Azure and AWS diagram guides, Ilograph and the diagram-design style guide. "Checker" means `scripts/check_drawio.py` tests it (a WARN must be fixed or explained). "Look" means you check it on the PNG at 100%.

| # | Rule | How it is checked |
|---|---|---|
| R1 | Title every diagram with its type and scope: an eyebrow such as `Architecture · production`, a title that names the system, and a page name such as `Architecture: order platform`. | Checker: page name. Look: eyebrow and title. |
| R2 | Answer one reader question at one level of abstraction. No classes on a container view, no subnets on a context view. | Look |
| R3 | At most 9 nodes and 12 arrows. Over that, split into an overview and a detail. | Checker WARN |
| R4 | Give every box a specific name, its type or technology, and at most one short responsibility line. "Order API / Java, Spring Boot", never "Microservice". | Look |
| R5 | Draw every relationship as a one-way arrow, attached at both ends, labelled with a verb phrase, protocol in brackets where it crosses a process boundary. Request and response are two arrows. | Checker: one-end FAIL, no-label and two-way WARN. Look: labels are verbs. |
| R6 | Explain every colour, border, line style, badge and tag in the legend strip at the bottom, and list nothing unused. | Look |
| R7 | Spell out any acronym a customer reader might not know, in the box or the legend. Tags such as `ORIG` or `BUN` fail. | Look |
| R8 | One accent on at most two elements; never carry meaning by colour alone. | Checker WARN. Look: in greyscale every distinction still reads. |
| R9 | Orthogonal routes with explicit bends, one port per arrow, no shared strokes, no line behind a box it doesn't attach to, labels clear of the line. | Checker: orthogonal, diagonals, shared ports. Look: the rest. |
| R10 | One meaning per line style and boundary: solid for a call or flow, dashed for async, optional or return. Nest a box in a zone only where it really runs. | Look |
| R11 | Flat: no shadow, gradient, glow, 3D, rotation, sketch style or animation. | Checker FAIL |
| R12 | Geist and Geist Mono only, mono for technical strings, no rotated text, 4.5:1 contrast. | Checker: families, rotation, web-font links. Look: smallest text reads. |
| R13 | Draw the real system: every box traceable to the user's sources; nothing generic or invented. A fact the sources don't give is an assumption you list. | Look, against the sources |
| R14 | Ship an editable, dated source: an uncompressed `.drawio`, connected cells, a named page, the `UPDATED` stamp. | Checker: compressed, page, date, one-end edges |
| R15 | Pair the diagram with text: numbered steps matched by a numbered list when order matters, and one sentence of alt text about the content. | Look |

## Anti-patterns

- **Notation nobody can decode:** no legend, or colours, dashes and tags you can't name.
- **"Uses" arrows:** no label, one vague word, or arrowheads at both ends.
- **The master diagram:** over 9 nodes, or several abstraction levels on one page.
- **Tech gloss:** dark canvas with glow, shadows, gradients, large radii, mono type for names.
- **Identical boxes:** every node the same, or the accent on five things.
- **Plausible but generic:** "Service A", "Cache", "Database"; parts nobody runs.
- **Logo soup:** vendor icons standing in for names. This skill uses type tags, and icons only when asked.
- **Misleading nesting:** a box drawn inside a zone it doesn't run in.
- **Image-only output:** no `.drawio`, or arrows not attached to boxes.

## Sources (read 2026-12-02)

- C4 model: [notation](https://c4model.com/diagrams/notation), [checklist](https://c4model.com/diagrams/checklist)
- Microsoft: [Azure Well-Architected, design diagrams](https://learn.microsoft.com/en-us/azure/well-architected/architect-role/design-diagrams)
- AWS: [networking best practices, diagram conventions](https://aws.github.io/aws-networking-best-practices/community/conventions/)
- Ilograph: [diagram mistakes](https://www.ilograph.com/blog/posts/diagram-mistakes/), [more mistakes](https://www.ilograph.com/blog/posts/more-common-diagram-mistakes)
- InfoQ: [crafting architectural diagrams](https://www.infoq.com/articles/crafting-architectural-diagrams)
- Cathryn Lavery: [diagram-design](https://github.com/cathrynlavery/diagram-design), the budgets and connector rules
