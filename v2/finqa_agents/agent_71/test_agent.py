import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Helper – normalise answers for robust comparison                           |
# ---------------------------------------------------------------------------

def _normalise_answer(ans: str) -> str:
    """Return *ans* stripped of whitespace and lower-cased so that minor
    formatting differences (extra spaces, line breaks) do not cause a
    mismatch.  Currency symbols and punctuation are kept because they are
    meaningful in this context.
    """

    return "".join(ans.lower().split())


# ---------------------------------------------------------------------------
# Main                                                                       |
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative summary style
    """Launch the **agent**, obtain its answer and compare to the ground truth.

    The script writes ``1`` (success) or ``0`` (failure) to the file provided
    via ``--output``.  Additional CLI flags let the caller forward model
    details to the underlying *agent.py* script; these are optional so that
    the test harness can choose sensible defaults or environment variables.
    """

    parser = argparse.ArgumentParser(
        description="Test the tool-using agent against the reference answer."
    )
    parser.add_argument(
        "--output",
        default="test_result.txt",  # make optional so running without args won’t crash
        help="Path to write 1 (pass) or 0 (fail)",
    )
    # Optional passthroughs for the real LLM
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the agent")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args, unknown = parser.parse_known_args()  # ignore any extraneous flags

    project_root = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Ensure that the *augmented* database exists (regenerate if not)
    # ------------------------------------------------------------------
    db_file = project_root / "synthetic_finance.db"
    if not db_file.exists():
        subprocess.run(
            [sys.executable, str(project_root / "synthetic_db_generator_augmented.py"), "--output", str(db_file)],
            check=True,
        )

    # ------------------------------------------------------------------
    # 2️⃣  Compute the REFERENCE / ground-truth answer via the deterministic
    #     plan that does *not* rely on an LLM.
    # ------------------------------------------------------------------
    from correct_plan_augmented import compute_non_intangible_portion  # late import keeps startup light

    correct_answer_float = compute_non_intangible_portion("Star Pizza")
    correct_answer = f"$ {correct_answer_float:.1f} million"

    # ------------------------------------------------------------------
    # 3️⃣  Invoke the *agent* and capture its answer into a temporary file.
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        agent_answer_file = tmp_dir / "agent_answer.txt"
        agent_verbose_file = tmp_dir / "agent_verbose.json"

        cmd = [
            sys.executable,
            str(project_root / "agent.py"),
            "--system_prompt_file",
            str(project_root / "agent_system_prompt.txt"),
            "--output",
            str(agent_answer_file),
            "--output_verbose",
            str(agent_verbose_file),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            cmd.extend(["--api_base", args.api_base])

        try:
            subprocess.run(cmd, check=True)
            predicted_answer: Optional[str]
            if agent_answer_file.exists():
                predicted_answer = agent_answer_file.read_text(encoding="utf-8").strip()
            else:
                predicted_answer = None
        except subprocess.CalledProcessError:
            predicted_answer = None  # treat any runtime failure as an incorrect answer

    # ------------------------------------------------------------------
    # 4️⃣  Compare the agent’s answer with the ground truth               |
    # ------------------------------------------------------------------
    success = (
        predicted_answer is not None
        and _normalise_answer(predicted_answer) == _normalise_answer(correct_answer)
    )

    # ------------------------------------------------------------------
    # 5️⃣  Emit the binary result                                         |
    # ------------------------------------------------------------------
    Path(args.output).write_text("1" if success else "0", encoding="utf-8")


if __name__ == "__main__":
    main()
