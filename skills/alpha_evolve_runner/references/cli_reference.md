
# ae CLI Reference

Quick reference for `ae` CLI commands used by the Experiment Runner skill.

## Global Flags

| Flag | Description |
|------|-------------|
| `--json` | Output structured JSON. **Global flag: must go BEFORE subcommand** (e.g. `ae --json config show`) |
| `--compact` | Compact JSON output (single line) |
| `--verbose` | Enable verbose logging |
| `--project <id>` | Override project for this command |
| `--location <loc>` | Override location for this command |

## Configuration

### ae config

Interactive or non-interactive configuration setup.

```bash
# Non-interactive (set specific values)
ae config --project=my-project --engine=my-engine --location=global

# Pin model(s) - bare name, or name=...,weight=... (repeatable). Leave unset
# to use the API default, which tracks the strongest GA Gemini.
ae config --models=gemini-3.5-flash

# Set named profile
ae config --name=staging --project=staging-project --engine=staging-engine
```

### ae config show

Display active profile configuration.

```bash
ae --json config show
```

JSON output includes: `Profile`, `Project`, `Location`, `Collection`, `Engine`,
`Session`, `Models`, `Base URL`, `Output Format`.

### ae config test

Test API connectivity with current configuration.

```bash
ae --json config test
```

Returns success/failure with error details on failure.

### ae config list

List all configured profiles.

```bash
ae --json config list
```

### ae config discover

Discover ambient GCP configuration from the `gcloud` CLI without modifying
any `ae` settings. Useful for auto-detecting the user's project when `ae`
has not been configured yet.

```bash
ae --json config discover
```

JSON output includes: `gcloud_found`, `gcloud_path`, `project`,
`projects` (list of accessible projects).

### ae config switch

Switch active profile.

```bash
ae config switch staging
```

## Experiments

### ae experiment create

Create a new experiment.

```bash
ae --json experiment create \
  --max-programs 100 \
  --concurrency 4 \
  --problem-file problem.md \
  --title "My Experiment"
```

Flag             | Required | Default     | Description
---------------- | -------- | ----------- | -----------
`--max-programs` | Yes      | -           | Maximum programs to generate (must be > 1)
`--concurrency`  | No       | 4           | Parallel program generation
`--problem`      | No*      | -           | Inline problem description
`--problem-file` | No*      | -           | Problem description file
`--title`        | No       | ""          | Experiment title
`--language`     | No       | "python"    | Programming language
`--models`       | No       | from config | Model spec: bare name or name=...,weight=... (repeatable). Replaces the singular `model` flag. Unset in both flag and config means the API default model.

*One of `--problem` or `--problem-file` should be provided.

JSON output includes: `name` (resource name), `nickname`, `state`, and
`config.generationSettings.models` (the resolved model(s) applied by the API).

**Does NOT accept:** `--program-file`, `--evaluator`, `--program-dir`, or
`--score`. Those belong to `experiment start` and `experiment run`.

### ae experiment start

Start an experiment with an initial program and baseline score.

```bash
ae --json experiment start brave-otter \
  --program-dir ./experiment_dir \
  --score 42.5
```

Flag            | Required | Description
--------------- | -------- | ----------------------------------
`--program-dir` | Yes      | Directory with program `.py` files
`--score`       | Yes      | Baseline score from evaluation

`--program-dir` bundles all `.py` files in the directory (excluding
`evaluator.py`, `test_*.py`, `setup.py`, and `conftest.py`) and requires
`initial_program.py`. The experiment argument can be a nickname, resource name,
or ID.

**Does NOT accept:** `--evaluator`, `--problem-file`, `--models`, or
`--max-programs`. Those belong to `experiment create`.

### ae experiment describe

Get experiment metadata and status.

```bash
ae --json experiment describe brave-otter
```

JSON output includes: `name`, `nickname`, `state`, `createTime`,
`scoredProgramCount`, `totalProgramCount`.

### ae experiment list

List all experiments.

```bash
ae --json experiment list
```

### ae experiment resume

Resume a paused experiment.

```bash
ae --json experiment resume brave-otter
```

### ae experiment run

Run the automated acquire/evaluate/submit controller loop.

```bash
ae --json experiment run brave-otter \
  --evaluator evaluator.py \
  --max-iterations 50 \
  --timeout 60 \
  --backend local \
  --dashboard brave-otter-dashboard.md
```

Flag                     | Required | Default       | Description
------------------------ | -------- | ------------- | -----------
`--evaluator`            | Yes      | -             | Path to evaluator file
`--dashboard`            | No*      | None          | Path to write a live-updating markdown dashboard (*always pass `<nickname>-dashboard.md`)
`--max-iterations`       | No       | 0 (unlimited) | Max evaluation iterations
`--timeout`              | No       | 60            | Timeout per evaluation (seconds)
`--backend`              | No       | `local`       | Eval backend (`local` is the working backend; `podman` is not implemented yet)
`--extra-evaluator-args` | No       | None          | Extra arguments passed to the evaluator script as one quoted string (e.g., `'--timeout 590'`)

### ae experiment delete

Delete an experiment and its programs.

```bash
ae --json experiment delete brave-otter
```

## Programs

### ae program evaluate

Evaluate a program locally using the evaluator script.

```bash
ae --json program evaluate \
  --program-dir ./experiment_dir \
  --evaluator evaluator.py \
  --backend local
```

Flag             | Required | Default | Description
---------------- | -------- | ------- | -----------
`--program-file` | No*      | -       | Path to a local program `.py` file
`--program-name` | No*      | -       | Resource name or nickname (fetched from API)
`--program-dir`  | No*      | -       | Directory containing program files
`--experiment`   | No       | -       | Parent experiment (required with `--program-name`)
`--evaluator`    | Yes      | -       | Path to the evaluator script
`--backend`      | No       | `local` | Eval backend (`local` is the working backend)
`--timeout`      | No       | 60      | Max evaluation time in seconds
`--work-dir`     | No       | None    | Directory for evaluation workspace (uses a temp dir if omitted)

*One of `--program-file`, `--program-name`, or `--program-dir` must be provided.

### ae program show

Get program content, state, and scores.

```bash
ae --json program show <program_name_or_nickname>
```

### ae program list

List programs in an experiment.

```bash
ae --json program list brave-otter
```

### ae program diff

Show diff between a program and its parent.

```bash
ae program diff <program_name_or_nickname>
```

## Results

### ae results best

Show top-scored programs.

```bash
ae --json results best brave-otter
```

### ae results history

Show all programs sorted by creation time.

```bash
ae --json results history brave-otter
```

## Models

See `models.md` in this references directory for the full list of available
model IDs and descriptions.

## Quick Reference: Launch Sequence

```bash
# Step 1: Create experiment (returns nickname and generationSettings.models)
ae --json experiment create \
  --max-programs 100 --problem-file problem_description.md \
  --title "My Experiment"

# Step 2: Start experiment (uploads program files + baseline)
ae --json experiment start <nickname> \
  --program-dir . --score 42.5

# Step 3: Run evaluation loop (blocking, drives the experiment)
ae --json experiment run <nickname> \
  --evaluator evaluator.py --backend local --dashboard <nickname>-dashboard.md
```

### Other commands

-   `ae --json config show && ae --json config test` — Show config and test API
-   `ae --json config discover` — Detect ambient GCP project from gcloud
-   `ae config --project=X --engine=Y` — Set configuration values
-   `ae --json program evaluate --program-dir . --evaluator E --backend local` —
    Baseline eval
-   `ae --json experiment describe <exp>` — Check experiment status
-   `ae --json experiment list` — List all experiments

