
# Markdown Report Template

Write the report to `<PROJECT_DIR>/experiment_report.md` following this template
in order. Replace `<PLACEHOLDER>` values with actual data.

**Rules:**

-   **Authoritative scores:** Use the exact `<BASELINE>`, `<BEST>`, `<REL>`, and
    `<BEST_NICKNAME>` recorded from `ae --json results best` (first item) and
    `initialAlphaEvolveProgram`. Do not recompute or swap scores.
-   **Approaches Explored table is mandatory:** Include at least 3 rows (top
    programs from `results best --top 5` plus `(baseline)`), with all four
    columns filled in. If top programs share the same core approach with minor
    parameter tweaks, state that clearly rather than inventing differences.
-   **Practical Impact is conditional:** Include only for real-world units
    (latency, throughput, memory, accuracy); omit for abstract or mathematical
    scores. Never fabricate cost projections.
-   **Chart image:** Embed `![Score Progression](score_progression.png)` under
    `## Score Progression` for Antigravity Markdown preview. Pass
    `<PROJECT_DIR>/experiment_report.md` directly to
    `ae results report --markdown`: the CLI automatically strips the
    `## Score Progression` section and its static image so the HTML report does
    not show two charts.

````markdown
# AlphaEvolve Experiment Report: <NICKNAME>

**Date:** <DATE>
**Status:** <STATE>
**Model:** <MODEL>
**Duration:** <DURATION>

## Result

<BASELINE> → <BEST> (+<REL>%)

## Practical Impact (if applicable)

| Before           | After            | Improvement        |
|------------------|------------------|--------------------|
<IMPACT_ROWS>

## Results Summary

| Metric              | Value                                    |
|---------------------|------------------------------------------|
| Baseline Score      | <BASELINE>                               |
| Best Score          | <BEST>                                   |
| Improvement         | +<ABS> (<REL>%)                          |
| Total Evaluations   | <TOTAL>                                  |
| Success Rate        | <RATE>%                                  |

## Score Progression

![Score Progression](score_progression.png)

## Approaches Explored

| Approach              | Program       | Score  | Outcome                          |
|-----------------------|---------------|--------|----------------------------------|
| <approach_label>      | <nickname>    | <score>| <1-sentence outcome>             |
| <approach_label>      | <nickname>    | <score>| <1-sentence outcome>             |
| ...                   | ...           | ...    | ...                              |
| Original              | (baseline)    | <score>| Baseline                         |

**Why <BEST_APPROACH> won:** <EXPLANATION>

## What Changed

```python
# Before
<KEY_LINES_FROM_BASELINE - focus on the 5-15 lines that matter>

# After
<KEY_LINES_FROM_EVOLVED - the corresponding changed lines>
```

## Best Program: <BEST_NICKNAME>

### Full Evolved Code

```python
<evolved code block>
```

## Failure Analysis

| Error Pattern  | Count       | Example             |
|----------------|-------------|---------------------|
| <pattern>      | <N>         | <brief description> |
| ...            | ...         | ...                 |
| Total failures | <N>/<TOTAL> | <failure_rate>%     |

(Or: "All evaluations succeeded (0% failure rate).")

## All Top Programs

| Rank | Nickname | Score | vs Baseline |
|------|----------|-------|-------------|
<TOP_PROGRAMS_TABLE>

## Reproduction

To reproduce this experiment:

```bash
ae --json experiment describe <NICKNAME>
ae --json results best <NICKNAME> --top 10
ae --json program show <BEST_NICKNAME> --experiment <NICKNAME> --code
```
````

