# Channels

What each reader needs first, what to cut, and what to watch for. Most sections end with a before and after. An "after" never adds a fact the "before" lacks: when the fix needs a fact, the check asks the author for it.

## Email

- **Subject:** the topic and the ask, with the date if there is one: "Sign the support renewal by 11 Dec".
- **First line:** the ask or the news. Context follows, only as much as the reader needs to act.
- **One ask per email.** With two, number them.
- **Match the thread.** A two-line question gets a short answer, without the thread restated.
- **Cut:** warm-up openers ("I hope this finds you well", "I'm reaching out to"), closing offers ("Let me know if you have any questions", "Don't hesitate to"), and a summary of what the email just said.
- **Watch for:** politeness that buries the ask, bold on every other phrase, and bullets for what is one sentence.

Before:

> Subject: Quick update
>
> I hope this email finds you well! I wanted to reach out regarding our support renewal. Our partnership has been incredibly valuable, and we're excited to continue this journey together. Legal has reviewed the agreement and everything looks good. Would you be able to sign it by Friday? Let me know if you have any questions!

After:

> Subject: Sign the support renewal by Friday
>
> Can you sign the support renewal by Friday? Legal reviewed it and raised no issues.

## Slack, Teams and other chat

- **First line:** the point. Many readers only see the notification preview.
- **Write it as you'd say it,** in plain sentences. Use a list only for three or more parallel items the reader acts on.
- **No headings, bold labels or TL;DR** on a message of a few lines.
- **In a thread, answer the question asked,** first. Long detail goes in a reply or a linked doc.
- **Cut:** "Great question!", "Happy to help!", "Hope this helps!", "Quick update:", and the question restated.
- **Watch for:** emoji as bullets, a reply longer than the message it answers, and internal IDs the channel doesn't use.

Before:

> **Quick update on the release** 🚀
>
> Great question! Here's a quick overview:
> - ✅ **Status:** the release is blocked
> - 🔒 **Reason:** the TLS certificate expired, so the renewal needs a change request
> - ⏰ **Next steps:** approval needed
>
> Can you approve CHG-4410 by 15:00? Hope this helps!

After:

> Can you approve CHG-4410 by 15:00? The release is blocked: the TLS certificate expired, and the renewal needs that change request.

## Docs and reports

- **Open with the result,** or the decision the reader must make, then what it rests on.
- **Each section adds what no other section has.** Link to detail instead of repeating it.
- **Headings name their content** ("Rollout dates", "What failed"), not "Overview", "Key takeaways" or "Conclusion".
- **Cut:** "In this document we will", a closing summary that repeats the body, and background the reader already has.
- **Keep:** every caveat, assumption and number, every ID the reader can use, and the evidence for what was checked.
- **Watch for:** every section the same length and shape, bullets where the logic needs sentences ("because", "so", "unless"), and confident claims with no source.

Before:

> ## Overview
> In this document, we will explore the results of the Q3 migration. Overall, the migration was a success. It's worth noting that 3 of 41 services needed a rollback.
> ## Key takeaways
> The migration was successful, with only 3 rollbacks out of 41 services.

After:

> ## Q3 migration: 38 of 41 services moved
> Three needed a rollback.

## Posts and articles

Offer the full run for anything with the author's name on it. The quick check also looks for:

- an opener built to hook ("Here's the thing:", "Let that sink in.", a one-line question);
- one-sentence paragraphs stacked down the page;
- "X isn't Y. It's Z." and lists of three used for rhythm;
- a closing question asked only to draw replies ("What do you think?"), and strings of hashtags;
- stock examples where the author has real ones.

The first line states the point, with the number or the case behind it.

Before:

> Here's the thing about code review.
>
> It's not about finding bugs.
>
> It's about building trust.
>
> What do you think? 👇

After: there is nothing to keep, because the post makes no claim a reader could check. Ask the author what they saw in their own reviews, and build the post on that.

## PR descriptions

- **Open with the result,** or the decision the PR waits on.
- **Use the code's own names.** List the checks that ran, with their results, and what wasn't tested.
- **Cut:** "This PR introduces a comprehensive", a file-by-file list the diff already shows, and a closing summary.
- The repo's own template and conventions win.

## Decks

- **One claim per slide.** The headline states it as a fact, with its number when there is one, in about ten words.
- **A subtitle adds one fact:** the scope, the period, the source, or what changed.
- **Every number on a slide has a source** the speaker could name.
- **The accent colour marks the one phrase that matters,** on about a third of the slides at most.
- **Cut:** slogans; rhetorical triplets ("how it works, how it fails, and how we fixed it"); verb lists as copy ("Plan, build, test, ship"); "X, not Y" taglines; a punchy pair of fragments on every slide; metaphors and personification ("keeps the lights on"); hype words; em dashes on slides.
- **Speaker notes** can be conversational. The slides stay plain.
- Decks built with the motion-deck skill follow its `references/story.md`, which has the full rules.

| Before | After (with the author's facts) |
| --- | --- |
| Unlock the future of logistics | Route planning now takes 4 minutes instead of 40 |
| Speed, not complexity | One form replaces the three we had |
| Plan. Build. Ship. | Four stages run every night with no one watching |

## Designs: pages, UI mockups and slide visuals

Check a screenshot, or run `tells.py` on the HTML for its copy and CSS. The generic AI look:

- a purple-to-blue gradient, or a gradient wash behind everything;
- the tool's default typeface and palette, with nothing chosen for this content or brand;
- emoji as icons or bullets;
- a grid of identical cards (icon, title, two lines) for every section;
- a centred hero with a gradient headline and two buttons, "Get started" and "Learn more";
- stat tiles with numbers nobody sourced ("10x faster", "99.9% uptime");
- glow, glass blur and floating blobs as decoration;
- the same fade-up animation on every element;
- grey text on grey, under 4.5:1 contrast;
- three label styles on one screen, giant outlined numbers, tilted stickers everywhere, or an italic serif for "voice".

A design that isn't slop shows real content and real data, one type system, an accent used on purpose, and a layout that follows the content. Copy on a page follows the doc and deck rules: plain statements a visitor could check.
