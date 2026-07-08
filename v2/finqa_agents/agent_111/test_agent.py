import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Ensure the (augmented) SQLite DB exists first
# ---------------------------------------------------------------------------
try:
    import synthetic_db_generator_augmented as db_gen
except ImportError as exc:
    sys.stderr.write("Unable to import synthetic_db_generator_augmented.py – "
                     "did you generate it?\n")
    raise

db_path = Path("synthetic_finance.db")
if not db_path.exists():
    db_gen.main(str(db_path))

# ---------------------------------------------------------------------------
# Import the ground-truth plan (authoritative answer)
# ---------------------------------------------------------------------------
try:
    import correct_plan_augmented as correct_plan
except ImportError:
    sys.stderr.write("Unable to import correct_plan_augmented.py.\n")
    raise

# ---------------------------------------------------------------------------
# Import the agent **as a module** (so that we can call build_agent())
# ---------------------------------------------------------------------------
try:
    import agent as agent_module
except Exception as exc:
    # If the agent cannot even be imported, we will mark the run as failure
    sys.stderr.write(f"Failed to import agent.py: {exc}\n")
    agent_module = None

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def run_correct_solution() -> str:
    """Execute the reference plan and return its answer as a stripped string."""
    with tempfile.NamedTemporaryFile(mode="r", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        correct_plan.main(tmp_path)
        answer = Path(tmp_path).read_text().strip()
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    return answer


def run_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Instantiate & run the agent; return only its final answer string."""
    if agent_module is None:
        return ""

    # Build agent object in-process
    agent = agent_module.build_agent(model_name=model_name, api_key=api_key, api_base=api_base)

    # Read system prompt
    system_prompt = Path("agent_system_prompt.txt").read_text()

    # Execute the agent
    try:
        result = agent.run(system_prompt)
    except Exception as exc:  # pragma: no cover
        sys.stderr.write(f"Agent runtime exception: {exc}\n")
        return ""

    # The smolagents result exposes `.output`; fall back to str(result)
    return str(getattr(result, "output", result)).strip()

# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer with the ground-truth answer from the correct plan.")
    parser.add_argument(
        "--output",
        default="evaluation_result.txt",  # <-- default so script can run without explicit flag
        help="File where '1' (pass) or '0' (fail) will be written. Default: evaluation_result.txt",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier to use for the agent")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key (if needed)")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Reference answer
    reference_answer = run_correct_solution()

    # 2️⃣  Agent answer
    agent_answer = run_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Normalise & compare (numeric tolerance 0.1 if formats differ)
    def normalise(s: str) -> str:
        return s.strip()

    passed: bool
    if normalise(agent_answer) == normalise(reference_answer):
        passed = True
    else:
        try:
            ref_val = float(reference_answer.replace("%", "").strip())
            cand_val = float(agent_answer.replace("%", "").strip())
            passed = abs(ref_val - cand_val) < 0.1
        except Exception:
            passed = False

    Path(args.output).write_text("1" if passed else "0")


if __name__ == "__main__":
    main()
