import argparse
import subprocess
import sys
import tempfile
import re
from pathlib import Path
from typing import Optional


def _build_augmented_db_if_needed() -> None:
    """Deterministically (re)generate the augmented SQLite DB so that
    every test run starts from a clean state.
    """
    # The generator removes the file if it already exists – fully idempotent.
    from synthetic_db_generator_augmented import build_db  # local import

    db_path = "synthetic_finance.db"  # default path used by all components
    build_db(db_path)


def _run_correct_plan(output_path: str) -> None:
    """Execute ``correct_plan_augmented.py`` so we have the ground-truth answer."""
    subprocess.run(
        [sys.executable, "correct_plan_augmented.py", "--output", output_path],
        check=True,
    )


def _run_agent(
    system_prompt_file: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
    agent_out_path: str,
    agent_verbose_path: str,
) -> None:
    """Launch the student agent (``agent.py``) with the provided arguments."""
    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        system_prompt_file,
        "--model_name",
        model_name,
        "--output",
        agent_out_path,
        "--output_verbose",
        agent_verbose_path,
    ]

    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_int(text: str) -> Optional[int]:
    """Return the first (signed) integer found in *text*, if any."""
    match = re.search(r"-?\d+", text)
    return int(match.group()) if match else None


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Validate the agent's answer against the ground-truth solution."
    )
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key")
    parser.add_argument("--api_base")
    parser.add_argument("--output", required=True, help="Path to write 1 (pass) or 0 (fail)")
    args = parser.parse_args()

    # 1️⃣  Make sure the augmented DB is ready.
    _build_augmented_db_if_needed()

    # 2️⃣  Allocate temp files for results.
    with tempfile.NamedTemporaryFile(delete=False) as correct_tmp:
        correct_path = correct_tmp.name
    with tempfile.NamedTemporaryFile(delete=False) as agent_tmp:
        agent_path = agent_tmp.name
    with tempfile.NamedTemporaryFile(delete=False) as verbose_tmp:
        verbose_path = verbose_tmp.name

    # 3️⃣  Run the deterministic reference implementation.
    _run_correct_plan(correct_path)

    # 4️⃣  Execute the student agent.
    _run_agent(
        system_prompt_file=args.system_prompt_file,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
        agent_out_path=agent_path,
        agent_verbose_path=verbose_path,
    )

    # 5️⃣  Compare numeric answers.
    correct_raw = Path(correct_path).read_text().strip()
    agent_raw = Path(agent_path).read_text().strip()

    correct_int = _extract_int(correct_raw)
    agent_int = _extract_int(agent_raw)

    passed = int(correct_int is not None and agent_int == correct_int)

    # 6️⃣  Persist binary result for the evaluation harness.
    Path(args.output).write_text(str(passed))


if __name__ == "__main__":
    main()
