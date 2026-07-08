import argparse, re, textwrap, json

def extract_interest_rates(table_text: str):
    """Parse the table chunk and return dict {year: rate(float)} for risk-free interest rate."""
    # Find the row that starts with the keyword (strip pipes and spaces)
    rates = {}
    for line in table_text.splitlines():
        line_stripped = line.strip()
        if not line_stripped.startswith('|'):
            continue
        # remove leading and trailing pipe, then split
        parts = [p.strip() for p in line_stripped.strip('|').split('|')]
        if len(parts) < 4:
            continue
        header = parts[0].lower()
        if 'risk-free interest rate' in header:
            # parts[1] -> 2004, parts[2] -> 2003, parts[3] -> 2002
            year_cols = {2004: parts[1], 2003: parts[2], 2002: parts[3]}
            for y, txt in year_cols.items():
                # search for first number (could contain % and parentheses)
                m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%", txt)
                if m:
                    rates[y] = float(m.group(1))
            break  # we already processed the needed row
    return rates


def compute_percent_change(old: float, new: float) -> float:
    """Return percent change from old to new."""
    return (new - old) / old * 100.0


def main():
    scenario_table = textwrap.dedent(
        """
        ||2004|2003|2002|
        |-|-|-|-|
        |approximate risk-free interest rate|4.23% ( 4.23 % )|4.00% ( 4.00 % )|4.53% ( 4.53 % )|
        |expected life of option grants|4 years|4 years|5 years|
        |expected volatility of underlying stock ( the company plan )|80.6% ( 80.6 % )|86.6% ( 86.6 % )|92.3% ( 92.3 % )|
        |expected volatility of underlying stock ( atc mexico and atc south america plans )|n/a|n/a|n/a|
        |expected dividends|n/a|n/a|n/a|
        """
    )

    rates = extract_interest_rates(scenario_table)
    if 2003 not in rates or 2004 not in rates:
        raise ValueError("Failed to parse interest rates for needed years.")

    change_pct = compute_percent_change(rates[2003], rates[2004])
    # Round to one decimal place per the example answer formatting
    answer = f"{round(change_pct, 1)}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
