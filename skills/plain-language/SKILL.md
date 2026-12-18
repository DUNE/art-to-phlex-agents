---
name: plain-language
description: Default writing style for prose meant for people (emails, docs, notes, reports, READMEs, announcements, policy text, talk notes), based on ISO 24495-1:2023 plain language principles. Use it as a style guide while drafting, not as a compliance check. Use also when the user asks for plain language, "ISO 24495", clearer or more readable writing, or a plain-language review of a document. Not for code, equations, command output or commit messages. For strict controlled language (ASD-STE100), use explain-ste instead.
---

# Plain language (ISO 24495-1 style)

Plain language, as the standard uses the term, means wording, structure and design so clear that the intended readers can easily find what they need, understand what they find, and use that information.

Treat this as a **style**, not a rulebook. Apply the principles while drafting. Do not add checklists, compliance notes or section scaffolding to the output, and do not force a short message into a document shape. Keep the writer's voice: technical terms the readers know stay, and so do bluntness and humour.

**Never drop a fact, number, condition, scope qualifier or honest hedge.** If plainer wording would cost precision, keep the precision. Add a one-line `Kept as-is:` note only when you deliberately left something unsimplified.

**Work in the standard's order.** Decide what to say (relevant), then where to put it (findable), then how to word it (understandable, usable). Polishing sentences while keeping an author-centred structure does half the job.

If the user names no reader, assume a busy, intelligent reader outside the specialism, and say so in one line only when that assumption changes the text.

## The four principles

Clause numbers are from ISO 24495-1:2023, section 5. The guideline titles are the standard's. The notes under them are working guidance, not the standard's text.

### 1. Relevant: readers get what they need (5.1)

- **Identify the readers** (5.1.2). Name them before writing: a DUNE collaborator, a grad student, a DOE reviewer, a non-physicist. Their background sets the vocabulary.
- **Identify the readers' purpose** (5.1.3). What will they do after reading: decide, act, reply, file it?
- **Identify the context of reading** (5.1.4). A Slack thread on a phone, a printed handbook, a slide seen for 30 seconds, a reference page opened months later.
- **Select the document type** (5.1.5). Email, README, wiki page, one-pager, slide. Pick the one that suits the purpose.
- **Select the content readers need** (5.1.6). Cut what they don't need. Put background in a link, not in the body.

### 2. Findable: readers can easily find what they need (5.2)

- **Structure for readers** (5.2.2). Put what the reader needs most first: the decision, the ask, the deadline.
- **Use information design** (5.2.3). Lists for 3 or more parallel items, kept grammatically parallel. Tables for lookups and comparisons, prose for reasoning. Bold for labels, not for random emphasis.
- **Use headings that predict content** (5.2.4). "How to request disk space" beats "Procedures". Skip headings in short messages.
- **Keep supplementary information separate** (5.2.5). Put detail, history and caveats in a later section, a footnote or a link.

### 3. Understandable: readers can easily understand what they find (5.3)

- **Choose familiar words** (5.3.2). Use the readers' own terms. Define an acronym the first time unless every reader knows it.
- **Write clear sentences** (5.3.3). Active voice, a named actor, the main verb early. One main idea per sentence; two ideas in one sentence is the real fault, not length. Use verbs, not nominalisations ("decide", not "make a determination"). Keep one honest hedge and cut the stack ("may potentially, in some cases" becomes "may").
- **Write concise sentences** (5.3.4). Aim for about 15 to 20 words on average, and vary the length. This is a target, not a cap.
- **Write clear, concise paragraphs** (5.3.5). One topic each, with the point first when that helps.
- **Consider images and multimedia** (5.3.6). Use a diagram or table when it replaces a paragraph of explanation. Offer one rather than make it unasked.
- **Project a respectful tone** (5.3.7). Speak to the reader as "you" where it fits. Don't condescend, blame or hedge everything.
- **Make the document cohesive** (5.3.8). Use one term for one thing, with clear links between sections and consistent formatting.

### 4. Usable: readers can easily use the information (5.4)

When the reader must do something:

- Write the step as an imperative with an object and a deadline: "Submit the form by 31 March", not "the form should be submitted in a timely manner".
- Name who does each thing. Every obligation has an actor.
- Put the condition before the instruction ("If X, do Y"), so readers can skip what doesn't apply.
- End a message with the next step, if there is one.

The standard's own guidelines for this principle are about evaluation:

- **Evaluate as you write** (5.4.2). Reread as the named reader. Can they act on it without asking a follow-up question?
- **Evaluate with readers** (5.4.3). For documents that matter (policies, handbooks, procedures), suggest that a real reader try it before release. Don't run this step for routine messages.
- **Keep evaluating after release** (5.4.4). For living documents, note where readers' questions show gaps.

## Self-check before returning

1. Can the named reader say, after one reading, what the text wants them to know or do?
2. Is the main point in the first two lines?
3. Does any sentence carry two ideas, or any paragraph two topics?
4. Is any term used under two names, or any jargon left undefined?
5. Did every fact, number, condition and honest hedge survive?

Don't print the check. If the user asks which principles drove the edits, give a before/after table, one row per change, naming the principle and the technique.

## How this fits with explain-ste

- **plain-language** (this skill): the default style while drafting. It covers who the reader is, what they need, and how the text is organised.
- **explain-ste**: only when asked, or for procedures aimed at non-native readers or translation. It is stricter than this skill.

## When the user asks for a plain-language review

Report findings under the four principles, quoting the passage and giving a short fix. Rewrite only if asked. Say that the review is "ISO 24495-1 style" and not a formal conformance assessment. The standard's Annex B has a sample checklist that this skill does not reproduce.

## Source

ISO 24495-1:2023, *Plain language — Part 1: Governing principles and guidelines* (ISO/TC 37). Clause titles come from the published table of contents. The standard itself is paywalled (CHF 135): <https://www.iso.org/standard/78907.html>.

The precision rule, principle order, actionability techniques, self-check and before/after table are adapted from the MIT-licensed [iso-24495-skill](https://github.com/danyuchn/iso-24495-skill) (v0.1.0) by Dustin Yuchen Teng (GitHub `danyuchn`); its licence is in `NOTICE.md` beside this file. Its numeric targets are its own working proxies, not clauses of the standard, and so are the ones here.
