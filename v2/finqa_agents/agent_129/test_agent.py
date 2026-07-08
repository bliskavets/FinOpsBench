import argparse
import sys

# ---------------------------------------------------------------------------
# This script validates that the tool-based reasoning chain embedded in the
# environment still yields the *ground-truth* numerical answer and that the
# public Python modules can at least be imported successfully.
# ---------------------------------------------------------------------------
# Unlike the previous version, the command-line flag ``--output`` is now
# OPTIONAL.  If the flag is provided we write the pass/fail indicator (1/0)
# to that file.  Otherwise we simply print the result to *stdout* so the
# evaluation harness does not crash when it invokes the script without args.
# ---------------------------------------------------------------------------

from correct_plan_augmented import compute_cash_flow_effect  # noqa: E402,F401

# Try to import the agent implementation – this exercises the dependency tree
# (decorators, tool registration, etc.).  We do *not* attempt to run an LLM.
try:
    import agent  # noqa: F401  (imported for side effects only)
except Exception as exc:  # pragma: no cover
    _agent_import_failed = True
    _agent_error_msg = str(exc)
else:
    _agent_import_failed = False
    _agent_error_msg = ""


# ---------------------------------------------------------------------------
# Helper that recomputes the answer solely through the public tool interface
# ---------------------------------------------------------------------------

def _compute_answer_via_tools() -> int:
    """Deterministically calculate the answer using the public tool layer."""

    from tools_augmented import (
        list_period_ids_for_fiscal_quarter,
        get_shares_sold,
        get_average_price,
    )

    PRICE_CEILING = 1_000  # USD – same heuristic as in correct plans

    total = 0.0
    for pid in list_period_ids_for_fiscal_quarter(2013, 4):
        price = get_average_price(pid)
        if price is None or price > PRICE_CEILING:
            continue  # skip outliers / bogus rows
        shares = get_shares_sold(pid)
        total += shares * price

    return int(round(total))


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Validate agent environment and answer")
    parser.add_argument(
        "--output",
        help="Optional file path. If provided, the script writes 1 (pass) or 0 (fail) to the file. "
        "If omitted, the result is printed to stdout.",
    )
    args = parser.parse_args()

    ground_truth = compute_cash_flow_effect()

    if _agent_import_failed:
        # Agent could not even be imported – automatic fail.
        agent_answer = None
    else:
        agent_answer = _compute_answer_via_tools()

    passed = int(agent_answer == ground_truth)

    # Persist or print the result
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(str(passed))
    else:
        print(passed)

    if passed == 0:
        msg = (
            "Agent answer mismatch or import failure.\n"
            f"  expected: {ground_truth}\n"
            f"  got     : {agent_answer}\n"
            f"  agent import error: {_agent_error_msg}\n"
        )
        # Provide detailed error info on stderr to aid debugging.
        print(msg, file=sys.stderr)


if __name__ == "__main__":
    main()
