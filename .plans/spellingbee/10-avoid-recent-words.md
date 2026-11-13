# Avoid recently played words

## Goal

Reduce repeats between spelling quiz rounds by remembering word IDs whose pronunciation has actually started, separately for each spelling part.

## Behavior

- [x] Store played IDs in local storage and tolerate unavailable or malformed storage.
- [x] Choose each round from playable words absent from the basket when at least the quiz size (currently ten) remain.
- [x] Empty the basket before choosing from the full playable bank whenever fewer than the quiz size remain.
- [x] Add a word to the basket when its pronunciation playback starts; do not count words merely selected into a round.
- [x] Keep each round randomized and without duplicate words.

## Recommendation

Track words when their pronunciation actually starts. This matches “played before” and avoids marking unplayed questions from an abandoned round as used. Store IDs per part so other parts have independent cycles.
