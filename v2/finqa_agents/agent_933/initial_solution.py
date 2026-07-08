import argparse

def main(output_path: str):
    """Compute the percentage of total square feet that belongs to the Aeronautics segment
    based on the figures provided in the scenario description/table. The calculation is
    performed rather than hard-coding the final value so that the logic is transparent.
    """

    # The table included in the scenario (values in millions of square feet)
    # Columns: owned | leased | U.S. government-owned | total
    data = {
        "aeronautics":        {"owned": 5.8, "leased": 2.7, "gov": 14.2, "total": 22.7},
        "information systems & global solutions": {"owned": 2.5, "leased": 5.7, "gov": 0.0, "total": 8.2},
        "missiles and fire control":  {"owned": 4.2, "leased": 5.1, "gov": 1.3, "total": 10.6},
        "mission systems and training": {"owned": 5.8, "leased": 5.3, "gov": 0.4, "total": 11.5},
        "space systems":      {"owned": 8.5, "leased": 1.6, "gov": 7.9, "total": 18.0},
        "corporate activities": {"owned": 3.0, "leased": 0.9, "gov": 0.0, "total": 3.9},
    }

    # Compute grand total explicitly in case the provided 74.9 figure were
    # inconsistent or needed recalculation.
    grand_total = sum(seg["total"] for seg in data.values())

    aeronautics_total = data["aeronautics"]["total"]

    percentage = aeronautics_total / grand_total * 100.0

    # Round to nearest whole percent as is customary in the report (answer expected is "30%")
    rounded_percentage = round(percentage)

    result = f"{rounded_percentage}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for aeronautics floor-space question")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    main(args.output)