import argparse
from typing import List

# Import the high-level helper tools tailored for the *augmented* DB
from tools_augmented import (
    list_all_metric_ids,
    get_metric_name,
    get_years_available,
    get_metric_value,
    compute_ratio,
)


KEYWORDS = ["changes", "assets", "liabilities", "net"]


def id_matches_keywords(metric_name: str) -> bool:
    """Return True iff *all* KEYWORDS are present (case-insensitive) in the metric name."""
    lower = metric_name.lower()
    return all(kw in lower for kw in KEYWORDS)


def select_target_metric_id(all_ids: List[int]) -> int:
    """Among all metric ids, pick the one whose *name* contains the 4 KEYWORDS.

    If several metrics fulfil the condition, we arbitrarily return the first.
    Raises ValueError if no such metric exists (this would signal a broken DB).
    """
    for mid in all_ids:
        name = get_metric_name(mid)  # separate tool call – forces the extra hop we want
        if id_matches_keywords(name):
            return mid
    raise ValueError("Could not find a metric whose name contains the required keywords.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1. Discover every metric id stored in the database (first tool call)
    metric_ids = list_all_metric_ids()

    # 2. From those, identify the target metric using name inspection (multiple tool calls)
    target_id = select_target_metric_id(metric_ids)

    # 3. Ensure both 2016 and 2015 figures are available (another tool call)
    years = get_years_available(target_id)
    if 2016 not in years or 2015 not in years:
        raise ValueError(f"Target metric id {target_id} lacks either 2016 or 2015 data – found years: {years}")

    # 4. Retrieve the actual numeric values (two tool calls)
    amount_2016 = get_metric_value(target_id, 2016)
    amount_2015 = get_metric_value(target_id, 2015)

    # 5. Compute the ratio using the helper provided by the tools module
    ratio = compute_ratio(amount_2016, amount_2015, decimals=2)

    # 6. Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
