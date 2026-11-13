# Spelling teacher theme

Match the exercises' yellow teacher-answer styling without changing math styles, authentication, recordings, or student visibility.

1. Reuse the existing `--answer` background and `--answer-line` border tokens.
2. Add a spelling-specific teacher-text wrapper to the active word, clue transcripts, and origin explanation/source links. Apply the theme only to nonempty wrappers in teacher mode so students never see empty highlighted panels.
3. Give the teacher-mode notice the same yellow accent; retain the student-mode styling and neutral playback/timer/results controls.
4. Run role/quiz regression tests and a production Hugo build. No audio regeneration is necessary.

Implemented: teacher word/transcript/explanation wrappers and teacher-mode notice reuse the exercises' yellow tokens; empty student wrappers remain unstyled. All 27 quiz/preview tests and the production Hugo build pass. Math/auth/audio content is unchanged; visual browser review remains manual in this restricted environment.
