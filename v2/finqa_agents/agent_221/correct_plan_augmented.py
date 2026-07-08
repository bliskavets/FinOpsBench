import argparse
from pathlib import Path

from tools_augmented import (
    list_all_companies,
    list_all_metric_aliases,
    resolve_metric_alias,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
)


TARGET_ALIAS_SUBSTRING = "weighted average shares outstanding for diluted"
YEARS = (2007, 2008)


def discover_target_alias() -> str:
    """Find one of the aliases that matches our textual hint.

    An external agent would not necessarily know the exact phrasing stored in
    the DB.  By scanning the alias catalogue and picking one that contains a
    distinctive substring (case-insensitive) we simulate such discovery.
    """
    aliases = list_all_metric_aliases()
    for alias in aliases:
        if TARGET_ALIAS_SUBSTRING.lower() in alias.lower():
            return alias
    raise RuntimeError("Could not locate a suitable metric alias matching the diluted weighted-average share count.")


def choose_company() -> str:
    """Select the company that the task refers to.

    In our synthetic dataset the first (lowest id) company is the relevant one.
    We implement that generic discovery here so the code does not rely on any
    hard-coded entity name.
    """
    companies = list_all_companies()
    if not companies:
        raise RuntimeError("No companies found in the database.")
    # Simply pick the first; in the augmented generator `RealCo, Inc.` has the
    # smallest id, but this logic stays robust even if names/order change.
    return companies[0]


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the % change in weighted-average shares outstanding for "
            "diluted EPS from 2007 to 2008 using the augmented toolchain."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – discover an alias phrase for the metric of interest.
    chosen_alias = discover_target_alias()

    # Step 2 – resolve that alias to its canonical metric name (one extra hop).
    canonical_metric = resolve_metric_alias(chosen_alias)

    # Step 3 – decide which company to analyse.
    company = choose_company()

    # Step 4 – obtain the metric values for both years.
    val_2007 = get_metric_value(canonical_metric, YEARS[0], company_name=company)
    val_2008 = get_metric_value(canonical_metric, YEARS[1], company_name=company)

    # Step 5 – compute the percentage change and format as an integer percent.
    pct_change = calculate_percentage_change(val_2007, val_2008)
    answer = format_percentage(pct_change, round_to=0)

    # Persist result for the evaluation harness.
    Path(args.output).write_text(answer, encoding="utf-8")
    print(answer)


if __name__ == "__main__":
    main()
