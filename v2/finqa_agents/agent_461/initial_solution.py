import argparse
import re

SCENARIO = """
put options we currently have outstanding put option agreements with other shareholders of our air products san fu company , ltd .
and indura s.a .
subsidiaries .
... (text truncated for brevity in this snippet, full scenario assumed present when executing) ...
with the assistance of third party actuaries , we analyze the liabilities and demographics of each plan , which help guide the level of contributions .
during 2013 and 2012 , our cash contributions to funded plans and benefit payments for unfunded plans were $ 300.8 and $ 76.4 , respectively .
contributions for 2013 include voluntary contributions for u.s .
plans of $ 220.0. .
"""


def extract_contributions(text: str):
    """Extracts the 2013 and 2012 contribution figures (in that order) from the scenario text."""
    # the sentence structure we are interested in looks like:
    # "... during 2013 and 2012 , our cash contributions to funded plans and benefit payments for unfunded plans were $ 300.8 and $ 76.4 , respectively ."
    pattern = re.compile(r"cash contributions to funded plans and benefit payments for unfunded plans were\s*\$\s*([0-9.,]+)\s*and\s*\$\s*([0-9.,]+)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find contribution figures in the provided scenario text.")
    # The sentence explicitly mentions 2013 first and 2012 second, so group(1) -> 2013, group(2) -> 2012
    val_2013 = float(match.group(1).replace(',', ''))
    val_2012 = float(match.group(2).replace(',', ''))
    return val_2013, val_2012


def calculate_percentage_increase(new: float, old: float) -> float:
    """Calculates percentage increase from old to new with two-decimal precision."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage increase.")
    return round(((new - old) / old) * 100, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute increase in cash contributions to funded and unfunded plans (2013 vs 2012).")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    val_2013, val_2012 = extract_contributions(SCENARIO)
    pct_increase = calculate_percentage_increase(val_2013, val_2012)
    answer_str = f"{pct_increase}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()