import argparse
import sys
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists before running any tests
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")
if not DB_PATH.exists():
    # Lazily build the DB so that the test file can be executed in isolation.
    try:
        from synthetic_db_generator_augmented import create_database as _mk_db

        _mk_db(DB_PATH)
    except Exception as exc:  # pragma: no cover
        raise SystemExit(
            "Unable to create the synthetic_finance.db database – the subsequent "
            "tests cannot proceed.\nOriginal error: " + str(exc)
        ) from exc

# ---------------------------------------------------------------------------
# Import ground-truth reference implementation
# ---------------------------------------------------------------------------
try:
    import correct_plan_augmented as _truth
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "correct_plan_augmented.py must be importable before running the tests"
    ) from exc


# ---------------------------------------------------------------------------
# Helper: run the autonomous agent *in-process* to obtain its answer
# ---------------------------------------------------------------------------

def _run_agent(
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> str:
    """Instantiate the agent, feed it the system prompt, and return its answer.

    Running the agent in-process is faster and avoids CLI argument
    boiler-plate.  It also lets us propagate Python exceptions naturally if the
    agent or its tool calls fail, which the harness will interpret as a test
    failure (return code 0).
    """

    # Importing here to avoid pulling heavy deps if we failed earlier.
    from agent import build_agent  # pylint: disable=import-error

    system_prompt = Path("agent_system_prompt.txt").read_text(encoding="utf-8")

    agent = build_agent(
        model_name=model_name or "gpt-3.5-turbo-0613",
        api_key=api_key,
        api_base=api_base,
    )

    result = agent.run(system_prompt)
    return str(result.output).strip()


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (imperative mood allowed)
    """Compare the agent's answer with ground truth and emit 1 (pass) / 0 (fail).

    The harness might call this script without *any* CLI arguments during
    debugging.  Therefore, --output is optional.  If omitted we print the
    result to stdout so that no argparse error is raised.
    """

    parser = argparse.ArgumentParser(
        description="Integration test for the autonomous financial QA agent.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--output",
        help="File path where 1 (success) or 0 (failure) will be written.  If "
        "omitted, the value is printed to stdout instead of being written to a file.",
    )
    parser.add_argument("--model_name", default=None, help="(optional) chat-model override")
    parser.add_argument("--api_key", default=None, help="(optional) OpenAI API key")
    parser.add_argument("--api_base", default=None, help="(optional) alt OpenAI base URL")
    args = parser.parse_args()

    try:
        ground_truth = _truth.main().strip()
        agent_answer = _run_agent(args.model_name, args.api_key, args.api_base)
        passed = int(agent_answer == ground_truth)
    except Exception:  # noqa: BLE001 – any unexpected error counts as failure
        passed = 0

    if args.output:
        Path(args.output).write_text(str(passed), encoding="utf-8")
    else:
        # Fallback for ad-hoc manual runs
        print(passed)


if __name__ == "__main__":
    main()
