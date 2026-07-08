import argparse
import re
import sys

# The scenario text and the table are embedded in this script so that the
# answer is generated from the content rather than being hard-coded.
SCENARIO_TEXT = """
46 d e v o n e n e r g y a n n u a l r e p o r t 2 0 0 4 contents of gas produced , transportation availability and costs and demand for the various products derived from oil , natural gas and ngls .
substantially all of devon 2019s revenues are attributable to sales , processing and transportation of these three commodities .
consequently , our financial results and resources are highly influenced by price volatility .
estimates for devon 2019s future production of oil , natural gas and ngls are based on the assumption that market demand and prices will continue at levels that allow for profitable production of these products .
there can be no assurance of such stability .
most of our canadian production is subject to government royalties that fluctuate with prices .
thus , price fluctuations can affect reported production .
also , our international production is governed by payout agreements with the governments of the countries in which we operate .
if the payout under these agreements is attained earlier than projected , devon 2019s net production and proved reserves in such areas could be reduced .
estimates for our future processing and transport of oil , natural gas and ngls are based on the assumption that market demand and prices will continue at levels that allow for profitable processing and transport of these products .
there can be no assurance of such stability .
...
we expect our oil production in 2005 to total 60 mmbbls .
of this total , approximately 95% ( 95 % ) is estimated to be produced from reserves classified as 201cproved 201d at december 31 , 2004 .
"""

# Table in a lightweight pipe-separated markdown style – we only care about
# the numeric column and will ignore the headers and text columns.
TABLE_TEXT = """
| Area | ( mmbbls ) |
|---|---|
| united states onshore | 12 |
| united states offshore | 10 |
| canada | 12 |
| international | 26 |
"""


def parse_total_oil_from_table(table_md: str) -> float:
    """Extract the numeric entries of the second column and sum them."""
    total = 0.0
    for line in table_md.splitlines():
        parts = [p.strip() for p in line.strip().split('|') if p.strip()]
        # After splitting, valid data lines will have at least 2 parts
        if len(parts) >= 2 and parts[1].replace('.', '', 1).isdigit():
            total += float(parts[1])
    return total


def extract_proved_percentage(scenario: str) -> float:
    """Locate the proved percentage that belongs to the oil production section."""
    # Narrow down the search window to the paragraph that starts with
    # "we expect our oil production" so that we pick the 95% value and not
    # other percentages (e.g., 92%).
    pattern_oil_section = r"we expect our oil production[\s\S]{0,300}?approximately\s+(\d+)\s*%"
    match = re.search(pattern_oil_section, scenario, re.IGNORECASE)
    if not match:
        raise ValueError("Could not find proved percentage in scenario text")
    return float(match.group(1))


def main(output_path: str):
    # Step 1: total expected oil production (mmbbls)
    total_oil = parse_total_oil_from_table(TABLE_TEXT)

    # Step 2: proved percentage from text
    proved_pct = extract_proved_percentage(SCENARIO_TEXT)

    # Step 3: unproved percentage is the complement
    unproved_pct = 100.0 - proved_pct

    # Step 4: volume from unproved reserves
    unproved_volume = total_oil * unproved_pct / 100.0

    # The expected answer is an integer mmbbl value, but we round sensibly.
    answer = str(int(round(unproved_volume)))

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for Devon Energy question.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written')
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as e:
        # Ensure that any unexpected error gets surfaced clearly.
        sys.stderr.write(f"Error while computing the answer: {e}\n")
        sys.exit(1)
