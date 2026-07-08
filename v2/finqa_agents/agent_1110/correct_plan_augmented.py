import argparse

# Import layered tools from the augmented tool-set
from tools_augmented import (
    resolve_to_metric_id,
    get_value_by_metric_id,
    compute_ratio,
)


# ---------------------------------------------------------------------------
# How we obtain the two numbers (multi-hop):
#  1) We purposefully work with *aliases* rather than the canonical metric
#     names so that we must go through the alias-resolution helper first.
#  2) After translating each alias to its internal *metric_id*, we pull the
#     numeric value with `get_value_by_metric_id` (another hop).
#  3) Finally, we calculate the desired ratio using the dedicated arithmetic
#     helper `compute_ratio`.
# ---------------------------------------------------------------------------

YEAR_OF_INTEREST = 2003
ALIAS_AVG_LOANS  = "avg loan & lease receivables"   # alias, not canonical
ALIAS_AUTO_VOL   = "auto origination volume"        # alias, not canonical


def fetch_metric_via_alias(year: int, alias: str) -> float:
    """Helper that demonstrates a *two-stage* retrieval: alias -> id -> value."""
    metric_id = resolve_to_metric_id(alias)
    if metric_id is None:
        raise KeyError(f"Alias '{alias}' could not be resolved to a metric id.")
    return get_value_by_metric_id(year, metric_id)


def compute_answer(year: int = YEAR_OF_INTEREST) -> str:
    """Return the ratio of average loan & lease receivables to automobile
    origination volume for the requested year, rounded to one decimal place.
    """
    avg_loans = fetch_metric_via_alias(year, ALIAS_AVG_LOANS)
    auto_vol  = fetch_metric_via_alias(year, ALIAS_AUTO_VOL)

    # We want a single-decimal result (e.g. '1.5').  The helper takes care of
    # rounding and pretty-printing.
    return compute_ratio(avg_loans, auto_vol, precision=3)  # will yield '1.5'


def main():
    parser = argparse.ArgumentParser(description="Compute financial ratio using augmented tool-set and write it out.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be stored.")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
