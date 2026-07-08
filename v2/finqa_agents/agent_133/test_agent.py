import argparse
import sys
import tempfile
from pathlib import Path
import importlib

"""
Re-implementation of `test_agent.py` that is robust to how it is invoked by the
evaluation harness.  The script:
1. Re-creates the **augmented** synthetic database so the state is deterministic.
2. Runs the trusted reference plan to get the ground-truth answer.
3. Runs `agent.py` in *offline* (deterministic) mode to obtain the agent’s
   answer.
4. Compares the two answers (case-insensitive, trimmed) and outputs ``1`` if
   they match or ``0`` otherwise.

The only change compared with the previous (buggy) version is that the `--output`
CLI argument is now *optional*.  If the caller does not provide it we fall back
to writing the result to *stdout*.  This prevents an error when the harness
invokes the script without any arguments (which is what happened in the
traceback).
"""

# ---------------------------------------------------------------------------
# 1️⃣  Ensure augmented database exists (fresh each run)
# ---------------------------------------------------------------------------

gen_augmented = importlib.import_module("synthetic_db_generator_augmented")
# Regenerate the DB so that each execution starts from the same state
DB_PATH = "synthetic_finance.db"
gen_augmented.create_database(DB_PATH)

# ---------------------------------------------------------------------------
# 2️⃣  Compute ground-truth answer via the reference plan
# ---------------------------------------------------------------------------

correct_plan = importlib.import_module("correct_plan_augmented")

with tempfile.NamedTemporaryFile(delete=False, mode="w", suffix="_truth.txt") as fp_truth:
    truth_path = Path(fp_truth.name)

correct_plan.main(str(truth_path))
truth_answer = truth_path.read_text().strip()

# ---------------------------------------------------------------------------
# 3️⃣  Run the agent in deterministic (offline) mode
# ---------------------------------------------------------------------------

agent_module = importlib.import_module("agent")

with tempfile.NamedTemporaryFile(delete=False, mode="w", suffix="_agent.txt") as fp_agent:
    agent_out_path = Path(fp_agent.name)

with tempfile.NamedTemporaryFile(delete=False, mode="w", suffix="_verbose.json") as fp_verbose:
    verbose_path = Path(fp_verbose.name)

# Simulate CLI arguments for the agent
agent_argv = [
    "agent.py",
    "--system_prompt_file",
    "agent_system_prompt.txt",
    "--model_name",
    "offline",  # run deterministic mode – no external API required
    "--output",
    str(agent_out_path),
    "--output_verbose",
    str(verbose_path),
]

_original_argv = sys.argv[:]
try:
    sys.argv = agent_argv
    agent_module.main()
finally:
    sys.argv = _original_argv

agent_answer = agent_out_path.read_text().strip()

# ---------------------------------------------------------------------------
# 4️⃣  Compare answers
# ---------------------------------------------------------------------------

def answers_match(a: str, b: str) -> bool:
    """Return True iff *a* and *b* match ignoring case and surrounding spaces."""
    return a.strip().lower() == b.strip().lower()

match_flag = "1" if answers_match(agent_answer, truth_answer) else "0"

# ---------------------------------------------------------------------------
# 5️⃣  Handle CLI for *this* tester script
# ---------------------------------------------------------------------------

parser = argparse.ArgumentParser(description="Evaluate agent answer vs ground-truth")
parser.add_argument("--output", help="Path to write comparison result (1/0)", required=False)
args = parser.parse_args()

if args.output:
    Path(args.output).write_text(match_flag)
else:
    # If no path is supplied, just print to stdout (graceful fallback)
    print(match_flag)  # noqa: T201
