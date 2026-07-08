import argparse


def compute_tier1_change():
    """Compute change in tier 1 capital ratio between 2008 and 2009.

    The values are taken from the provided regulatory capital ratios table
    contained in the scenario description (reproduced here for clarity).
    """
    # Table extracted from the scenario description.
    # Values are already expressed as percentages (without the % sign).
    regulatory_capital_ratios = {
        2009: {
            "tier_1_capital": 11.67,
        },
        2008: {
            "tier_1_capital": 11.92,
        },
    }

    change = round(regulatory_capital_ratios[2009]["tier_1_capital"] -
                   regulatory_capital_ratios[2008]["tier_1_capital"], 2)

    # Format the answer so that it matches the expected representation (e.g., "-.25%")
    # Remove the leading zero for values whose absolute value is less than 1
    if change < 0:
        formatted = f"-{str(abs(change)).lstrip('0')}%"
    else:
        formatted = f"{str(change).lstrip('0')}%"
    return formatted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_tier1_change()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()