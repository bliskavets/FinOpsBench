import argparse, re, sys, textwrap

def extract_redeemed_billion(text: str) -> float:
    """Return redeemed amount in billions as float."""
    m = re.search(r"redeemed approximately \$ *([\d,.]+) *billion", text, re.IGNORECASE)
    if not m:
        raise ValueError("Redeemed amount not found")
    # remove commas
    value = float(m.group(1).replace(',', ''))
    return value  # in billions


def extract_hedge_fund_remaining_million(table_text: str) -> float:
    """Return remaining hedge fund amount (fair value) in millions as float."""
    lines = [ln.strip() for ln in table_text.splitlines() if ln.strip().startswith('|')]
    for ln in lines:
        # find the hedge funds row. It may start with |hedge funds3|
        if ln.lower().startswith('|hedge funds'):
            parts = [p.strip() for p in ln.strip('|').split('|')]
            if len(parts) < 2:
                raise ValueError("Unexpected table format for hedge funds row")
            value_str = parts[1]
            # remove $ and any commas/spaces
            value_clean = value_str.replace('$', '').replace(',', '').strip()
            try:
                value = float(value_clean)
            except ValueError:
                # Sometimes the value may contain spaces between digits
                value = float(re.sub(r'[^0-9.]', '', value_clean))
            return value  # in millions
    raise ValueError("Hedge funds row not found")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The scenario text including the table as provided in the prompt.
    scenario = textwrap.dedent("""
    notes to consolidated financial statements investments in funds that calculate net asset value per share cash instruments at fair value include investments in funds that are valued based on the net asset value per share ( nav ) of the investment fund .
    the firm uses nav as its measure of fair value for fund investments when ( i ) the fund investment does not have a readily determinable fair value and ( ii ) the nav of the investment fund is calculated in a manner consistent with the measurement principles of investment company accounting , including measurement of the underlying investments at fair value .
    the firm 2019s investments in funds that calculate nav primarily consist of investments in firm-sponsored funds where the firm co-invests with third-party investors .
    the private equity , credit and real estate funds are primarily closed-end funds in which the firm 2019s investments are not eligible for redemption .
    distributions will be received from these funds as the underlying assets are liquidated and it is estimated that substantially all of the underlying assets of existing funds will be liquidated over the next seven years .
    the firm continues to manage its existing funds taking into account the transition periods under the volcker rule of the u.s .
    dodd-frank wall street reform and consumer protection act ( dodd-frank act ) , although the rules have not yet been finalized .
    the firm 2019s investments in hedge funds are generally redeemable on a quarterly basis with 91 days 2019 notice , subject to a maximum redemption level of 25% ( 25 % ) of the firm 2019s initial investments at any quarter-end .
    the firm currently plans to comply with the volcker rule by redeeming certain of its interests in hedge funds .
    the firm redeemed approximately $ 1.06 billion of these interests in hedge funds during the year ended december 2012 .
    the table below presents the fair value of the firm 2019s investments in , and unfunded commitments to , funds that calculate nav. .

    ----
    Table:

    |in millions|as of december 2012 fair value of investments|as of december 2012 unfunded commitments|as of december 2012 fair value of investments|unfunded commitments|
    |-|-|-|-|-|
    |private equity funds1|$ 7680|$ 2778|$ 8074|$ 3514|
    |credit funds2|3927|2843|3596|3568|
    |hedge funds3|2167|2014|3165|2014|
    |real estatefunds4|2006|870|1531|1613|
    |total|$ 15780|$ 6491|$ 16366|$ 8695|
    ----
    """)

    # Split out the table portion (between the lines with 'Table:' and '----' after the table)
    table_start = scenario.find('|in millions')
    table_end = scenario.rfind('----')
    if table_start == -1 or table_end == -1:
        raise ValueError("Table markers not found in scenario text")
    table_text = scenario[table_start:table_end]

    redeemed_bil = extract_redeemed_billion(scenario)  # in billions
    redeemed_mil = redeemed_bil * 1000  # convert to millions

    remaining_mil = extract_hedge_fund_remaining_million(table_text)

    percentage = redeemed_mil / remaining_mil * 100
    answer = f"{percentage:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()