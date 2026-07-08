import argparse, re, textwrap, sys

def extract_expected_volatilities(text: str):
    """Return list of expected volatility percentages (floats) found in the table for 2009, 2008, 2007."""
    # Normalize text: remove comma thousands separators etc.
    lines = text.splitlines()
    target_line = None
    for line in lines:
        if 'expected volatility' in line.lower():
            target_line = line
            break
    if target_line is None:
        raise ValueError("Could not find expected volatility row in the provided text.")

    # The row looks like: |expected volatility|41.7% ( 41.7 % )|37.9% ( 37.9 % )|30.9% ( 30.9 % )|
    # Split by '|' and ignore empty segments at start/end
    parts = [p.strip() for p in target_line.strip().split('|') if p.strip()]
    # parts[0] is the header 'expected volatility'
    percentage_strs = parts[1:]  # expect three elements
    volatilities = []
    for p in percentage_strs:
        m = re.search(r'([0-9]+\.?[0-9]*)\s*%', p)
        if m:
            volatilities.append(float(m.group(1)))
    if len(volatilities) != 3:
        raise ValueError("Did not extract three volatility values as expected.")
    return volatilities  # order is 2009, 2008, 2007 according to the table layout


def compute_average(vols):
    return sum(vols) / len(vols)


def main():
    scenario_text = textwrap.dedent("""
    mastercard incorporated notes to consolidated financial statements 2014 ( continued ) ( in thousands , except percent and per share data ) upon termination of employment , excluding retirement , all of a participant 2019s unvested awards are forfeited .
    however , when a participant terminates employment due to retirement , the participant generally retains all of their awards without providing additional service to the company .
    eligible retirement is dependent upon age and years of service , as follows : age 55 with ten years of service , age 60 with five years of service and age 65 with two years of service .
    compensation expense is recognized over the shorter of the vesting periods stated in the ltip , or the date the individual becomes eligible to retire .
    there are 11550 shares of class a common stock reserved for equity awards under the ltip .
    although the ltip permits the issuance of shares of class b common stock , no such shares have been reserved for issuance .
    shares issued as a result of option exercises and the conversions of rsus are expected to be funded with the issuance of new shares of class a common stock .
    stock options the fair value of each option is estimated on the date of grant using a black-scholes option pricing model .
    the following table presents the weighted-average assumptions used in the valuation and the resulting weighted- average fair value per option granted for the years ended december 31: .

    ||2009|2008|2007|
    |-|-|-|-|
    |risk-free rate of return|2.5% ( 2.5 % )|3.2% ( 3.2 % )|4.4% ( 4.4 % )|
    |expected term ( in years )|6.17|6.25|6.25|
    |expected volatility|41.7% ( 41.7 % )|37.9% ( 37.9 % )|30.9% ( 30.9 % )|
    |expected dividend yield|0.4% ( 0.4 % )|0.3% ( 0.3 % )|0.6% ( 0.6 % )|
    |weighted-average fair value per option granted|$ 71.03|$ 78.54|$ 41.03|
    """)

    vols = extract_expected_volatilities(scenario_text)
    # The order in the table is 2009, 2008, 2007. We need 2007-2009 which is same list.
    average_vol = compute_average(vols)
    answer = f"{average_vol:.2f}%"  # format to two decimals followed by %
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average expected volatility for 2007-2009.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
