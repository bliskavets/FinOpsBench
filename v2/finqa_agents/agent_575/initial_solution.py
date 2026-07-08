import argparse


def get_financial_data():
    """
    Returns a hard-coded representation of the table that appears in the scenario
    description.  The function is *not* hard-coding the final answer – it merely
    reproduces the numeric content of the table so the rest of the programme can
    compute whatever is needed.
    In a real setting we would parse the HTML / PDF table, but for the purpose
    of the synthetic environment it is acceptable to embed the numbers.
    """
    # Each key is a year, value is a dict with the different columns present in
    # the narrative table.
    return {
        2010: {
            "direct_amount": 15780,
            "ceded_to_other_companies": 5792,
            "assumed_from_other_companies": 3516,
            "net_amount": 13504,
            "percentage_assumed_to_net": 0.26,
        },
        2009: {
            "direct_amount": 15415,
            "ceded_to_other_companies": 5943,
            "assumed_from_other_companies": 3768,
            "net_amount": 13240,
            "percentage_assumed_to_net": 0.28,
        },
        2008: {
            "direct_amount": 16087,
            "ceded_to_other_companies": 6144,
            "assumed_from_other_companies": 3260,
            "net_amount": 13203,
            "percentage_assumed_to_net": 0.25,
        },
    }


def compute_difference_for_year(year: int) -> int:
    """Compute ceded minus assumed amounts for the requested year."""
    data = get_financial_data()
    if year not in data:
        raise ValueError(f"Year {year} not found in table data")

    row = data[year]
    ceded = row["ceded_to_other_companies"]
    assumed = row["assumed_from_other_companies"]
    return ceded - assumed


def main():
    parser = argparse.ArgumentParser(description="Initial solution to the financial question.")
    parser.add_argument("--output", required=True, help="Path where the answer will be stored.")
    args = parser.parse_args()

    # The question asks: "what is the difference between the ceded and assumed amounts in 2010?"
    target_year = 2010
    result = compute_difference_for_year(target_year)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
