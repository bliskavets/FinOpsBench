import argparse

from tools import (
    get_total_fair_value_millions,
    get_post_merger_related_millions,
    compute_non_post_merger_millions,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that leverages provided tools to compute the percentage of July-2011 performance shares that do NOT relate to post-merger services."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written."
    )
    args = parser.parse_args()

    # Step 1: Retrieve needed raw values from the database via tools
    total_value_millions = get_total_fair_value_millions()  # $8.6 million
    post_merger_value_millions = get_post_merger_related_millions()  # $7.3 million

    # Step 2: Derive non-post-merger portion
    non_post_merger_millions = compute_non_post_merger_millions(
        total_value_millions, post_merger_value_millions
    )

    # Step 3: Express that portion as a percentage of the total
    percentage_not_post_merger = compute_percentage(
        non_post_merger_millions, total_value_millions
    )

    # Step 4: Format to one decimal place, matching expected answer style
    answer = f"{percentage_not_post_merger:.1f}%"

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
