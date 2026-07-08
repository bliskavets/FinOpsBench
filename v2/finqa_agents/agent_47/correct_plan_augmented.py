import argparse
from tools_augmented import (
    get_latest_common_year,
    compare_entities_on_metric,
)


def main(output_path: str):
    """Determine whether JPMorgan Chase outperformed the KBW Bank Index using
    only the public tools from tools_augmented.py.  The notion of
    "outperform" is defined as having a higher cumulative_total_return in
    the most recent year for which both entities have data.  The answer is
    written as a lowercase string "yes" or "no" to *output_path*.
    """

    entity_a = "jpmorgan chase"
    entity_b = "kbw bank index"
    metric = "cumulative_total_return"

    # Step 1: find the latest year where data exists for both entities
    year = get_latest_common_year(entity_a, entity_b, metric)
    # If there is no common year, we conservatively answer "no"
    if year is None:
        answer = "no"
    else:
        # Step 2: compare the two entities on that metric and year
        comparison = compare_entities_on_metric(entity_a, entity_b, metric, year)
        # Step 3: translate the comparison result into the required yes/no
        answer = "yes" if comparison == "greater" else "no"

    # Persist the answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) for determining JPMorgan Chase vs KBW Bank Index performance"
    )
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    main(args.output)