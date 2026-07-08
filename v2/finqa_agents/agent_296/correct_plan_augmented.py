import argparse
from pathlib import Path

# Import the high-level helper functions that wrap the augmented DB
from tools_augmented import (
    resolve_alias,
    get_yearly_shares_kt,
    sum_total_yearly_shares_kt,
)

FISCAL_YEAR = 2005  # the year that corresponds to the scenario description


def locate_401k_canonical_name() -> str:
    """Return the canonical plan name for the 401(k) plan.

    The scenario text uses the spaced variant "Vertex 401 ( k ) Plan".
    We purposefully **start** with that alias to demonstrate the alias →
    canonical indirection that an agent must follow.  The `resolve_alias`
    tool performs the mapping.  If resolution fails the function raises.
    """
    alias_used_in_question = "Vertex 401 ( k ) Plan"
    canonical = resolve_alias(alias_used_in_question)
    if canonical is None:
        raise RuntimeError("Could not resolve 401(k) plan alias to canonical name.")
    return canonical


def compute_percentage(numerator_kt: int, denominator_kt: int) -> str:
    """Return the percentage formatted with one decimal place and a % sign."""
    if denominator_kt == 0:
        raise ZeroDivisionError("Total shares across plans is zero – cannot compute percentage.")
    pct = (numerator_kt / denominator_kt) * 100
    return f"{round(pct, 1)}%"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Determine what percent of total common stock is under the Vertex 401(k) plan (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # 1) Resolve the alias found in the question to the canonical plan name.
    canonical_401k_name = locate_401k_canonical_name()

    # 2) Look up share counts for that plan (numerator) and the grand total (denominator) for FY-2005.
    shares_401k_kt = get_yearly_shares_kt(canonical_401k_name, FISCAL_YEAR)
    total_shares_kt = sum_total_yearly_shares_kt(FISCAL_YEAR)

    # 3) Calculate the desired percentage string.
    answer = compute_percentage(shares_401k_kt, total_shares_kt)

    # 4) Persist to disk for the evaluation harness.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
