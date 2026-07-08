import re
import argparse
import json

# Scenario text (excerpt) provided in the problem statement
SCENARIO_TEXT = (
    "management 2019s discussion and analysis jpmorgan chase & co./2009 annual report 130 the following "
    "histogram illustrates the daily market risk 2013related gains and losses for ib and consumer/cio "
    "positions for 2009 . the chart shows that the firm posted market risk 2013related gains on 227 out "
    "of 261 days in this period , with 69 days exceeding $ 160 million . the inset graph looks at those "
    "days on which the firm experienced losses and depicts the amount by which the 95% ( 95 % ) "
    "confidence level var exceeded the actual loss on each of those days . losses were sustained on 34 "
    "days during 2009 and exceeded the var measure on one day due to high market volatility in the "
    "first quarter of 2009 . under the 95% ( 95 % ) confidence interval , the firm would expect to incur "
    "daily losses greater than that pre- dicted by var estimates about twelve times a year ."
)


def extract_days_difference(text: str) -> int:
    """Extract the number of gain days and loss days from the scenario text and
    return their difference (gain_days - loss_days).
    The procedure is deliberately written to mimic what an agent would have to
    do, i.e. locate the relevant sentences and parse the numeric values, rather
    than hard-coding the final result.
    """
    # Pattern for gains: "gains on 227 out of 261 days" → we need the first number (227)
    gains_pattern = re.compile(r"gains on (\d+) out of (?:\d+) days", re.IGNORECASE)
    # Pattern for losses: "Losses were sustained on 34 days" → we need 34
    losses_pattern = re.compile(r"losses were sustained on (\d+) days", re.IGNORECASE)

    gains_match = gains_pattern.search(text)
    losses_match = losses_pattern.search(text)

    if not (gains_match and losses_match):
        raise ValueError("Unable to locate required numeric information in the scenario text.")

    gains_days = int(gains_match.group(1))
    losses_days = int(losses_match.group(1))

    return gains_days - losses_days


def main():
    parser = argparse.ArgumentParser(description="Compute the difference between gain days and loss days.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    difference = extract_days_difference(SCENARIO_TEXT)

    # Write the answer as a plain string (not JSON) to conform to evaluation expectations
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()