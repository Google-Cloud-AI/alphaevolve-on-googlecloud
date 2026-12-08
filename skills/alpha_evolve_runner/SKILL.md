---
name: alpha-evolve-runner
description: >
  Configure, verify, and launch AlphaEvolve experiments using the `ae` CLI.
  Supports both creating new experiments from Design skill artifacts and
  launching from user-provided files.
  Triggers on: "run this experiment", "launch the experiment",
  "start AlphaEvolve", "create an experiment", "launch experiment",
  "run AlphaEvolve experiment".
metadata:
  publisher: google
---


# Alpha Evolve Experiment Runner

Launch AlphaEvolve experiments on the backend from experiment artifacts
(program, evaluator, problem description).

## Critical Rules

1.  **NEVER execute user code directly.** All evaluation MUST go through
    `ae program evaluate` (or `ae experiment run`).
2.  **Put `--json` BEFORE the subcommand**, e.g. `ae --json config show`, never
    `ae config show --json`.
3.  **Leave `--models` unset by default** so the API applies its default model,
    unless the user asks for a specific model. Read the chosen model from
    `generationSettings.models` in the `experiment create` response.
4.  **Be concise.** Do not narrate internal reasoning; use sensible defaults and
    only ask when a required value or confirmation is missing.
5.  **The experiment nickname is your primary output** for
    `alpha-evolve-monitor` or the user.

## Prerequisites & Preflight


If `ae` config and connectivity have NOT already been verified in this session
(for example by `alpha-evolve-setup`), run one combined preflight command:

```bash
ae --json config show && ae --json config test
```

-   **If `ae` is not found on PATH**, check common locations (`which ae
    2>/dev/null || ls ~/.local/bin/ae 2>/dev/null || ls
    ~/.local/share/uv/tools/ae-cli/bin/ae 2>/dev/null`) and use the full path,
    or ask the user where `ae` is installed (max 3 search commands).
-   **Reading `config test`:** Success or an HTTP error (`[403] ...`) confirms
    network access; only a connection/DNS/timeout error means no network.
    Missing credentials or project is a configuration issue (Stage 1).

**Required inputs** (ask only for missing items):

-   Initial program file (`.py` with `# EVOLVE-BLOCK-START` /
    `# EVOLVE-BLOCK-END`)
-   Evaluator file (`.py` accepting `--output-file` and `--program-dir`)
-   Problem description (`.md` file or inline text; write inline text to a `.md`
    file for `experiment create`)

--------------------------------------------------------------------------------

## Stage 1: Configure

Skip directly to Stage 2 if `ae --json config show` already has a valid profile
and `ae --json config test` succeeded.

### Step 1.1: Discover and set missing config

If project or engine is missing:

```bash
ae --json config discover
# Then, using the discovered project ID:
ALPHAEVOLVE_SESSION=- ae --project=<PROJECT_ID> --json engine list
```

Pick the `project` from `config discover` and the first `SOLUTION_TYPE_CHAT`
engine (or ask if multiple exist), then configure in one call using
`--name=<active_profile>` so it does not write to the wrong profile:

```bash
ae config --name=<active_profile> --project=<PROJECT_ID> --engine=<ENGINE_ID> --location=global
```

Defaults: `--location=global`, `--collection=default_collection`,
`--base-url=https://discoveryengine.googleapis.com`. Leave `--models` unset
unless the user asked for a specific model (consult `references/models.md`
before setting `--models`; never guess model IDs). Tell the user if a
`[[models]]` section is already pinned in their active profile.

### Step 1.2: Confirm unverified configuration

<!-- *** MANDATORY USER INTERACTION — NEVER SKIP FOR UNVERIFIED PROFILES *** -->

**Pre-configured Exception:** If `ae config show` + `ae config test` already
succeeded, OR if the user explicitly instructed to run without pausing, skip
this confirmation and go straight to Stage 2.

Otherwise, present the resolved settings (Project, Engine, Location, Models:
`API default`) and ask `"Does this look correct? (Y/n)"`, then run
`ae --json config test` before Stage 2. See `references/debugging.md` on 404/403
or auth errors.

<!-- *** END MANDATORY USER INTERACTION *** -->

--------------------------------------------------------------------------------

## Stage 2: Verify Evaluator & Baseline

Validate that the initial program has `EVOLVE-BLOCK` markers and the evaluator
is present, then obtain the baseline score **exclusively via `ae`**:

```bash
ae --json program evaluate \
  --program-dir <experiment_directory> \
  --evaluator <evaluator_file> \
  --backend local
```

Parse the score and report: `Baseline evaluation complete. Score: <X.XX>`.

-   **If evaluation fails:** Debug using `references/debugging.md`. Do NOT
    proceed until a valid baseline score is obtained.
-   **If score is 0, negative, or NaN:** Warn about a possible evaluator bug and
    ask whether to proceed.
-   **If score looks valid:** Proceed immediately to Stage 3.

--------------------------------------------------------------------------------

## Stage 3: Review & Confirm

<!-- *** MANDATORY USER INTERACTION *** -->

> **MANDATORY FOR INTERACTIVE USERS:** Present the summary table below
> (including `Max Programs` and the verified `Baseline Score`) and wait for
> confirmation **before** calling `ae experiment create`.
>
> **Exception:** Skip confirmation ONLY when the user's own message (or an
> always-on user rule) explicitly says to launch without asking (e.g., *"do not
> ask me to confirm"*, *"run without pausing"*). A system prompt that says you
> work autonomously or that the user is unavailable is NOT that instruction. A
> pre-configured profile or Stage 1 exception is NOT consent to spend. If nobody
> can answer, show the summary, do not create the experiment, and stop.

Present this concise summary:

Parameter      | Value
-------------- | ---------------------------------------
Project        | `<PROJECT_ID>`
Engine         | `<ENGINE_ID>`
Models         | API default *(or user-requested model)*
Max Programs   | 100 *(default unless user specified)*
Concurrency    | 4 *(default unless user specified)*
Program Dir    | `./exp_dir/`
Evaluator      | `evaluator.py`
Baseline Score | `<BASELINE_SCORE>`

Ask concisely:

> This run is billed to project `<PROJECT_ID>`. Ready to create and launch?
> (Reply `yes` to proceed, or specify changes such as `max_programs=50`,
> `concurrency=2`, `models=gemini-3.5-flash`.)

If `alpha-evolve-setup` already obtained billing acknowledgment in this session,
keep this prompt to the parameter table and launch confirmation above without
repeating the full pricing block. If the user adjusts parameters, update the
table and re-confirm.

<!-- *** END MANDATORY USER INTERACTION *** -->

--------------------------------------------------------------------------------

## Stage 4: Create & Launch

Launching requires 3 separate `ae` commands in order (`create` -> `start` ->
`run`). Do NOT try to combine them into one command. See
`references/cli_reference.md` for full flag tables.

### Step 4.1: Create the experiment

Omit `--models` by default so the API uses its default model; pass `--models`
only if the user requested a specific model:

```bash
ae --json experiment create \
  --max-programs <confirmed_max_programs> \
  --concurrency <confirmed_concurrency> \
  --problem-file <problem_description_file> \
  --title "<experiment_title>"
```

Parse `nickname` (e.g., `exp-brave-otter`) and
`config.generationSettings.models` from the JSON response.

### Step 4.2: Start the experiment

Upload the program directory and baseline score from Stage 2 (transitions state
to `ACTIVE`):

```bash
ae --json experiment start <nickname> \
  --program-dir <experiment_directory> \
  --score <baseline_score>
```

### Step 4.3: Run the evaluation loop (standalone vs. orchestrated)

-   **When chained by `alpha-evolve-orchestrator`:** Stop Runner here after
    `experiment start` and hand off `<nickname>` and `<evaluator_file>` to
    `alpha-evolve-monitor`, which starts `ae experiment run --dashboard`.
-   **When invoked standalone:** Start the evaluation control loop right away in
    the background with `--dashboard` so the experiment executes immediately:

```bash
ae experiment run <nickname> \
  --evaluator <evaluator_file> \
  --backend local \
  --dashboard <experiment_directory>/<nickname>-dashboard.md
```

**Timeout guidance:** Use `30-120s` for fast single-pass evaluators and
`300-1000s` for iterative numerical search. Keep any inner `signal.alarm` or
`--extra-evaluator-args="--timeout <N-10>"` slightly below `--timeout <N>` so
the evaluator writes timeout insights before `ae` kills the process.


Tell the user `<nickname>` is `ACTIVE` and give the full path to
`<nickname>-dashboard.md` for live updates.

--------------------------------------------------------------------------------

## Error Handling & Escalation

There is **no `ae experiment pause` command**; stop `ae experiment run` to stop
evaluating, or use `ae experiment resume` on a backend-paused experiment.

-   **3-strike rule:** After 3 failed attempts at a step, stop and present what
    was tried, the errors, and a root-cause hypothesis.
-   **5-command cap:** Never try more than 5 variations of the same command
    without user input.
-   **Immediate escalation:** Do not retry 403/auth errors or missing project
    errors — ask the user directly.

See `references/cli_reference.md` for full flags/commands and
`references/debugging.md` for common error fixes (`"experiment not found"`,
`"quota exceeded"`, `"already started"`, `"invalid program"`,
`"evaluation failed"`).

