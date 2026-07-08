import argparse
from tools_augmented import (
    resolve_category_identifier,
    get_metric_value,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan using augmented tools to compute the percentage of consolidated communities among total communities."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Resolve textual category names to their internal identifiers
    # ------------------------------------------------------------------
    consolidated_id = resolve_category_identifier("consolidated")
    total_id = resolve_category_identifier("total")

    # Defensive programming: ensure identifiers were located
    if consolidated_id is None or total_id is None:
        raise RuntimeError("Could not resolve required category identifiers from the database.")

    # ------------------------------------------------------------------
    # Step 2: Fetch the relevant numeric metrics for each category
    # ------------------------------------------------------------------
    consolidated_comm = get_metric_value(consolidated_id, "communities")
    total_comm = get_metric_value(total_id, "communities")

    # ------------------------------------------------------------------
    # Step 3: Calculate percentage using the helper tool
    # ------------------------------------------------------------------
    answer = calculate_percentage(consolidated_comm, total_comm, precision=2)

    # ------------------------------------------------------------------
    # Step 4: Persist the answer to the requested output file
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()