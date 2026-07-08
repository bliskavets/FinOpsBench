import argparse
import re

SCENARIO_DESCRIPTION = """
our consolidated net cash flows used for investing activities were $ 4.2 billion in 2010 , compared with $ 3.2 billion in 2009 .
net investing activities for the indicated periods were related primarily to net purchases of fixed maturities and for 2010 included the acquisitions of rain and hail and jerneh insurance berhad .
our consolidated net cash flows from financing activities were $ 732 million in 2010 , compared with net cash flows used for financing activities of $ 321 million in 2009 .
net cash flows from/used for financing activities in 2010 and 2009 , included dividends paid on our common shares of $ 435 million and $ 388 million , respectively .
... (truncated for brevity in the code comments) ...
"""


def extract_investing_cash_flows(text: str):
    """Extract the consolidated net cash flows used for investing activities for 2010 and 2009.

    Returns
    -------
    tuple(float, float)
        (value_2010, value_2009) in billions of dollars
    """
    # Regex to capture the pattern in the sentence of interest.
    # We look for the first occurrence that contains both 2010 and 2009 figures.
    pattern = re.compile(
        r"consolidated net cash flows used for investing activities were \$\s*([0-9]*\.?[0-9]+)\s*billion in 2010[^$]*?\$\s*([0-9]*\.?[0-9]+)\s*billion in 2009",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Unable to locate investing cash flow figures for 2010 and 2009 in the provided text.")

    value_2010 = float(match.group(1))
    value_2009 = float(match.group(2))
    return value_2010, value_2009


def compute_percentage_change(new: float, old: float) -> float:
    """Compute percentage change from old to new."""
    return (new - old) / old * 100


def format_percentage(value: float) -> str:
    """Format the percentage with two decimal places followed by a percent sign."""
    return f"{value:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Extract the 2010 and 2009 figures from the scenario description
    investing_2010, investing_2009 = extract_investing_cash_flows(SCENARIO_DESCRIPTION)

    # Step 2: Calculate the percentage change
    percent_change = compute_percentage_change(investing_2010, investing_2009)

    # Step 3: Format the result as required
    answer = format_percentage(percent_change)

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()