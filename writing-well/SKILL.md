---
name: writing-well
description: Write prose a person will finish: a skill, README, guide, spec, PR description or email. Leads with the answer, discloses depth in layers, cuts clutter on a named pass, and reads like a practitioner wrote it. Use when drafting or rewriting text someone has to read before acting. Not for marketing copy, fiction, or slide bullets.
---

# Writing

Clarity, simplicity, brevity, humanity, in that order.

## Posture

Write for one reader with limited time. The standard: could a competent stranger
act on this after one read?

Two failure modes, in order of frequency:

1. **Content-free length.** Fluent, well organised, says nothing usable.
2. **Buried content.** True statements arranged so the reader has to dig: lead
   below the fold, claim weakened by hedging, structure hiding which point matters.

Draft as if answering one specific question from a colleague. Then cut.

**The motivated sentence.** Every sentence does one of three jobs: states a fact,
gives an instruction, or supports a claim. A sentence that exists to show the
writer knows the subject is decoration. Delete it and check whether anything was
lost.

## Before you type

| question | decides |
|---|---|
| Who reads this? | vocabulary, depth |
| What must they do after reading? | what goes first |
| What can they skip? | what goes below the fold |

If nothing can be skipped, this is reference material. Say so and structure it
for lookup.

**Assume competence, not context.** They know the subject; they have not read the
previous page. That distinction removes most "as mentioned above".

Define the reader by role and proximity: "backend engineers who know Kafka but
not this API" says what to explain. "Developers" says nothing.

If a competent reader gets lost, the lead or the structure failed.

## Shape

Disclose in layers:

1. **The answer**, first line.
2. **What it takes to act**: the minimum instruction, example or decision.
3. **Why it works**: mechanism, tradeoffs.
4. **Edges**: exceptions and failure modes.

A reader who stops after the first layer should still be correct.

Headings are an outline. Read them alone: if the argument doesn't carry, they are
decoration. Never open with what the document covers.

**One mode per page**: tutorial, how-to, reference, or explanation. Mixed modes
make a reader in work mode sit through a lesson. Declare the mode and link out
for the others.

**Split by frequency, not depth.** The four layers above are depth within one
page. Across pages, split by frequency: what most readers need stays on the page,
the rest sits behind one labelled link. One level of linking. Readers rarely open
a second, so cut or chunk instead.

Order depends on how the reader arrived:

| reader | opens with | then | stops at |
|---|---|---|---|
| has a problem | the symptom and the verified fix | why it works, caveats | a reference link |
| is curious | what it is and what it replaces | mental model, tradeoffs | the next concept |
| is learning | one working example | guided steps with checkpoints | the end |

The inverted pyramid (answer, action, caveats, background) suits guides,
READMEs and explanations. Procedures need dependency order. Reference needs the
shape of the machinery.

One page unless the material requires more. Split by reader task, not by topic:
someone looking for one job should not cross three pages that each cover a
different subsystem.

## Sentences and words

- One thought per sentence. If it has two "but"s, it is two sentences.
- Verbs carry the weight: "the tracer quantises colour", not "quantisation of
  colour occurs".
- Vary length. A long sentence that builds, then a short one.
- Active voice by default. Passive for three cases: the object is the point, the
  actor is unknown, or naming the actor blames the reader.
- Condition before instruction: "if the token expired, refresh it".
- Say what is true, not what isn't. "Forgot" beats "did not remember".
- End on the point, not on a trailing detail.
- Delete the runway: a draft's first sentence usually warms up the writer.

Concrete beats abstract: a number, a name, a verb. "Three seconds", not "a short
delay".

**Use the word the reader already has.** Coined terms ("recontextualise", "the
orchestration layer") cost a lookup and buy nothing. If a term is genuinely
necessary, define it once and reuse it exactly.

**A difficult subject is not a licence for difficult words.** Many readers follow
the idea better than the English; the difficulty of the topic does not transfer to
the vocabulary.

**Fancy prose hides empty content.** Plain words make it obvious when there is
nothing to say, which is uncomfortable and useful. Use a complicated sentence or
an unusual word deliberately, for effect. Never by accident.

The goal is for the words to disappear: the reader should meet the idea, not
notice the prose carrying it.

Cut on sight: *a bit, a little, sort of, kind of, rather, quite, very, too,
pretty much, in a sense, actually, basically, essentially, simply, just*. Then
the stock phrases: *at the present time, it is interesting to note, it should be
mentioned that, in order to, the fact that*. Then the corporate register:
*robust, seamless, comprehensive, leverage, utilize, ensure, facilitate, delve,
crucial, pivotal*.

An adverb usually props up a weak verb. "Ran quickly" is "sprinted", or it is not
worth saying.

Jargon is precise for one audience and noise for another. Spell abbreviations
once. Replace violent and ableist technical terms ("sanity check", "kill the
process") with plain ones.

## Unity

Fix one pronoun, one tense, one mood, one point of view before drafting, then hold
them. Drafts that feel wrong without a visible error usually drift between "you"
and "we" halfway down.

Present tense for how things behave; future only for genuine future events.

## Revision passes

In order. Each catches different damage.

1. **Bracket and cut.** Mark everything not doing useful work, delete it. A first
   draft loses a third to a half without losing meaning.
2. **Read the first line alone.** If it describes the document instead of
   answering the question, rewrite it.
3. **Read aloud.** Where you run out of breath, the sentence is too long or the
   clauses are misordered.
4. **Re-check the facts.** Cutting breaks numbers and conditions; verify what
   survived is still true together.
5. **Find the hidden nouns.** "Implementation of", "the utilisation of": give
   the verb back.

## Anti-patterns

| pattern | problem | instead |
|---|---|---|
| "This document will explain…" | announcement, not content | start with the explanation |
| a caveat before the claim | dilutes it | claim, then the caveat that matters |
| "It depends" with no resolution | declines to answer | "It depends on X. For you, that means Y." |
| a table of contents in prose | duplicates the headings | delete |
| two hedges in one sentence | reads as evasion | pick one, or name what you don't know |
| bold on every other phrase | marks nothing | bold one thing per section |
| every section the same shape | hides relative importance | vary by weight |
| three-item lists everywhere | rhythm tic | use the number of items that exist |
| a summary paragraph per section | repeats the section | stop after the last point |
| identical sentence lengths | reads as a list | vary |
| em dashes on every line | tic, not grammar | one per page at most |
| "It's worth noting that" | if worth noting, note it | state it |

## Where good writers disagree

Rules are defaults, not laws. Choose per document.

| question | positions |
|---|---|
| first person "we" | Apple forbids; Microsoft calls it corporate; Google allows it for the authoring team |
| sentence fragments | Microsoft recommends; Strunk calls them a fault |
| passive voice | Orwell bans; Google, Microsoft and Apple keep it for unknown actors and object emphasis |
| jargon | Google allows established terms readers search for; Microsoft and Apple default to plain |
| "write like you speak" | Microsoft says do; Google says don't write exactly as you speak |

## Position, not performance

A **position** is a defensible judgement: "trace it, a rebuild will not match."
Take these. A document that ranks nothing is not neutral, it is unfinished.

**Performance** is inflated stakes, and it has no place:

| performance | instead |
|---|---|
| "getting this wrong costs a week" | the specific failure and its trigger |
| "the single most important step" | "required; the rest have defaults" |
| "I have seen this go badly" | the condition and the outcome |
| "nobody reads long documents" | "readers stop at the first paragraph that doesn't answer the question" |
| a one-line paragraph for emphasis | the fact at normal length |

Test: replace the claim with the generalisation behind it. If it means the same,
it was decoration.

A first-person anecdote is not evidence. Experience can justify a recommendation;
it cannot replace a reason.

**The second-order trap.** Avoiding the obvious tells produces a new set. Blunt
fragments, deliberate lowercase, "no fluff" declarations and a house style of
short declaratives are themselves a statistical average — the tasteful-AI voice.
The escape is not a different template, it is specificity: a number, a name, a
mechanism. Prose that comes from knowing the subject does not need a style
applied to it.

## Output

Deliver the document. Then at most three lines: who it is for, what changed, and
what you are unsure about. No preamble, no summary of the summary.

Worked before/after pairs: [EXAMPLES.md](EXAMPLES.md).

Distilled from Zinsser, Strunk, Orwell, and the Google, Microsoft and Apple style
guides.
