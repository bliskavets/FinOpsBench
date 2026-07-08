import re
import argparse
import textwrap

SCENARIO_DESCRIPTION = textwrap.dedent("""
interest expense interest expense allocable to continuing operations increased from $ 220.5 million in 2011 to $ 245.2 million in 2012 .
""")


def extract_interest_expenses(text: str):
    """Extract the 2011 and 2012 values of interest expense allocable to continuing operations
    from the scenario description.
    Returns (value_2011, value_2012) as floats in millions of dollars.
    """
    # Regex pattern: find "increased from $ 220.5 million in 2011 to $ 245.2 million in 2012"
    pattern = re.compile(
        r"interest expense allocable to continuing operations increased from \$\s*([0-9]+(?:\.[0-9]+)?)\s*million[^$]*?to \$\s*([0-9]+(?:\.[0-9]+)?)\s*million",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate interest expense figures in the provided text.")

    value_2011 = float(match.group(1))
    value_2012 = float(match.group(2))
    return value_2011, value_2012


def calculate_percent_increase(old: float, new: float) -> float:
    """Calculate percent increase from old to new."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage increase.")
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percent increase of interest expense allocable to continuing operations.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    old_val, new_val = extract_interest_expenses(SCENARIO_DESCRIPTION)
    percent_inc = calculate_percent_increase(old_val, new_val)

    # Round to one decimal as in the expected answer (11.2%)
    answer = f"{percent_inc:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
