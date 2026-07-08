import argparse


def compute_europe_percentage():
    """Compute the share of European doors in the worldwide wholesale distribution."""
    # Hard-coded table extracted from the scenario description
    # (location, number of doors)
    table = [
        ("the americas ( a )", 7741),
        ("europe ( b )", 5625),
        ("asia ( c )", 136),
    ]

    # The scenario also provides a total row (13502) but we recompute it to
    # ensure internal consistency and avoid depending on the disclosed number.
    total_doors = sum(row[1] for row in table)
    europe_doors = next(value for loc, value in table if loc.startswith("europe"))

    # Calculate percentage (nearest whole percent as shown in the document)
    percentage = round(europe_doors / total_doors * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_europe_percentage()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
