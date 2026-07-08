import argparse, re, sys, json, math

def extract_volatilities(text):
    # find the expected volatility row in markdown table
    pattern = r"\|expected volatility\|([^\n]+)"
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        raise ValueError("Expected volatility row not found")
    row = m.group(1)  # everything after the first cell until newline
    # split by '|' to get three year cells
    cells = [c.strip() for c in row.split('|') if c.strip()]
    vols = []
    for cell in cells:
        # extract a number like 67.2 or 67.2% etc.
        num_match = re.search(r"([0-9]+(?:\.[0-9]+)?)", cell)
        if num_match:
            vols.append(float(num_match.group(1)))
    if len(vols) < 3:
        raise ValueError("Could not extract three volatility numbers")
    return vols[:3]  # first three numbers correspond to 2009 2008 2007

def compute_range(vols):
    return max(vols) - min(vols)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Multi-line string containing the provided scenario (truncated to relevant part for brevity)
    scenario = """
    abiomed , inc .
    and subsidiaries notes to consolidated financial statements 2014 ( continued ) note 12 .
    stock award plans and stock based compensation ( continued ) compensation expense recognized related to the company 2019s espp was approximately $ 0.1 million for each of the years ended march 31 , 2009 , 2008 and 2007 respectively .
    the fair value of shares issued under the employee stock purchase plan was estimated on the commencement date of each offering period using the black-scholes option-pricing model with the following assumptions: .

    ----
    Table:

    ||2009|2008|2007|
    |-| -|-|-|
    |risk-free interest rate|1.01% ( 1.01 % )|4.61% ( 4.61 % )|4.84% ( 4.84 % )|
    |expected life ( years )|0.5|0.5|0.5|
    |expected volatility|67.2% ( 67.2 % )|45.2% ( 45.2 % )|39.8% ( 39.8 % )|
    ----
    """

    vols = extract_volatilities(scenario)
    rng = compute_range(vols)
    # Round to one decimal place as per answer format
    answer = f"{rng:.1f}"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()