# Creating Math Questions and Answers

This guide is for an author or another AI chat creating content for this Hugo math practice website. You can attach this entire file to another chat together with your example question and the prompt below.

## Exercise Styles

Exercises can be direct calculations, expressions to simplify, equations to solve, comparisons, sequences, multi-part questions, or word problems (soal cerita). Match the supplied example's style unless asked to change it. Do not automatically turn numerical worksheets into stories.

For example, `examples/sqrt_examples.jpeg` contains direct calculations using square roots and powers. Similar exercises should present expressions with brief instructions such as "Calculate." A new practice set gets a new group under its topic, such as `content/math/square-roots/square-roots-and-powers-01/`.

## Start From an Example

Specify whether you want the example transcribed and solved, new questions inspired by it, or both. Preserve exact numbers and meaningful details when transcribing. For new questions, preserve the underlying mathematical skill while varying the setting, numbers, and reasoning.

If an image or example is unclear, ask about the unclear part before solving it. Do not guess missing numbers, units, diagrams, or conditions. Point out contradictions in a supplied answer and provide the corrected reasoning.

State the audience, language, exercise style, number of questions, desired difficulty sequence, destination topic and group, starting filename, and starting weight. New groups start at `001.md` with weight `1`. For existing groups, check the files and continue from the next unused number.

## Files, Topics, and Groups

Math uses the hierarchy **Math → topic → practice set → question**. The home page lists topics and links to `/math/` through “See all”. `/math/` lists topics; each topic page lists its practice sets. Spelling remains a separate section at `/spelling/`.

Read [Content folder structure](content-structure.md) before choosing a destination. Current topics are `lcm-and-gcf` (LCM and GCF), `square-roots` (Square Roots), and `multiplier` (Multiplier). Reuse the correct topic directory for additional sets. Create an `_index.md` for a genuinely new topic and place its practice sets underneath it. Never put a practice set directly under `content/math/` or recreate `content/exercises/`.

The question's `topic` frontmatter remains private classification; it does not create topic pages. The directory hierarchy determines navigation and URLs. Topic and practice-set `_index.md` files have quoted titles and integer weights; weights order siblings, so each new set should use the next available weight within its topic. Each set's questions start at filename `001.md` and weight `1`.

Each question and its answers belong in one Markdown file:

```text
content/math/square-roots/square-roots-and-powers-01/_index.md
content/math/square-roots/square-roots-and-powers-01/001.md
content/math/square-roots/square-roots-and-powers-01/002.md
```

The group `_index.md` describes the collection. Each numbered file holds one question. Filenames use three digits; `weight` controls ordering. Use distinct, increasing weights and preserve existing files.

Here is a complete, verified question file:

```markdown
---
title: "Square Root Multiplication"
weight: 1
topic: "square-roots-and-powers"
difficulty: "easy"
answer:
  simple: |
    **28.**
  detailed: |
    Evaluate the square roots: \(\sqrt{49} = 7\) and \(\sqrt{16} = 4\).

    Then multiply: \(7 \times 4 = 28\).
---

Calculate:

$$
\sqrt{49} \times \sqrt{16}
$$
```

This example illustrates the file format; create fresh questions when requested.

A worksheet with ten independent expressions normally becomes ten question files. Related subparts may share one file, labeled (a), (b), and so on; label the corresponding answers the same way. Counts on the website count files, not subparts. Do not put the entire collection in `_index.md`.

## Content Contract

- Use YAML frontmatter between `---` lines, followed by the student question as the Markdown body.
- Quote titles and other text metadata. Use spaces for indentation. Keep every line of a `|` answer block indented consistently, including equations and lists.
- `title` is a short student-facing title. `weight` is an integer. `topic` is private classification such as `lcm`, `gcf`, or `mixed`. Optional `difficulty` values are `easy`, `medium`, `hard`, and `hardest`.
- Use `answer.simple` for the concise final answer, including units and every requested sub-answer. Use `answer.detailed` for the reasoning and the same final result.
- Both variants produce Simple/Detailed tabs. A single nonempty variant produces one answer without tabs. A plain `answer: |` Markdown string is also supported. Prefer both variants for generated practice sets.
- Student question text belongs only in the body. Keep solutions and hints that reveal the method in answer fields. Do not add `## Answer` sections to the body.
- Metadata does not automatically create difficulty badges or topic labels. Avoid naming the required operation in the question if identifying it is part of the challenge.
- Use ordinary Markdown, without raw HTML, scripts, or template code. Teacher answers are hidden by the website automatically; authors do not add login logic.

## Mathematical Notation

Use `\( ... \)` for inline math, for example `\(6 \times 3 = 18\)`. Single-dollar inline math is not configured.

Use `$$` on separate lines for display equations. Within a YAML answer block, indent the entire equation:

```yaml
answer:
  detailed: |
    Factor both intervals:

    $$
    \begin{aligned}
    6 &= 2 \times 3 \\
    9 &= 3^2
    \end{aligned}
    $$

    Therefore, the first shared interval is \(2 \times 3^2 = 18\) days.
```

Keep literal LaTeX backslashes in Markdown and YAML block strings. Use `\text{cm}` for units inside equations. Prefer short equations that fit a tablet screen.

For numerical worksheets, use `\sqrt{49}`, `3^2`, `\times`, `\div`, `\frac{a}{b}`, and parentheses as needed. Preserve exactly what lies under a radical. A colon used for division in a source worksheet can be rendered as `\div` when its meaning is clear. Distinguish the principal square root \(\sqrt{49}=7\) from solving \(x^2=49\), whose real solutions are \(x=\pm7\).

## Difficulty and Quality

Increase reasoning complexity as well as numbers. Easy questions can use two small quantities and one direct decision. Medium questions can add a third quantity, a unit conversion, or a clock/weekday calculation. Hard questions can combine decisions or introduce meaningful constraints. The hardest questions can connect multiple stages so an earlier result is needed later, or require reasoning about offsets, leftovers, or feasible solutions. Explain every extra step at the intended student's level.

For LCM questions, distinguish the next coincidence from the starting coincidence. State whether schedules include weekends. For GCF questions, specify identical contents, no leftovers, and whether the goal is the greatest number of packages or longest piece. For divisible materials, specify allowed units or minimum increments when asking for a maximum number of kits; otherwise infinitely small portions can make the problem ill-defined.

Before delivering each file:

For calculations, increase difficulty through operation order, parentheses, nested expressions, or connected steps at the student's level. Specify whether answers should be exact or rounded; use perfect squares when integer square roots are intended. Larger numbers alone do not establish difficulty. Check division by zero and the allowed number domain. The LCM/GCF examples above apply only to that topic.

1. Solve the question independently; do not assume a supplied answer is correct.
2. Check the result against every original condition, including maximality or the earliest positive time.
3. Verify divisions, counts, units, conversions, dates, weekdays, and a.m./p.m. where applicable.
4. Ensure the simple answer, detailed explanation, and question agree. Remove abandoned calculations or phrases such as "Wait" and "actually" left over from correcting a draft.
5. Check the requested quantity and exact difficulty distribution. Avoid duplicate questions or merely relabeling an easy question as hard.

## Group Description and Publication

A new group needs an `_index.md`, for example:

```markdown
---
title: "Fractions Practice 01"
weight: 2
summary: "Practice sharing and comparing fractions."
description: "Practice calculating, simplifying, and comparing fractions."
groupStatus: "ready"
---

Practice fractions through everyday situations.
```

`groupStatus` is descriptive text, not a publication switch. Update any hardcoded question count in a group's description when adding questions; the website calculates displayed counts automatically.

To exclude an individual question from generation and listings, add this frontmatter:

```yaml
build:
  render: never
  list: never
```

To exclude a whole group and its descendants, put both settings in its `_index.md`:

```yaml
build:
  render: never
  list: never
cascade:
  build:
    render: never
    list: never
```

After adding content, run `hugo --cleanDestinationDir`, check the group order/count, and review both answer variants while logged in. Deploy the refreshed output so removed pages are also removed from hosting.

## Reusable Prompt for Another Chat

Copy this prompt, fill in the placeholders, and attach this guide and your source example:

```text
Create math questions and verified answers for my Hugo practice website.
Follow the attached math-question-authoring.md guide exactly.

Source example: [paste the question or attach its image]
Task: [solve/transcribe the example, create new questions inspired by it, or both]
Audience/grade: [fill in]
Language: English
Exercise style: [match the example / direct calculations / equations / word problems / mixed]
Mathematical skills: [fill in, or infer from the example]
Number of NEW questions: [fill in]
Difficulty sequence: [for example: 5 easy, 5 medium, 2 hard, 2 hardest]
Destination: content/math/[topic-slug]/[group-name]/
Starting filename: [001.md for a new group, or the next unused filename]
Starting weight: [1 for a new group, or the next unused weight]
Topic directory: [existing topic slug / create a topic with _index.md]
Group: [existing group / create a new group with _index.md under the topic]
Additional constraints: [fill in]

If the source is unclear, ask about the unclear part. For new questions,
preserve the example's exercise style and intended skills while varying
numbers, operations, and reasoning. Do not automatically add story contexts.
Make later difficulty levels require more reasoning, not just larger numbers.
Include a concise answer and a complete age-appropriate explanation in each file.
Independently verify every answer and all units, constraints, and dates.

Return each complete Markdown file in its own fenced markdown block,
with the exact destination path immediately above it. Keep solutions in
answer frontmatter and only the student question in the Markdown body.
Finish with a short inventory of filenames and difficulty levels,
and report any unresolved ambiguity. Do not claim to have saved files or
tested a Hugo build unless you actually have access and performed those actions.
```
