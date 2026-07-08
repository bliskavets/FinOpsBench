import argparse

from tools_augmented import (
    get_category_id_by_name,
    fetch_metric_value,
    compute_straight_line_amortization_percentage,
)


def main():
    """Derive the answer using ONLY the high-level augmented toolset."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: translate the human label into the internal category id
    # ------------------------------------------------------------------
    category_id = get_category_id_by_name("purchased technology")

    # ------------------------------------------------------------------
    # Step-2: pull the weighted-average useful life metric stored for the
    #         category (the most recent fiscal year is fine for our needs)
    # ------------------------------------------------------------------
    useful_life_years = fetch_metric_value(category_id, "weighted_average_useful_life_years")

    # ------------------------------------------------------------------
    # Step-3: transform the useful life into a straight-line amortisation
    #         percentage (average annual expense as % of carrying amount)
    # ------------------------------------------------------------------
    answer = compute_straight_line_amortization_percentage(useful_life_years)

    # ------------------------------------------------------------------
    # Persist the answer so the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
