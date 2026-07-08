import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# Helper utilities                                                            #
###############################################################################

def _run_python_module(module_path: Path, args_list):
    """Run *module_path* as a separate Python process passing *args_list*.

    Parameters
    ----------
    module_path : Path
        Path to the ``.py`` file that should be executed.
    args_list : list[str]
        Extra command-line arguments passed to that script.

    Returns
    -------
    subprocess.CompletedProcess
        The result object produced by :pyfunc:`subprocess.run`.
    """
    cmd = [sys.executable, str(module_path)] + list(args_list)
    completed = subprocess.run(cmd, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(
            f"Execution of {module_path.name} failed.\n"
            f"STDOUT:\n{completed.stdout}\nSTDERR:\n{completed.stderr}"
        )
    return completed

###############################################################################
# Main testing routine                                                        #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Test the QA agent against the reference implementation"
    )
    # ``--output`` is optional; if omitted we print to STDOUT so that the script
    # can also be invoked interactively without extra parameters.
    parser.add_argument(
        "--output",
        default=None,
        help="File where the exit flag (1 = pass, 0 = fail) will be written.  If not provided, result is printed.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    # 1️⃣  (Re)generate the augmented synthetic database – deterministic process.
    db_gen = root / "synthetic_db_generator_augmented.py"
    _run_python_module(db_gen, [])  # default path is fine

    # 2️⃣  Obtain the *reference* answer via the gold-standard plan.
    with tempfile.NamedTemporaryFile(delete=False) as fp_gold:
        gold_plan = root / "correct_plan_augmented.py"
        _run_python_module(gold_plan, ["--output", fp_gold.name])
        correct_answer = Path(fp_gold.name).read_text(encoding="utf-8").strip()

    # 3️⃣  Run the agent implementation under test.
    with tempfile.NamedTemporaryFile(delete=False) as fp_agent, tempfile.NamedTemporaryFile(delete=False) as fp_verbose:
        agent_script = root / "agent.py"
        system_prompt = root / "agent_system_prompt.txt"
        _run_python_module(
            agent_script,
            [
                "--system_prompt_file",
                str(system_prompt),
                "--model_name",
                "local-stub",  # our agent supports a deterministic stub
                "--output",
                fp_agent.name,
                "--output_verbose",
                fp_verbose.name,
            ],
        )
        agent_answer = Path(fp_agent.name).read_text(encoding="utf-8").strip()

    # 4️⃣  Compare answers allowing for tiny floating-point differences.
    try:
        success = abs(float(agent_answer) - float(correct_answer)) < 1e-6
    except ValueError:
        # Non-numeric output – automatic failure.
        success = False

    # 5️⃣  Persist (or print) the result.
    if args.output:
        Path(args.output).write_text("1" if success else "0")
    else:
        print("1" if success else "0")


if __name__ == "__main__":
    main()
