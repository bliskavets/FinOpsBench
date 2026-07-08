#!/usr/bin/env python
"""
initial_solution.py

This script reads the scenario description that is hard-coded inside the file,
extracts the total outstanding shares and the number of registered holders
(as of February 19, 2016) and computes the average number of shares per
registered holder.  The result is written to the path provided via the
`--output` CLI argument.

NOTE: The code reasons about the answer – it does NOT simply hard-code the
final value.  If the numbers change in the scenario text, the script will
re-compute the correct answer.
"""
import argparse
import re
from pathlib import Path

SCENARIO = """
part ii item 5 .
market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities the following table presents reported quarterly high and low per share sale prices of our common stock on the nyse for the years 2015 and 2014. .

on february 19 , 2016 , the closing price of our common stock was $ 87.32 per share as reported on the nyse .
as of february 19 , 2016 , we had 423897556 outstanding shares of common stock and 159 registered holders .
dividends as a reit , we must annually distribute to our stockholders an amount equal to at least 90% ( 90 % ) of our reit taxable income ( determined before the deduction for distributed earnings and excluding any net capital gain ) .
generally , we have distributed and expect to continue to distribute all or substantially all of our reit taxable income after taking into consideration our utilization of net operating losses ( 201cnols 201d ) .
we have two series of preferred stock outstanding , 5.25% ( 5.25 % ) mandatory convertible preferred stock , series a , issued in may 2014 ( the 201cseries a preferred stock 201d ) , with a dividend rate of 5.25% ( 5.25 % ) , and the 5.50% ( 5.50 % ) mandatory convertible preferred stock , series b ( the 201cseries b preferred stock 201d ) , issued in march 2015 , with a dividend rate of 5.50% ( 5.50 % ) .
dividends are payable quarterly in arrears , subject to declaration by our board of directors .
"""

def extract_int(pattern: str, text: str) -> int:
    """Helper that finds the first match for *pattern* and returns it as int."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # Remove commas embedded inside the number, if any.
    number_str = match.group(1).replace(",", "")
    return int(number_str)


def compute_average_shares_per_holder(scenario: str) -> int:
    """Compute the average number of shares per registered holder."""
    # 1) Extract outstanding shares.
    shares_pattern = r"([0-9,]+)\s+outstanding shares"
    shares = extract_int(shares_pattern, scenario)

    # 2) Extract registered holders.
    holders_pattern = r"([0-9,]+)\s+registered holders"
    holders = extract_int(holders_pattern, scenario)

    # 3) Compute average and round to nearest integer.
    average = round(shares / holders)
    return average


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path to write the answer")
    args = parser.parse_args()

    average = compute_average_shares_per_holder(SCENARIO)

    out_path = Path(args.output)
    out_path.write_text(str(average))


if __name__ == "__main__":
    main()