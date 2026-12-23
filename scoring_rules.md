# Scoring predictions

For each row of the sample file decide whether the claim came true by its due date, using web evidence (WebSearch; search several in one turn) dated after the prediction. Never use SemiAnalysis' own later statements as the only evidence when anything independent exists. Do not guess from memory.

Verdicts: `right` (direction and number/date within about 15% or one quarter), `partly` (direction right, size or timing clearly off), `wrong`, `unclear` (no adequate public evidence, not yet due, or too vague). Use `unclear` honestly rather than stretching. Also set `obvious`: true if it was already consensus or officially announced when published, so being right shows little skill.

Output one JSON per line: `{"id":0,"verdict":"","obvious":false,"evidence":"at most 30 words, own words","url":""}`. Reply with only the counts per verdict and the 2-3 most notable hits and misses.
