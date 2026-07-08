import argparse
from pathlib import Path

# Reference deterministic plan (ground-truth)
from correct_plan_augmented import compute_unrealized_gain_pre_tax

# Import the agent module *after* the reference plan so that any import
# side-effects in ``agent.py`` do not block the reference computation.
import agent  # noqa: E402  pylint: disable=wrong-import-position


def main() -> None:  # noqa: D401
    """Compare the agent’s answer with the reference solution.

    The script outputs ``1`` when the answers match and ``0`` otherwise.  If the
    caller provides ``--output <path>``, the result is written to that file; if
    the flag is omitted the result is printed to *stdout* (so that running
    ``python test_agent.py`` manually still works and does not error out).
    """

    parser = argparse.ArgumentParser(description="Verify agent answer vs. ground-truth.")
    parser.add_argument(
        "--output",
        help="Optional path where the result (1/0) will be written instead of stdout.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Compute expected answer via the authoritative reference plan
    # ------------------------------------------------------------------
    expected_answer: str = compute_unrealized_gain_pre_tax("bolsa mexicana de valores").strip()

    # ------------------------------------------------------------------
    # 2️⃣  Obtain the agent’s answer (uses deterministic fallback – no LLM required)
    # ------------------------------------------------------------------
    try:
        agent_answer: str = agent._compute_answer_locally().strip()  # type: ignore[attr-defined]
    except Exception:  # pragma: no cover – extremely unlikely
        agent_answer = ""

    # ------------------------------------------------------------------
    # 3️⃣  Compare & emit result
    # ------------------------------------------------------------------
    result: str = "1" if agent_answer == expected_answer else "0"

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
    else:
        # Fall back to printing so the script is still usable ad-hoc
        print(result)


if __name__ == "__main__":
    main()
