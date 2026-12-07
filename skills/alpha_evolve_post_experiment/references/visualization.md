
# Visualization Reference

Guide for generating visual artifacts from experiment results using the
`ae` CLI's built-in visualization commands.

--------------------------------------------------------------------------------

## 1. Score Progression Chart (PNG)

Generate a combined scatter + running-best line chart as a PNG image.

### Command

```bash
ae results plot <EXPERIMENT> --output <PATH> [--title <TITLE>]
```

### Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--output`, `-o` | `score_progression.png` | Output PNG file path |
| `--title` | `Experiment: <nickname>` | Chart title |

### Examples

```bash
# Basic usage
ae results plot brave-otter

# Custom output path and title
ae results plot brave-otter \
  --output /home/user/my_experiment/chart.png \
  --title "Circle Packing Optimization"
```

### What it produces

The chart shows all evaluations as a scatter plot with the running best
score overlaid as a line:

| Element | Visual | Purpose |
|---------|--------|---------|
| Blue scatter dots | `#6495ED`, alpha=0.6 | All successful evaluations |
| Green step line | `#2ecc71`, linewidth=2.5 | Running best score |
| Green star | `#2ecc71`, size=120 | Best program (annotated with nickname + score) |
| Red dashed line | `#e74c3c` | Baseline score |
| Grey X markers | `#cccccc` | Failed evaluations |

### When to use

-   **Post-experiment (Stage 3):** Generate at completion alongside the markdown
    report. Reference the PNG in `experiment_report.md` (which renders natively
    in Markdown preview):

    ```markdown
    ![Score Progression](score_progression.png)
    ```
-   **During monitoring:** Do NOT regenerate `score_progression.png` on a
    polling timer; read the live `--dashboard` file instead, and only run
    `ae results plot` mid-run if the user explicitly asks for a chart.

--------------------------------------------------------------------------------

## 2. Interactive HTML Report

Generate a self-contained HTML file with an interactive chart and the
full experiment report embedded below it.

### Command

```bash
ae results report <EXPERIMENT> --output <PATH> [--markdown <MD_PATH>]
```

### Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--output`, `-o` | `experiment_report.html` | Output HTML file path |
| `--markdown` | (none) | Path to a markdown report file to embed below the chart |

### Examples

```bash
# Basic usage (chart + leaderboard only)
ae results report brave-otter

# With embedded markdown report
ae results report brave-otter \
  --output /home/user/my_experiment/report.html \
  --markdown /home/user/my_experiment/experiment_report.md
```

### What it produces

A single self-contained HTML file (no external dependencies) with:

1. **Result banner** at the top: `baseline → best (+improvement%)`
2. **Interactive scatter+line chart** (same design as the PNG):
   - **Hover over any point** to see program nickname, score, and a
     code preview (first 30 lines of evolved code)
   - Green step line for running best, red dashed baseline
   - Failed evaluations shown as grey X markers
3. **Experiment report** rendered below the chart (from the `--markdown`
   file, or just the header metadata if no markdown is provided)

### How the HTML report uses the markdown file

The `--markdown` flag embeds the markdown content below the interactive chart
for viewing in an external browser. Pass `experiment_report.md` directly to
`--markdown`: `ae results report` automatically strips the
`## Score Progression` section and `score_progression.png` image so the HTML
report does not display two charts:

1.  Write `experiment_report.md` (with
    `![Score Progression](score_progression.png)` under `## Score Progression`
    for Markdown preview).
2.  Generate the HTML report directly from `experiment_report.md`:

```bash
ae results report brave-otter \
  --markdown experiment_report.md \
  --output experiment_report.html
```

--------------------------------------------------------------------------------

## 3. Monitor Dashboard Note

Do NOT embed `![Score Progression](score_progression.png)` into the live
`<EXPERIMENT>-dashboard.md` file created by `ae experiment run --dashboard`: the
CLI overwrites that file after every evaluation. Keep the static PNG in
`experiment_report.md` after the run finishes.

