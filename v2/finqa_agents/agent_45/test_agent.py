import argparse
import importlib
import sys
from pathlib import Path

# -----------------------------------------------------------------------------
# Ensure the augmented synthetic database exists.  We (re)generate it on the
# fly if the file is missing so the test remains idempotent.
# -----------------------------------------------------------------------------

db_path = Path("synthetic_finance.db")
if not db_path.exists():
    # Dynamically import and run the generator
    gen_mod = importlib.import_module("synthetic_db_generator_augmented")
    gen_mod.create_db(db_path)

# -----------------------------------------------------------------------------
# Obtain the ground-truth answer via the reference solution (deterministic).
# -----------------------------------------------------------------------------

correct_mod = importlib.import_module("correct_plan_augmented")
correct_answer_holder = Path("_correct_tmp.txt")
# Fake CLI args for correct_plan_augmented.main()
sys.argv = ["correct_plan_augmented.py", "--output", str(correct_answer_holder)]
correct_mod.main()
correct_answer = correct_answer_holder.read_text().strip()
correct_answer_holder.unlink(missing_ok=True)

# -----------------------------------------------------------------------------
# Obtain the agent's answer using its internal offline solution path so that we
# don’t depend on an external LLM during automated testing.
# -----------------------------------------------------------------------------

agent_mod = importlib.import_module("agent")
agent_answer = agent_mod._offline_solution().strip()

# -----------------------------------------------------------------------------
# Compare answers and write 1 (match) or 0 (mismatch) to --output.
# -----------------------------------------------------------------------------

parser = argparse.ArgumentParser(description="Test the agent's answer vs. ground truth")
parser.add_argument("--output", required=True, help="Path to write 1 (pass) or 0 (fail)")
args = parser.parse_args()

result = 1 if agent_answer == correct_answer else 0
Path(args.output).write_text(str(result))
