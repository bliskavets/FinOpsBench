import argparse
import sys
import tempfile
from pathlib import Path
import runpy

# ---------------------------------------------------------------------------
# Helper to invoke a module's CLI main() programmatically
# ---------------------------------------------------------------------------

def _run_module_main(module_name: str, argv: list):
    """Run *module_name* as if it was executed from the command line.

    The target module must guard its entry-point via ``if __name__ == "__main__":``.
    We temporarily patch ``sys.argv`` so that ``argparse`` inside the target
    module sees the expected command-line arguments.
    """
    orig_argv = sys.argv.copy()
    try:
        sys.argv = [module_name] + argv
        runpy.run_module(module_name, run_name="__main__")
    finally:
        sys.argv = orig_argv


# ---------------------------------------------------------------------------
# Main test routine
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Regression test for the financial agent")
    parser.add_argument("--output", required=True, help="File where 1/0 test result is written")
    # Additional CLI flags are accepted but ignored because the agent is run in OFFLINE
    # deterministic mode for repeatability.
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt")
    args, _ = parser.parse_known_args()

    base_dir = Path(__file__).parent.resolve()

    # ---------------------------------------------------------------------
    # 1. Compute the expected answer via the reference plan
    # ---------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False, mode="w", encoding="utf-8") as tmp_expected:
        tmp_expected_path = Path(tmp_expected.name)

    _run_module_main(
        "correct_plan_augmented",
        ["--output", str(tmp_expected_path)],
    )
    expected_answer = tmp_expected_path.read_text(encoding="utf-8").strip()

    # ---------------------------------------------------------------------
    # 2. Run the agent in deterministic OFFLINE mode
    # ---------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False, mode="w", encoding="utf-8") as tmp_agent:
        tmp_agent_path = Path(tmp_agent.name)
    with tempfile.NamedTemporaryFile(delete=False, mode="w", encoding="utf-8") as tmp_verbose:
        tmp_verbose_path = Path(tmp_verbose.name)

    _run_module_main(
        "agent",
        [
            "--system_prompt_file",
            str(base_dir / args.system_prompt_file),
            "--model_name",
            "offline",  # Ensures deterministic execution
            "--output",
            str(tmp_agent_path),
            "--output_verbose",
            str(tmp_verbose_path),
        ],
    )
    agent_answer = tmp_agent_path.read_text(encoding="utf-8").strip()

    # ---------------------------------------------------------------------
    # 3. Compare answers
    # ---------------------------------------------------------------------
    passed = int(agent_answer == expected_answer)

    Path(args.output).write_text(str(passed), encoding="utf-8")


if __name__ == "__main__":
    main()
