---
name: alpha-evolve-monitor
description: >
  Monitor running AlphaEvolve experiments, run the evaluation control loop,
  and report results using the `ae` CLI.
  Triggers on: "monitor experiment", "check experiment status",
  "run evaluation loop", "show experiment results", "how is the experiment
  doing", "experiment progress", "monitor AlphaEvolve".
metadata:
  publisher: google
---


# Alpha Evolve Experiment Monitor

Monitor AlphaEvolve experiments, run the local evaluation control loop, and
report progress concisely without spamming terminal commands.

## Critical Rules

1.  **Put `--json` BEFORE the subcommand**, e.g.
    `ae --json experiment describe <exp>`, never
    `ae experiment describe --json <exp>`.
2.  **NEVER execute user code directly.** All evaluation must go through
    `ae experiment run`.
3.  **Zero polling popups.** Do NOT run `ae --json experiment describe` or
    `ae results plot` on a 60-second timer. Monitor progress with built-in
    background job status tools and built-in file-reading tools on
    `<PROJECT_DIR>/<EXPERIMENT>-dashboard.md`.
4.  **Experiment identifiers are flexible.** Nicknames (`brave-otter`), short
    IDs, and full resource names work interchangeably in `ae` commands.
5.  **Do NOT relaunch terminal experiments.** If an experiment is `COMPLETED`,
    `FAILED`, or `CANCELLED`, never run `experiment create`, `start`, `resume`,
    or `run` on it.
6.  **If `ae` has not been verified in this session**, run `ae version` once.
    Skip this check if `ae` already succeeded earlier in the session.

--------------------------------------------------------------------------------

## Stage 1: Identify the Experiment

### Step 1.1: Get the experiment identifier

Use the nickname/ID provided by the user or `alpha-evolve-runner`. If none was
provided, ask the user or run:

```bash
ae --json experiment list
```

### Step 1.2: Check current state

Run once when inspecting an experiment or before starting the control loop:

```bash
ae --json experiment describe <EXPERIMENT>
```

Check `state` (strip any `EXPERIMENT_STATE_` prefix):

-   **ACTIVE**: Proceed to Stage 2.
-   **COMPLETED / FAILED / CANCELLED**: Do NOT start `ae experiment run`.
    -   If chained from `alpha-evolve-orchestrator`, hand off immediately to
        `alpha-evolve-post-experiment`.
    -   If invoked standalone, jump to Stage 4 (Standalone Terminal Report).
-   **PAUSED**: Ask if the user wants to resume. If yes, run
    `ae --json experiment resume <EXPERIMENT>` and proceed to Stage 2.
-   **INITIALIZED**: Tell the user the experiment is not started yet and needs
    `alpha-evolve-runner` (or
    `ae experiment start <nickname> --program-dir <dir> --score <score>`).
-   **Errors**: See `references/debugging.md`.

--------------------------------------------------------------------------------

## Stage 2: Start and Monitor the Control Loop

> **CRITICAL:** `ae experiment run` drives the experiment by acquiring
> candidates, evaluating them locally, and submitting scores. Without it, an
> `ACTIVE` experiment stalls.

### Step 2.1: Determine the evaluator

Use the evaluator path from `alpha-evolve-runner` or ask the user for it (the
Python file accepting `--output-file` and `--program-dir`). If the control loop
is already running elsewhere, skip to Step 2.3.

### Step 2.2: Start the control loop in the background

Launch `ae experiment run` using your runtime's background execution tool,
always passing `--dashboard`:

```bash
ae experiment run <EXPERIMENT> \
  --evaluator <EVALUATOR_FILE> \
  --timeout 60 \
  --backend local \
  --dashboard <PROJECT_DIR>/<EXPERIMENT>-dashboard.md
```

Notes:

-   Use `<PROJECT_DIR>/<EXPERIMENT>-dashboard.md` so concurrent experiments do
    not overwrite each other.
-   Adjust `--timeout` (seconds per evaluation) if evaluations take longer than
    60s. Use `--max-iterations N` only if the user requested an iteration cap.
-   **Do NOT run `ae results plot` here**, and **never edit
    `<EXPERIMENT>-dashboard.md`** to embed `![Score Progression](...)` —
    `ae experiment run --dashboard` overwrites that file after every evaluation.

Immediately give the user one concise message with the full absolute path:

> Started the evaluation control loop for `<nickname>`. Open
> `<full_absolute_path>/<EXPERIMENT>-dashboard.md` in Markdown preview to watch
> live score updates and the leaderboard.

### Step 2.3: Monitor without polling popups

-   **Do NOT** run `ae --json experiment describe` or `ae results plot` on a
    periodic timer.
-   **Do not end your turn while the loop runs.** Wait on the background
    `ae experiment run` job with your built-in command-status tool, using the
    longest wait it allows per call. Checking a job's status is not a terminal
    command, so it asks the user for nothing. Keep waiting until the job exits,
    then go to Stage 4.
-   To check scores mid-run (or when the user asks for an update), read
    `<PROJECT_DIR>/<EXPERIMENT>-dashboard.md` directly with built-in
    file-reading tools.
-   Run `ae --json experiment describe <EXPERIMENT>` during monitoring **only**
    if the background loop exited unexpectedly, appears stalled, or is running
    externally and the user asked for a live check.
-   Run `ae results plot` during monitoring **only** if the user explicitly asks
    for a chart mid-run.
-   **Never dump the entire `<EXPERIMENT>-dashboard.md` inline into chat.** Give
    one short status note (state, evaluation count, best score, dashboard path)
    when a meaningful change occurs or when asked.

--------------------------------------------------------------------------------

## Stage 3: Mid-Run Diagnostics (On Request)

If the user asks why programs failed during a run:

```bash
ae --json results failed <EXPERIMENT>
```

For one specific program:

```bash
ae --json program show <NICKNAME> --experiment <EXPERIMENT> --insights
```

Summarize failure patterns concisely rather than dumping raw JSON.

**JSON fields in `ae --json experiment describe <exp>`:**

-   `state`: Strip `EXPERIMENT_STATE_` prefix.
-   `stats.evaluatedCandidatesCount` or `evaluatedProgramsCount`: Eval count.
-   `stats.bestScore` or `bestScore`: Best score (if absent, query
    `ae --json results best <exp> --top 1`).
-   `config.title`: Experiment title.
-   `config.generationSettings.models`: Generation models.

--------------------------------------------------------------------------------

## Stage 4: Completion & Handoff

### When chained from `alpha-evolve-orchestrator`

As soon as the background `ae experiment run` job finishes (or `describe`
reports a terminal state), **skip all Stage 4 CLI dumps** and hand off
immediately to `alpha-evolve-post-experiment`. That skill batches final queries,
plots the chart, writes `experiment_report.md`, and handles code integration
without duplicate CLI calls or duplicate reports.

### Standalone Terminal Report (when NOT chained from Orchestrator)

When monitoring standalone finishes, or when the user asks for the status of an
already-completed experiment:

1.  If you do not already have final stats from `describe` in Step 1.2 (or if
    `bestScore` is missing from `describe`), fetch them in one command:

    ```bash
    ae --json experiment describe <EXPERIMENT> && ae --json results best <EXPERIMENT> --top 5
    ```

    If the control loop ran to completion in this session and the user wants a
    chart right away, generate it now:

    ```bash
    ae results plot <EXPERIMENT> --output <PROJECT_DIR>/score_progression.png
    ```

2.  Inspect the background job's completion status using built-in job-status and
    file-reading tools (never `ps -p <PID>` or `tail -20 /tmp/...`).

3.  Post **one concise status note** in chat (do not dump the full dashboard
    file alongside a second report):

    > **Experiment `<NICKNAME>` — `<STATE>`** Evaluations: `<COUNT>` | Best
    > score: `<BEST_SCORE>` (`<BEST_PROGRAM>`) Dashboard:
    > `<full_absolute_path>/<EXPERIMENT>-dashboard.md`

4.  Offer next steps: full analysis and report (`alpha-evolve-post-experiment`),
    comparing with parent (`ae program diff <best_nickname>`), or integrating
    the best program into the user's codebase.

--------------------------------------------------------------------------------

## Error Handling & Quick Reference

See `references/cli_reference.md`, `references/debugging.md`, and
`references/models.md`.

Error                    | Likely Cause                     | Fix
------------------------ | -------------------------------- | ---
`"experiment not found"` | Wrong nickname or ID             | Run `ae --json experiment list`
404                      | Wrong experiment name or project | Check `ae --json config show`
403                      | Missing IAM permissions          | Needs Discovery Engine Editor
`"evaluation failed"`    | Evaluator bug or missing deps    | Add deps via `uv tool install --with`
Loop exits with 0 evals  | Backend still generating         | Wait briefly and retry `run`
`"quota exceeded"`       | Project quota limit              | Delete old experiments or raise quota

