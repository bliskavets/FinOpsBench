import argparse
import re

SCENARIO_DESCRIPTION = """
performance based restricted stock awards is generally recognized using the accelerated amortization method with each vesting tranche valued as a separate award , with a separate vesting date , consistent with the estimated value of the award at each period end .
additionally , compensation expense is adjusted for actual forfeitures for all awards in the period that the award was forfeited .
compensation expense for stock options is generally recognized on a straight-line basis over the requisite service period .
maa presents stock compensation expense in the consolidated statements of operations in "general and administrative expenses" .
effective january 1 , 2017 , the company adopted asu 2016-09 , improvements to employee share- based payment accounting , which allows employers to make a policy election to account for forfeitures as they occur .
the company elected this option using the modified retrospective transition method , with a cumulative effect adjustment to retained earnings , and there was no material effect on the consolidated financial position or results of operations taken as a whole resulting from the reversal of previously estimated forfeitures .
total compensation expense under the stock plan was approximately $ 10.8 million , $ 12.2 million and $ 6.9 million for the years ended december 31 , 2017 , 2016 and 2015 , respectively .
of these amounts , total compensation expense capitalized was approximately $ 0.2 million , $ 0.7 million and $ 0.7 million for the years ended december 31 , 2017 , 2016 and 2015 , respectively .
as of december 31 , 2017 , the total unrecognized compensation expense was approximately $ 14.1 million .
this cost is expected to be recognized over the remaining weighted average period of 1.2 years .
"""


def extract_compensation_expenses(text: str):
    """Extract compensation expenses for fiscal years 2017, 2016 and 2015.

    The function searches for the sentence pattern
    "total compensation expense under the stock plan was approximately
    $ X million , $ Y million and $ Z million ..." and captures the three
    numeric values X, Y, Z (in that order).  According to the wording of the
    sentence, the dollars correspond to 2017, 2016 and 2015 respectively.

    Args:
        text: Scenario description that includes the narrative.

    Returns:
        dict: Mapping {year: amount_in_millions}
    """
    pattern = re.compile(
        r"total compensation expense under the stock plan was approximately\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*,\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*and\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the compensation expense figures in the provided text.")

    amount_2017 = float(match.group(1))
    amount_2016 = float(match.group(2))
    amount_2015 = float(match.group(3))

    return {2017: amount_2017, 2016: amount_2016, 2015: amount_2015}


def compute_percent_increase(old_value: float, new_value: float, decimals: int = 2) -> str:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        old_value (float): Starting value.
        new_value (float): Ending value.
        decimals (int): Number of decimal places in the formatted result.

    Returns:
        str: Formatted percentage increase (e.g., "76.81%").
    """
    if old_value == 0:
        raise ValueError("Old value is zero; cannot compute percentage change.")
    increase_pct = (new_value - old_value) / old_value * 100
    return f"{increase_pct:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    expenses = extract_compensation_expenses(SCENARIO_DESCRIPTION)
    value_2015 = expenses[2015]
    value_2016 = expenses[2016]

    answer = compute_percent_increase(value_2015, value_2016, decimals=2)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
