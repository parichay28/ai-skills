# Examples

---

## 1. The answer goes first

**Principle:** a reader who stops after one sentence should still be correct.

**Before**
> This document covers the deployment process. It has been updated to reflect the
> new pipeline. There are several prerequisites that must be met before you begin,
> and these are listed below alongside the steps required.

**After**
> Deploy with `make ship`. It needs a green build and a version bump; the rest of
> this page is the fallback for when that fails.

**What changed:** the instruction replaced the announcement. Everything the first
draft promised is now below the fold where it belongs.

---

## 2. Put the action in a verb

**Principle:** nominalisations hide who does what. "Implementation of X" is a
sentence avoiding its own verb.

**Before**
> The utilisation of the cache results in a reduction of response times, and the
> implementation of retries provides an improvement in reliability.

**After**
> The cache cuts response times. Retries make flaky calls survive.

**What changed:** four nouns doing a verb's job became two verbs. The sentence got
shorter and more specific at the same time.

---

## 3. Cut the adverb, fix the verb

**Principle:** an adverb propping up a weak verb is a signal, not a decoration.

**Before**
> The process handles failures relatively gracefully and runs quite quickly on
> most inputs.

**After**
> A failed call retries twice, then gives up. Sorting 10,000 rows takes about
> 40 ms.

**What changed:** "relatively gracefully" and "quite quickly" were unmeasurable.
The replacement says what happens and how fast.

---

## 4. Say what is true, not what isn't

**Principle:** negative constructions make the reader do the inversion.

**Before**
> If the token has not been refreshed, the request will not be accepted and the
> user will not be able to continue.

**After**
> An expired token is rejected. Refresh it before retrying.

**What changed:** three "not"s became one affirmative fact plus an instruction.

---

## 5. Condition before instruction

**Principle:** the reader should know whether the step applies before reading it.

**Before**
> Click **Publish** to make the change live, but only if you have the editor role
> and the draft has been reviewed.

**After**
> If you have the editor role and the draft is reviewed, click **Publish**. Anyone
> else will see the button disabled.

**What changed:** the qualification moved in front, so the wrong reader stops at
the first clause instead of after the click.

---

## 6. One hedge, and know which one

**Principle:** stacking qualifiers reads as evasion. Either you know, or you name
the unknown.

**Before**
> This may potentially cause issues in some cases, and it could perhaps be worth
> considering whether to avoid it in certain scenarios.

**After**
> This drops the last page when the file is over 2 GB. I have not tested it on
> Windows.

**What changed:** the vague warning became a specific condition plus an honest
gap. The reader now knows exactly what to watch for.

---

## 7. Never write about the document

**Principle:** describing what you are about to do is not doing it.

**Before**
> In the following section, we will take a look at how configuration works and
> explain the various options that are available to you.

**After**
> Config lives in `app.toml`. Three keys matter; the rest have sane defaults.

**What changed:** the announcement became the content. "Take a look at" and "the
various options that are available" are phrases that exist to fill space.

---

## 8. Weight your points, don't balance them

**Principle:** symmetrical structure hides which item matters. Humans make one
point bigger than the others.

**Before**
> There are three considerations: performance, maintainability, and cost.
> Performance is important. Maintainability is also important. Cost should be
> considered as well.

**After**
> Cost is the real constraint here — the other two are fine at any sane setting.
> If you have budget, spend it on maintainability, not raw speed: you will touch
> this code far more often than you will benchmark it.

**What changed:** the list became an opinion. A practitioner who has done the work
ranks things; a generator lists them.

---

## 9. Numbers instead of adjectives

**Principle:** an adjective is a claim; a number is evidence.

**Before**
> The conversion is significantly faster and produces a considerably smaller
> file, with only minor quality loss.

**After**
> 96 seconds down to 31. The file is 11.8 MB instead of 24. SSIM drops from 0.97
> to 0.96 — not visible at print size.

**What changed:** every vague word replaced with a measurement, including the one
that was flattering to hide ("minor quality loss" → an actual number).

---

## 10. Passive when the object is the point or the actor is unknown

**Principle:** name the actor unless naming them adds nothing.

**Before**
> The records are deleted after 30 days, and the backups are then rotated.

**After**
> The cleanup job deletes records after 30 days, then rotates the backups.

**What changed:** same facts, one actor, active verbs. Passive is correct when the
object is the point ("the token was rejected"), not when it hides a subject
you know.

---

## 11. Jargon is a function of the reader

**Principle:** the same word is precise for one audience and noise for another.

**Before (guide for non-engineers)**
> Idempotency guarantees that retried requests converge on the same resource
> state, which obviates the need for client-side deduplication.

**After (same guide)**
> Sending the same request twice has the same effect as sending it once, so you do
> not need to track what you have already sent.

**What changed:** the concept survived, the vocabulary did not. In a document for
engineers the first version would be the better one.

---

## 12. Cut the runway

**Principle:** the first sentence of a draft usually warms up the writer. Delete
it and see if the paragraph still opens.

**Before**
> When it comes to the question of how teams should approach code review, there
> are a number of factors that need to be taken into consideration. Keep review
> requests under 400 lines, because above that reviewers stop reading and start
> approving.

**After**
> Keep review requests under 400 lines. Above that, reviewers stop reading and
> start approving.

**What changed:** the first sentence carried no information. Deleting it leaves the
instruction, which is the article.

---

## 13. Assume competence, not context

**Principle:** a reader arriving from a search result has not read the previous
page. Assume they know the subject; never assume they followed the thread.

**Before**
> As explained in the configuration section above, and using the token you
> obtained earlier, call the endpoint.

**After**
> Call the endpoint with a bearer token:
>
> ```bash
> curl -H "Authorization: Bearer $TOKEN" https://api.example.com/v1/items
> ```
>
> Tokens come from `/auth/token`; the setup page covers how to get one.

**What changed:** the procedure stands alone, and the prior knowledge is a link
instead of a presupposition. A reader landing cold can act; a reader who was
following along loses nothing.

---

## 14. One mode per page

**Principle:** a page is a tutorial, a how-to, reference, or explanation. Mixing
them makes the reader in work mode sit through a lesson.

**Before**
> To rotate a key, open **Settings → Keys**. Before we do that, it is worth
> understanding why rotation matters: keys age, and an old key widens the blast
> radius if it leaks. Historically, most incidents trace back to a key that was
> never rotated. With that in mind, click **Rotate**, then confirm.

**After**
> Open **Settings → Keys**, click **Rotate**, then confirm. The new key is active
> immediately; the old one keeps working for 24 hours so deployed services can
> pick it up.
>
> *Why rotation matters: see [Key lifetimes](key-lifetimes.md).*

**What changed:** the explanation moved out and the procedure stayed in dependency
order. Nothing was lost: it moved to the page a curious reader would open
anyway.

---

## 15. Stakes are not information

**Principle:** urgency does not make a claim truer. State the consequence and let
the reader size it.

**Before**
> Getting the retry policy wrong costs a week of debugging. This is the single
> most important setting in the client, and I have seen teams take down
> production by ignoring it.

**After**
> The retry policy defaults to five attempts with no backoff. Behind a slow
> dependency, one failure becomes six requests. Set `max_attempts` to 2 and turn
> on exponential backoff.

**What changed:** the warning became the mechanism. A reader now knows the failure
mode, the trigger and the fix, and can judge the risk themselves. That is more
persuasive than being told it is important.

---

## 16. Experience supports a reason, it does not replace one

**Principle:** "I have seen this" is a credential, not evidence. Give the causal
chain.

**Before**
> In my experience, teams that skip the migration step always end up rewriting it
> later. Trust me on this one.

**After**
> Skipping the migration leaves rows without a `tenant_id`, and every read path
> filters on it. Backfilling later means a second pass over the table with the
> application running.

**What changed:** the appeal to authority became the cost model. Same
recommendation, now checkable by someone who has never met the author.

---

## 17. Do not leak the brief

**Principle:** the reader wants their task done, not your stack, your process, or
the instructions you were given.

**Before**
> Built with Rust and WebAssembly. All processing happens locally in your browser
> for privacy. Your upload enters the queue and is not processed yet.

**After**
> Files never leave your computer. Large batches take a few seconds each.

**What changed:** three sentences about the implementation became two about the
reader's experience. The privacy claim survives because it changes what the
reader does; the build tool does not.

---

## 18. "Not just X, it's Y" is a formula, not a claim

**Principle:** a sentence built from a template carries no information the template
did not already contain.

**Before**
> It's not just a dashboard — it's your command center for team velocity. Unlock
> insights, streamline workflows, and elevate collaboration.

**After**
> Shows open issues by owner, cycle time, and what shipped this week.

**What changed:** the formula and three hype verbs became a list of what the thing
displays. One is checkable; the other could describe anything.

---

## 19. The anti-slop voice is also a voice

**Principle:** avoiding one statistical average produces another. Specificity is
the only exit.

**Before**
> Look. Docs are broken. Nobody reads them. Here's the fix: write less. Cut the
> fluff. Ship. That's it.

**After**
> Runbooks fail for a boring reason: the person on call at 3am cannot tell which
> step is current. Two fixes work — date every step, and delete the ones nobody
> has run in a year.

**What changed:** the second version has a mechanism, a constraint and a
recommendation a reader can act on. The first has a stance and no content. Blunt
declaratives are as much a template as corporate polish.

---

## 20. Do not invent vocabulary

**Principle:** a coined term costs the reader a lookup and usually replaces a verb
you were avoiding.

**Before**
> We recontextualise the ingest pipeline into a composable orchestration layer that
> harmonises downstream telemetry.

**After**
> The loader reads logs from three sources and writes them to one table.

**What changed:** four invented nouns became two verbs and a fact. The second
version is shorter, checkable, and does not require agreeing on what
"harmonises" means.

---

## Diagnostics

Run these over a finished draft. Each one points at a specific problem rather
than "make it better".

| check | what it finds |
|---|---|
| read only the first sentence of each section | buried leads |
| count "-tion" and "-ment" endings | hidden verbs |
| search for *very, really, quite, simply* | adverbs propping up weak verbs |
| look for two hedges in one sentence | evasion |
| read the headings alone | structure that doesn't hold |
| read aloud in one breath | sentences that are two sentences |
| count list items per list | the tricolon tic |
| count em dashes | rhythm tic, not grammar |
