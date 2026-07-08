import argparse

# High-level wrappers around the augmented DB
from tools_augmented import (
    find_metric_id_by_alias,
    get_metric_value,
)

# ---------------------------------------------------------------------------
# Canonical aliases we are going to use inside the deterministic solution
# ---------------------------------------------------------------------------
ALIAS_BASEL_I = "basel i tier1 common capital"
ALIAS_BASEL_III = (
    "estimated basel iii transitional tier1 common capital with 2014 phase-ins"
)


def solve(year: int = 2013) -> str:
    """Determine whether Basel I Tier 1 common capital (without phase-ins) is
    greater than the *estimated* Basel III transitional Tier 1 common capital
    (with 2014 phase-ins) for the specified *year*.

    The logic intentionally follows several hops using the augmented tool-API:

    1. Resolve each human alias → internal *metric_id*.
    2. Fetch the numeric value (in millions USD) for the required year.
    3. Compare the two numbers and return "yes" if Basel I > Basel III,
       otherwise "no".
    """

    # --- hop 1: alias → metric_id -----------------------------------------
    id_basel_i = find_metric_id_by_alias(ALIAS_BASEL_I)
    id_basel_iii = find_metric_id_by_alias(ALIAS_BASEL_III)

    if id_basel_i is None or id_basel_iii is None:
        raise RuntimeError("Failed to resolve one of the required metrics via alias lookup.")

    # --- hop 2: metric_id + year → numeric value --------------------------
    val_basel_i = get_metric_value(id_basel_i, year)
    val_basel_iii = get_metric_value(id_basel_iii, year)

    if val_basel_i is None or val_basel_iii is None:
        raise RuntimeError("Missing metric values for the requested year; database might be corrupted.")

    # --- hop 3: compare & decide -----------------------------------------
    return "yes" if val_basel_i > val_basel_iii else "no"


# ---------------------------------------------------------------------------
# CLI entry-point (required by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic solver for the Basel capital comparison question.")
    parser.add_argument("--output", required=True, help="Path to write the plain-text answer.")
    args = parser.parse_args()

    answer = solve(year=2013)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()