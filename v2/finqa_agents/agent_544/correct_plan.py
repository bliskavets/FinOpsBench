import argparse

from tools import get_metric_amount, calculate_ratio


def main(output_path: str):
    """Compute the 2010 ratio of Securities Borrowed to Securities Loaned.

    Steps
    -----
    1. Fetch 2010 amount for "securities borrowed" using the DB-backed tool.
    2. Fetch 2010 amount for "securities loaned".
    3. Compute their ratio rounded to 2 decimals via `calculate_ratio` tool.
    4. Persist the result so it can later be compared with the agent’s answer.
    """
    borrowed_2010 = get_metric_amount(2010, "securities borrowed")
    loaned_2010 = get_metric_amount(2010, "securities loaned")

    ratio = calculate_ratio(borrowed_2010, loaned_2010, decimals=2)

    # Write the numeric answer as a string
    with open(output_path, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to compute borrowed/loaned ratio (2010)")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()
    main(args.output)
