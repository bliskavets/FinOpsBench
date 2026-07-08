import argparse


def compute_percentage():
    """Compute the percentage of dilutive share equivalents from share-based plans
    relative to the total average common and common equivalent shares outstanding
    (assuming dilution) for fiscal year 2014.
    """
    # Representing the table that was provided in the scenario.
    # All figures are taken verbatim from the table (values are in thousands)
    table = {
        "average_common_shares_outstanding": {
            2016: 212_702,
            2015: 202_537,
            2014: 193_299,
        },
        "dilutive_share_equivalents_from_share_based_plans": {
            2016: 4_834,
            2015: 4_972,
            2014: 4_410,
        },
        # Despite the long header in the statement, we key it with a shorter name.
        "average_common_and_common_equivalent_shares_outstanding_assuming_dilution": {
            2016: 217_536,
            2015: 207_509,
            2014: 197_709,
        },
    }

    # Extract 2014 values
    dilutive_equiv = table["dilutive_share_equivalents_from_share_based_plans"][2014]
    total_equiv = table[
        "average_common_and_common_equivalent_shares_outstanding_assuming_dilution"
    ][2014]

    # The table values are in thousands. Since both numerator and denominator
    # share the same unit, the thousands cancel out, so we can directly compute
    # the ratio.
    percent = (dilutive_equiv / total_equiv) * 100

    # We follow the presentation in the annual report which usually shows two
    # decimal places.
    return f"{percent:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for the EPS dilution question.")
    parser.add_argument("--output", required=True, help="Path to write the answer to")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()