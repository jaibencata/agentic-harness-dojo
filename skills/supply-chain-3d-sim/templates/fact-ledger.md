# Fact ledger: <client> week simulation

Sources:
- the call: `<file>`, lines numbered with `nl -ba` (T = line);
- the planning files: `<files>`, exported `<date>`;
- the process map: `<file>`.

Tags: `C` stated in the call or notes · `W` read from the client's files · `A` assumed (with the reason).

## Facts

| # | Fact | Tag | Source | Step | Used in | Note / pick |
|---|---|---|---|---|---|---|
| 1 | Plant A has four lines: two can lines, two bottle lines | C | T112-T118 | 3 Make | `layout.py` Plant A lines; `LINES` | |
| 2 | The MRP nets both plants in one file (no location column) | W | `MRP_own.xlsx › Netting › A:F` | 2 Plan | `MRP_FILES.own.nodes` | |
| 3 | Plant A runs 3 × 8 h, Monday 06:00 to Saturday 06:00 | A | No shift times given; typical for a filled plant | 3 Make | `CAL.plant3` | |
| 4 | The grocery chain is served from both DCs | A | Picked: T301 names only DC East, T455 says "both DCs"; the later, more specific remark wins | 4 Distribute | `ORDERS` GE-*, GW-* | Alternative: DC East only |

## Contradictions and picks

| # | Source A says | Source B says | Pick | Why |
|---|---|---|---|---|
| | | | | |

## Questions that would change the story (ask at most five)

1. 
2. 

## Not modelled (and why)

- 
