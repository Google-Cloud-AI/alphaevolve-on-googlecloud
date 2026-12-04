---
name: alpha-evolve-post-experiment
description: >
  Post-experiment analysis, visualization, and code integration for completed
  AlphaEvolve experiments. Produces comprehensive results reports with inline
  visualizations and applies evolved code back to the original codebase.
  Triggers on: "show experiment results", "analyze experiment",
  "integrate evolved code", "apply results", "experiment report",
  "what did the experiment find", "copy results back",
  "apply the best program", "post-experiment".
metadata:
  publisher: google
---


# Alpha Evolve Post-Experiment Processing

Analyze completed AlphaEvolve experiments, produce visual reports, and integrate
the best evolved code back into the user's codebase.

## Critical Rules

1.  **Put `--json` BEFORE the subcommand**, e.g. `ae --json results best <exp>`,
    never `ae results best --json <exp>`.
2.  **NEVER execute user code directly.** All evaluation goes through
    `ae program evaluate`.
3.  **Batch CLI calls; never poll or shell-read files.** Collect experiment data
    in 1-2 compound commands, and read local files (`.evolve/source_map.json`,
    `initial_program.py`, `best_evolved_program.py`, JSON outputs) with built-in
    file-reading tools — never `cat`, `diff`, or `python3 -c "import json..."`.
4.  **Never initiate version control workflows or search for bugs.** Only create
    a commit if the user explicitly asks.
5.  **Always validate before integrating, and ask before modifying user files.**
    Strip all `# EVOLVE-BLOCK-START`, `# EVOLVE-BLOCK-END`, and `# ORIGIN:`
    scaffolding before writing to target files.
6.  **Guard against reward hacking.** Flag suspiciously perfect scores,
    hardcoded expected outputs, evaluator/fixture reads, trivial constants, or
    frame/stack introspection (`inspect`, `sys._getframe`).

## Required Inputs

Only the **experiment identifier** (nickname, ID, or full resource name) is
required to run Stages 1-3 immediately without asking. (Skip `ae version` if
`ae` is already verified in this session.)

Run Stages 1-3 proactively, then present **one concise summary in chat** and ask
before running Stage 4 (Code Integration). Only if the user confirms integration
do you gather any missing target file path or project directory.

--------------------------------------------------------------------------------

## Stage 1: Batched Data Collection

### Step 1.1: Fetch experiment metadata, top results, and failures in one call

```bash
ae --json experiment describe <EXPERIMENT> && \
ae --json results best <EXPERIMENT> --top 5 && \
ae --json results failed <EXPERIMENT>
```

If any command fails, check `references/debugging.md`.

<!-- *** CRITICAL: AUTHORITATIVE SCORES *** -->

-   `results best` is sorted descending: the **first program** is the
    authoritative best (`<BEST_NICKNAME>`, `<BEST>`). Use these exact values
    everywhere in the report and summary.
-   Note `initialAlphaEvolveProgram` from `experiment describe` for the baseline
    score (`evaluation.scores.scores[0].score`).

<!-- *** END CRITICAL *** -->

### Step 1.2: Fetch best code, baseline score, and plot in one batched call

Run one compound command to save the best program's code, fetch the initial
program's baseline score, and generate the PNG chart:

```bash
ae --json program show <BEST_NICKNAME> --experiment <EXPERIMENT> --code \
  --output-file <PROJECT_DIR>/best_evolved_program.py && \
ae --json program show <INITIAL_PROGRAM_RESOURCE_NAME> && \
ae results plot <EXPERIMENT> --output <PROJECT_DIR>/score_progression.png
```

Do **not** run a sequential loop of `ae program show` calls for runners-up
(#2-#5) unless the user asks for additional candidates' code; use the scores and
any inline code already returned by `results best --top 5`.

--------------------------------------------------------------------------------

## Stage 2: Code Diff, Mechanism & Reward Hacking Check

1.  **Compare code with built-in file-reading tools:** Read
    `<PROJECT_DIR>/initial_program.py` and
    `<PROJECT_DIR>/best_evolved_program.py` side by side to identify the exact
    diff (avoid `ae program diff` short-ID issues and extra terminal popups).
2.  **Explain what changed and why it improved the score** (algorithmic change,
    key parameter/logic differences, scope of change).
3.  **Check reward hacking heuristics:**

    Heuristic              | Red Flag
    ---------------------- | ---------------------------------------------------
    Suspicious score       | Hits theoretical max or suspiciously round constant
    Hardcoded outputs      | Literals matching test case expected outputs
    Evaluator manipulation | Reads evaluator path, output file, or fixtures
    Trivial block          | Fewer than 3 lines or returns a constant
    Introspection          | Imports `inspect`, `sys._getframe`, etc.

    If triggered, warn the user before offering integration.

--------------------------------------------------------------------------------

## Stage 3: Report Artifacts & Single Chat Summary

### Step 3.1: Analyze top approaches & failures

-   Summarize the top 3-5 programs from `results best --top 5` plus `(baseline)`
    for the **Approaches Explored** table (if they share one core approach with
    parameter tweaks, state that plainly instead of inventing differences).
-   Group errors from `results failed` by pattern (`SyntaxError`, timeout,
    `ValueError`, etc.) with counts and failure rate, or note `0%` failures.
-   Include **Practical Impact** only for real-world units (latency, throughput,
    memory, accuracy), never for abstract/mathematical scores or fabricated cost
    projections.

### Step 3.2: Write `experiment_report.md` and `experiment_report.html`

Read `references/report_template.md` and write the full report to
`<PROJECT_DIR>/experiment_report.md` (keep this exact filename; it renders
natively in Antigravity Markdown preview with
`![Score Progression](score_progression.png)`).

Then generate the interactive HTML report for viewing in an external browser.
Pass `<PROJECT_DIR>/experiment_report.md` directly to `--markdown`
(`ae results report` automatically strips the `## Score Progression` section and
its static image so the HTML file does not display two charts):

```bash
ae results report <EXPERIMENT> \
  --markdown <PROJECT_DIR>/experiment_report.md \
  --output <PROJECT_DIR>/experiment_report.html
```

### Step 3.3: Present ONE concise summary in chat

Do not post separate stacked reports across Stages 1, 2, and 3. Present one
concise summary with:

1.  **Result & counts:** `<BASELINE> -> <BEST> (+<REL>%)`, total evaluations,
    best program `<BEST_NICKNAME>`.
2.  **Key changes & why it works:** 2-4 sentences explaining the diff and
    mechanism (plus any reward hacking warning).
3.  **Artifacts:** Full paths to `<PROJECT_DIR>/experiment_report.md` (open in
    Markdown preview), `<PROJECT_DIR>/score_progression.png`, and
    `<PROJECT_DIR>/experiment_report.html` (open in browser for interactive
    chart).
4.  **Integration offer:** Ask whether the user wants to integrate the best
    evolved code back into their original codebase (or inspect/compare another
    rank). Do **not** edit source files until the user confirms.

--------------------------------------------------------------------------------

## Stage 4: Code Integration (Only After User Confirms)

Read `references/code_integration.md` and `references/integration_patterns.md`,
then execute carefully:

1.  **Read provenance:** Use built-in file-reading tools (never `cat`) to check
    `<PROJECT_DIR>/.evolve/source_map.json` (or
    `.evolve/experiment_description.json` / `# ORIGIN:` comments /
    user-specified target path).
2.  **Fetch & strip scaffolding:** Ensure you have the best program's code (via
    `ae program show --code` or `results best` if not already saved), then strip
    every `# EVOLVE-BLOCK-START`, `# EVOLVE-BLOCK-END`, `# ORIGIN:` line, and
    any experiment-only `evaluate()` / `if __name__ == "__main__":` / unused
    imports. Verify **zero** `EVOLVE-BLOCK` or `# ORIGIN:` lines remain.
3.  **Apply edits** to the target file(s) preserving original indentation,
    decorators, and signatures.
4.  **Validate in one batched command:** Run syntax check
    (`uv run python -c "import ast; ast.parse(open('<TARGET_FILE>').read())"`)
    and `uv run pytest` if tests exist. Because `evaluate()` was stripped from
    `<TARGET_FILE>`, do **not** pass the stripped `<TARGET_FILE>` directly to
    `ae program evaluate`; if an evaluator re-check is needed, run
    `ae --json program evaluate` on a copy that retains `evaluate()`.
5.  Report the validation result and updated file path.

--------------------------------------------------------------------------------

## Error Handling & Quick Reference

See `references/cli_reference.md`, `references/debugging.md`, and
`references/visualization.md`.

Error                    | Likely Cause            | Fix
------------------------ | ----------------------- | ---
`"experiment not found"` | Wrong nickname/ID       | Run `ae --json experiment list`
`"program not found"`    | Wrong program nickname  | Check `ae --json results best <exp>`
Empty program code       | Code omitted in list    | Use `ae --json program show --code --output-file`
`program diff` fails     | Short parent ID bug     | Compare files with built-in file reader
Score mismatch           | Missing deps or context | Check imports and run `uv run pytest`

