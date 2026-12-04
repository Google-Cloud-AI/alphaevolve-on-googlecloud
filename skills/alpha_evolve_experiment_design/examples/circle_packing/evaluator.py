# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Evaluator for Circle Packing in Unit Square.

CLI-compatible evaluator for use with the ae CLI.
The ae CLI invokes this as:
  python evaluator.py --output-file <path> --program-dir <path>
"""

import argparse
import contextlib
import io
import json
import logging
import math
import os
import signal
import sys
import traceback
from typing import Any, Mapping

import numpy as np

logger = logging.getLogger(__name__)

EVALUATION_METRIC = "sum_of_radii"
EVALUATION_INPUTS = {"n": 26}
# Iterative numerical optimization (e.g., multi-start Basin-Hopping + SLSQP/LP)
# requires several minutes per candidate to escape local jamming basins.
# Kept 10s below a 600s `ae experiment run --timeout 600` so the inner SIGALRM
# writes the timeout insight JSON before the outer subprocess timeout kills it.
DEFAULT_TIMEOUT_SECONDS = 590


class EvaluationTimeoutError(Exception):
  pass


def _timeout_handler(signum, frame):
  raise EvaluationTimeoutError("Evaluation timed out")


if hasattr(signal, "SIGALRM"):
  signal.signal(signal.SIGALRM, _timeout_handler)


def _solution_diagnostics(
    exec_namespace: dict[str, Any],
    cached_radii: np.ndarray | None = None,
) -> list[dict[str, str]]:
  """Extract problem-specific diagnostics from the executed program.

  These insights help the LLM understand why a solution scored the way
  it did, guiding it toward better solutions in subsequent generations.
  """
  insights = []
  try:
    n = EVALUATION_INPUTS["n"]
    radii = cached_radii
    if radii is None:
      construct = exec_namespace.get("construct_packing")
      if not callable(construct):
        return insights
      _, radii, _ = construct(n, random_seed=42)
    nonzero = radii[radii > 1e-10]
    if len(nonzero) > 0:
      lines = [
          f"circles_placed={len(nonzero)}/{n}",
          f"min_radius={np.min(nonzero):.6f}",
          f"max_radius={np.max(nonzero):.6f}",
          f"mean_radius={np.mean(nonzero):.6f}",
          f"total_area={np.sum(np.pi * radii**2):.4f} (unit square=1.0)",
      ]
    else:
      lines = [f"circles_placed=0/{n}"]
    insights.append({
        "label": "solution_stats",
        "text": ", ".join(lines),
    })
  except Exception:  # pylint: disable=broad-exception-caught
    pass  # Diagnostics are best-effort; never fail the evaluation.
  return insights


def evaluate_program(
    code: str, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
) -> dict[str, Any]:
  """Execute candidate code and return the evaluation result.

  Args:
      code: Python source code of the candidate program.
      timeout_seconds: Max seconds before the evaluation is killed.

  Returns:
      A dict with keys:
        - "score": float on success, None on failure.
        - "insights": list of {"label": str, "text": str} dicts with
          evaluation feedback (stdout, stderr, errors). These map to
          the AlphaEvolveEvaluationInsights API field and are included
          in the LLM's evolution prompt for subsequent generations.
  """
  stdout_capture = io.StringIO()
  stderr_capture = io.StringIO()

  try:
    if hasattr(signal, "alarm"):
      signal.alarm(timeout_seconds)

    exec_namespace: dict[str, Any] = {
        "np": np,
        "Any": Any,
        "Mapping": Mapping,
    }

    last_packing: dict[str, Any] = {}

    # Capture stdout/stderr from the executed program.
    with (
        contextlib.redirect_stdout(stdout_capture),
        contextlib.redirect_stderr(stderr_capture),
    ):
      exec(code, exec_namespace)  # pylint: disable=exec-used
      orig_construct = exec_namespace.get("construct_packing")
      if callable(orig_construct):

        def _tracked_construct(*args: Any, **kwargs: Any) -> Any:
          out = orig_construct(*args, **kwargs)
          if isinstance(out, tuple) and len(out) >= 2:
            last_packing["radii"] = out[1]
          return out

        exec_namespace["construct_packing"] = _tracked_construct

      eval_func = exec_namespace.get("evaluate")

      if callable(eval_func):
        result = eval_func(EVALUATION_INPUTS)
      else:
        return _failure(
            "Program missing callable 'evaluate' function",
            stdout=stdout_capture.getvalue(),
            stderr=stderr_capture.getvalue(),
        )

    if hasattr(signal, "alarm"):
      signal.alarm(0)

    stdout = stdout_capture.getvalue()
    stderr = stderr_capture.getvalue()
    raw_score = result.get(EVALUATION_METRIC)

    if (
        isinstance(raw_score, (int, float, np.number))
        and not isinstance(raw_score, (bool, np.bool_))
        and math.isfinite(float(raw_score))
    ):
      insights = []
      if stdout:
        insights.append({"label": "stdout", "text": stdout})
      if stderr:
        insights.append({"label": "stderr", "text": stderr})

      # Add problem-specific diagnostics to help the LLM understand
      # the solution quality and guide future improvements.
      insights.extend(
          _solution_diagnostics(exec_namespace, last_packing.get("radii"))
      )

      return {"score": float(raw_score), "insights": insights}

    return _failure(
        f"Metric '{EVALUATION_METRIC}' returned invalid value: {raw_score}",
        stdout=stdout,
        stderr=stderr,
    )

  except EvaluationTimeoutError:
    return _failure(
        f"Evaluation timed out after {timeout_seconds}s",
        tb=traceback.format_exc(),
        stdout=stdout_capture.getvalue(),
        stderr=stderr_capture.getvalue(),
    )
  except Exception as e:  # pylint: disable=broad-exception-caught
    return _failure(
        f"Evaluation failed: {e}",
        tb=traceback.format_exc(),
        stdout=stdout_capture.getvalue(),
        stderr=stderr_capture.getvalue(),
    )
  finally:
    if hasattr(signal, "alarm"):
      signal.alarm(0)


def _failure(
    error: str,
    tb: str | None = None,
    stdout: str = "",
    stderr: str = "",
) -> dict[str, Any]:
  """Build a failure result dict with insights."""
  insights = [{"label": "error", "text": error}]
  if tb:
    insights.append({"label": "traceback", "text": tb})
  if stdout:
    insights.append({"label": "stdout", "text": stdout})
  if stderr:
    insights.append({"label": "stderr", "text": stderr})
  return {"score": None, "insights": insights}


def main():
  """CLI entry point. Called by the ae CLI.

  The ae CLI invokes this as:
    python evaluator.py --output-file <path> --program-dir <path> [...]
  """
  parser = argparse.ArgumentParser()
  parser.add_argument("--output-file", required=True)
  source_group = parser.add_mutually_exclusive_group(required=True)
  source_group.add_argument(
      "--program-dir",
      help="Directory containing initial_program.py to evaluate.",
  )
  source_group.add_argument(
      "--input-program-file",
      action="append",
      help="Path to a program file to evaluate (legacy fallback).",
  )
  parser.add_argument(
      "--timeout",
      type=int,
      default=DEFAULT_TIMEOUT_SECONDS,
      help=(
          "Max seconds before the evaluation is killed (can be passed via "
          "--extra-evaluator-args; keep slightly below ae --timeout)."
      ),
  )
  args = parser.parse_args()

  if args.program_dir:
    sys.path.insert(0, args.program_dir)
    program_path = os.path.join(args.program_dir, "initial_program.py")
  else:
    program_path = args.input_program_file[0]

  with open(program_path) as f:
    code = f.read()

  result = evaluate_program(code, timeout_seconds=args.timeout)

  with open(args.output_file, "w") as f:
    json.dump(result, f)


if __name__ == "__main__":
  main()
