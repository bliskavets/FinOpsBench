import argparse, re, sys

def extract_total_shares_repurched_from_scenario(scenario: str) -> int:
    """Extract the total number of shares repurchased during the year from the scenario text.
    We look for a large integer followed by the word 'shares' in the same sentence that contains
    the word 'repurchased' and the year 2014.
    """
    # find the relevant sentence (contains both 'repurchased' and '2014')
    sentences = re.split(r'[\.!?]', scenario)
    for sent in sentences:
        if 'repurchased' in sent.lower() and '2014' in sent:
            # pick the first integer in that sentence
            match = re.search(r'(\d{1,3}(?:,?\d{3})+)', sent)
            if match:
                # remove commas if any and convert to int
                return int(match.group(1).replace(',', ''))
    raise ValueError("Could not find total shares repurchased in scenario text")


def extract_q4_shares_from_table(table: str) -> int:
    """Sum the shares purchased in Oct, Nov and Dec rows (ignore the 'total' row)."""
    total_q4 = 0
    for line in table.splitlines():
        line = line.strip()
        # Data rows start with '|' and contain 'oct', 'nov', or 'dec' (case-insensitive)
        if line.startswith('|') and any(m in line.lower() for m in ('oct', 'nov', 'dec')) and 'total' not in line.lower():
            # remove leading and trailing '|' then split
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) < 2:
                continue
            shares_str = parts[1]  # second column is shares purchased
            # remove commas and any non-digit characters just in case
            shares_num = int(re.sub(r'[^0-9]', '', shares_str))
            total_q4 += shares_num
    return total_q4


def compute_percentage(part: int, whole: int) -> str:
    pct = part / whole * 100
    # Round to one decimal as in the expected answer (23.5%)
    pct_rounded = round(pct, 1)
    return f"{pct_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage and write to output file")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Raw scenario and table text (taken from the prompt description)
    scenario_text = (
        "five-year performance comparison 2013 the following graph provides an indicator of cumulative total shareholder "
        "returns for the corporation as compared to the peer group index ( described above ) , the dj trans , and the s&p 500 . "
        "the graph assumes that $ 100 was invested in the common stock of union pacific corporation and each index on december 31 , 2009 and that all dividends were reinvested . "
        "the information below is historical in nature and is not necessarily indicative of future performance . "
        "purchases of equity securities 2013 during 2014 , we repurchased 33035204 shares of our common stock at an average price of $ 100.24 . "
        "the following table presents common stock repurchases during each month for the fourth quarter of 2014 : period total number of shares purchased [a] average price paid per share total number of shares purchased as part of a publicly announced plan or program [b] maximum number of shares that may yet be purchased under the plan or program [b] ."
    )

    table_text = (
        "|period|total number ofsharespurchased[a]|averageprice paidpershare|total number of sharespurchased as part of apublicly announcedplan or program [b]|maximum number ofshares that may yetbe purchased under the planor program [b]|\n"
        "|-|-|-|-|-|\n"
        "|oct . 1 through oct . 31|3087549|$ 107.59|3075000|92618000|\n"
        "|nov . 1 through nov . 30|1877330|119.84|1875000|90743000|\n"
        "|dec . 1 through dec . 31|2787108|116.54|2786400|87956600|\n"
        "|total|7751987|$ 113.77|7736400|n/a|"
    )

    yearly_total_shares = extract_total_shares_repurched_from_scenario(scenario_text)
    q4_shares = extract_q4_shares_from_table(table_text)

    answer = compute_percentage(q4_shares, yearly_total_shares)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
