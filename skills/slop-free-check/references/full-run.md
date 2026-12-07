# The full run: eight questions

Use it for a piece that carries the author's name. The eight questions are Tenex's, from their [Stay Slop-Free playbook](https://www.tenex.co/playbooks/stay-slop-free-say-yes-to-these-8-questions); the wording and the checks below are ours. Questions 1 to 4 are about the author's own thinking, and 5 to 8 about whether it reached the page. A piece is ready when all eight get an honest pass.

## Setup

1. Make sure you have the draft; ask for it if you don't.
2. Ask, in a single message, for the optional extras:
   - the model's first version, for question 4 (none exists if the author wrote the first draft, and question 4 then passes);
   - two or three texts the author wrote unaided, for question 7;
   - where the piece was made: in this conversation, or elsewhere, with its sources and notes, for question 8;
   - who will read it, and whether it goes out under the author's name.
3. Offer all eight (the default) or a subset.

Take the questions one by one. For each: name it, say when it passes, run the check, and ask the author **"Pass, or not yet?"** Record the answer and any fix they commit to. Keep your comments brief, and quote the draft for each problem you raise.

## The author's thinking

Only the author knows how the piece was made, so these four depend on candour. The author gives each verdict; you supply the evidence.

### 1. Understanding

**Asks:** can the author explain and defend the point without the text?

**Passes when:** the author can state the claim and its grounds from memory, name its weakest link, and answer the strongest pushback.

**Check:** hide the draft. Put four prompts to the author in turn: the claim, its grounds, its weakest link, the strongest pushback. After each reply, point to any gap or any mismatch with the draft, and note where the author paused.

### 2. Accuracy

**Asks:** did the author trace the facts back?

**Passes when:** each fact that carries weight goes back to a primary source or to the author's own expertise, no source is bent, and no sales copy, folk wisdom or model invention passes as fact. A citation a model produced is not a check, and neither is seeing a claim on many sites. The more a claim matters, the nearer to the raw evidence its source must be.

**Check:** list the claims of fact: figures, dates, quotations, research results, and actions attributed to people or firms (`tells.py` lists the figures and IDs). Beside each, name the kind of source that would settle it, and mark the ones that read as promotion, folk wisdom or a stretched result. Leave the truth to the author, and ask which ones they traced to a primary source.

### 3. Judgment

**Asks:** did the author choose the angle?

**Passes when:** any angle taken from a model or a source was kept deliberately, its premises were tested, and the author stands behind the point.

**Check:** name the main angles, calls and premises. For each, say whether it sounds borrowed or widely repeated, and propose at least one other angle. Don't rank them; ask whether the author's angle survives.

### 4. Improvement

**Asks:** can the author show what they did to the model's first version?

**Passes when:** the author can list the edits, the edits made the piece more accurate, precise, useful or clear, and a side-by-side comparison makes them obvious. Rewording and removing tells don't count. A first draft written by the author, with AI used only to research or edit, passes.

**Check:** with both versions open, list the additions, cuts, moves and changes of angle, and point out edits that only touch the surface. Don't rank the versions. Warn the author that your reading tends to flatter them, so they should check it. Without the first version, ask the author for their own list.

## On the page

These four are about how a reader receives the piece. Picture a reader sharper than the author.

### 5. Authenticity

**Asks:** does it avoid obvious AI patterns?

**Passes when:** sentences differ in length and build, transitions and contrasts aren't stock, claims match their evidence, and emphasis is rare and earned. Judge by frequency: a single dash or contrast proves nothing. The patterns drift over time, so no fixed list catches them all.

**Check:** run `tells.py`, then look for what the script can't see (the quick check's step 3.4). Count each pattern and quote each case. Don't rewrite; ask the author which ones to change.

### 6. Necessity

**Asks:** is every part needed?

**Passes when:** no part repeats another, nothing previews or summarises, and the length matches what the reader needs. Length doesn't prove effort, and padding is a tell of its own.

**Check:** quote each sentence that repeats, previews, summarises or adds nothing. Estimate the possible cut, counting only cuts that keep every caveat, number and open question, and every ID the reader can use. Don't rewrite.

### 7. Authorship

**Asks:** would readers recognise the author with the name removed?

**Passes when:** wherever readers expect the author's voice, the vocabulary and cadence are the author's, not the model's defaults. Some texts should have no voice, such as a policy or a runbook; mark those N/A.

**Check:** with texts the author wrote unaided, describe their usual vocabulary and cadence, then quote the places where the draft departs from it. With no samples, request a few. If there are none, quote the passages that read like a model's defaults and leave the call to the author.

### 8. Contribution

**Asks:** what is here only because of the author?

**Passes when** at least one holds:

- the author dug up material few would find;
- the author's selection, order or links make a point no single piece makes;
- the author adds an argument or first-hand experience of their own.

These are not enough: summarising sources, keeping the model's outline, conclusions anyone could reach, and generic examples where real ones existed. Unlike Judgment, choosing the usual angle on purpose earns nothing here. Unlike Improvement, this counts everything the author brought, including the research and notes that shaped the model's first version.

**Check:** if the piece was made in this conversation, reread it and make a two-column table, the author's input and the model's input, each line tied to the message it came from. Verify each line against that message, because models tend to hand the author credit for the model's own ideas. If the piece was made elsewhere, ask for its sources, notes and final text, and say the split is approximate. Then give your reading, and ask the author whether deleting their column would remove something the piece can't do without. The ratio doesn't matter.

## Scorecard

After the last question you run:

| # | Question | Verdict | Fix before it goes out |
| --- | --- | --- | --- |
| 1 | Understanding | Pass / Not yet / N/A | |
| 2 | Accuracy | | |
| 3 | Judgment | | |
| 4 | Improvement | | |
| 5 | Authenticity | | |
| 6 | Necessity | | |
| 7 | Authorship | | |
| 8 | Contribution | | |

Close with one line: **Ready to send** (eight passes, N/A only where it fits), or **Not yet**, with the one to three fixes that matter most, in order. Only then offer help with the fixes the author picks, or a second pass on chosen questions once the draft is revised.
