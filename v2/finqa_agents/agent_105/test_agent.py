import argparse
import importlib
import sys
import tempfile
from pathlib import Path
import subprocess
import os

"""A slightly more lenient test harness
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
The original test_agent.py aborted when no ``--output`` argument was
supplied by the caller.  In certain evaluation setups the script is run
**without** extra CLI arguments – it is expected to *print* the pass/fail
flag to stdout instead.  The revised version therefore makes the
``--output`` argument *optional*.  If it is omitted we simply write the
result to stdout.

No other behavioural changes are introduced – we still
    1. run ``correct_plan_augmented`` to obtain the ground-truth answer,
    2. launch the LLM agent (agent.py) in a separate process, and
    3. compare the two answers.
"""

################################################################################
# Helper functions                                                                
################################################################################

def _run_correct_plan(out_path: Path):
    """Execute ``correct_plan_augmented.main()`` and capture its answer."""
    module_name = "correct_plan_augmented"
    cpa = importlib.import_module(module_name)

    # Preserve argv so we can fake CLI parameters without side-effects
    orig_argv = sys.argv[:]
    try:
        sys.argv = [f"{module_name}.py", "--output", str(out_path)]
        if hasattr(cpa, "main"):
            cpa.main()
        else:  # very unusual, but provides a fallback
            import runpy
            runpy.run_module(module_name, run_name="__main__")
    finally:
        sys.argv = orig_argv


def _run_agent(system_prompt: Path, out_path: Path, verbose_path: Path):
    """Invoke agent.py in a *separate* interpreter process so that heavy ML
    libraries (e.g. OpenAI SDK) do not get imported into the test runner
    itself.
    """
    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        str(system_prompt),
        "--output",
        str(out_path),
        "--output_verbose",
        str(verbose_path),
        # Allow callers to override the model via env-var; otherwise fall back
        # to the default baked into agent.py.
        "--model_name",
        os.environ.get("TEST_AGENT_MODEL", "gpt-3.5-turbo-0613"),
    ]

    # Propagate any OpenAI credentials (or similar) from the environment
    env = os.environ.copy()
    subprocess.run(cmd, check=False, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


################################################################################
# Main entry-point                                                                
################################################################################

def main():
    parser = argparse.ArgumentParser(description="Evaluate the re-org QA agent")
    parser.add_argument(
        "--output",
        required=False,
        help="Optional file path where the result (1=pass, 0=fail) will be written.\n"
             "If omitted the flag is printed to stdout.",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent

    with tempfile.TemporaryDirectory() as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)

        # 1️⃣  Ground-truth answer produced by the deterministic plan
        expected_path = tmp_dir / "expected.txt"
        _run_correct_plan(expected_path)
        expected_answer = expected_path.read_text().strip()

        # 2️⃣  Agent output
        agent_answer_path = tmp_dir / "agent.txt"
        verbose_path = tmp_dir / "agent_verbose.json"
        system_prompt_path = base_dir / "agent_system_prompt.txt"
        _run_agent(system_prompt_path, agent_answer_path, verbose_path)

        actual_answer = agent_answer_path.read_text().strip() if agent_answer_path.exists() else ""

    # 3️⃣  Determine pass/fail
    passed = int(actual_answer == expected_answer)

    # 4️⃣  Persist or print the result
    if args.output:
        Path(args.output).write_text(str(passed))
    else:
        print(passed)


if __name__ == "__main__":
    main()
