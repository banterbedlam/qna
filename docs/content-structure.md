# Content folder structure

The home page offers Math topics, one “See all” link to `/math/`, and a link to `/spelling/`. Math follows this hierarchy:

```text
content/
  _index.md
  math/
    _index.md                         # /math/ — topic directory
    lcm-and-gcf/
      _index.md                       # /math/lcm-and-gcf/ — practice sets
      lcm-and-gcf-01/
        _index.md                     # practice-set title and description
        001.md                        # one question and its answers
    square-roots/
      _index.md
      square-roots-01/
        _index.md
        001.md
    multiplier/
      _index.md
      multiplier-hundreds-to-one-digit-01/
        _index.md
        001.md
  spelling/
    _index.md                         # /spelling/
    part-01/                          # spelling part and its word bank
```

The current visible collections are:

| Topic | Practice sets |
| --- | --- |
| LCM and GCF | LCM and GCF Word Problems 01 |
| Square Roots | square roots 001 |
| Multiplier | 14 multiplication sets: two sets for each of seven operand-size combinations |

## Add a topic

Create `content/math/<topic-slug>/_index.md`:

```yaml
---
title: "Topic Name"
weight: 4
summary: "A short description of the skill."
---

Choose a practice set below.
```

Use a lowercase, hyphenated directory name and an unused weight to order topics. The topic automatically appears on the home page and `/math/`; no hardcoded menu changes are needed. Do not add questions directly to a topic directory.

## Add a practice set or question

Create sets under their topic: `content/math/<topic-slug>/<set-slug>/`. Each set needs an `_index.md` with its title, weight, summary, description, and optional `groupStatus`. Sets are ordered within their topic by weight, then path. Questions are numbered `001.md`, `002.md`, and so on, with increasing weights within the set. Follow [Math question authoring](math-question-authoring.md) for the full question and answer contract.

The topic page lists sets; a set page lists questions; an individual question links back to its set. The `topic` metadata on a question is private and does not control this hierarchy. Displayed set and question counts are calculated from published pages.

## Hide unpublished content

Keep the existing `build` and `cascade.build` exclusions when moving disabled collections. See the authoring guide for the exact settings. `groupStatus: "disabled"` alone does not hide a collection. Historical disabled LCM/GCF sets and the disabled sample remain under `content/math/lcm-and-gcf/` and are not listed or rendered.

## Routes and builds

Math routes begin with `/math/`; `/exercises/` is retired. Changing a folder changes its URL. Templates live under `layouts/math/`, with the shared topic card in `layouts/partials/math-topic-card.html`. Use Hugo page permalinks for navigation so a deployment under a prefix such as `/practice/` works too.

Run `hugo --cleanDestinationDir` after moving content and replace the deployed output, including removing obsolete pages. This prevents old `/exercises/` pages from lingering on hosting. Run `python3 -m unittest discover -s tests -p 'site_release_test.py' -v` to verify the hierarchy, links, counts, answer tabs, and spelling isolation under both root and prefixed URLs.

Spelling uses its own content and layouts; see [Spelling content](spelling-content.md). Generated audio beneath `static/audio/spelling/` is ignored by Git; `.gitkeep` preserves that directory. Generate audio locally before deploying a playable spelling quiz.
