import argparse
import re

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_accrued_balances(text: str):
    """Return the 2016 and 2015 accrued balances for interest & penalties.

    The relevant disclosure sentence looks like::
        "our accrued balance for interest and penalties was $ 9.8 and $ 7.5 as of 30 september 2016 and 2015 , respectively."

    We locate that sentence (case-insensitive) and then grab the two dollar
    figures that immediately follow the word *was*.
    """

    # 1️⃣  Pull out the sentence mentioning the accrued balance
    sent_pattern = re.compile(
        r"accrued balance for interest and penalties[^.]*\.",
        flags=re.IGNORECASE | re.DOTALL,
    )
    sent_match = sent_pattern.search(text)
    if not sent_match:
        raise ValueError("Could not find the sentence with the accrued balances.")

    sentence = sent_match.group(0)

    # 2️⃣  Grab monetary amounts in that sentence (appear with a preceding $)
    amounts = re.findall(r"\$\s*([0-9]+(?:\.[0-9]+)?)", sentence)
    if len(amounts) < 2:
        raise ValueError("Expected at least two monetary amounts in the located sentence.")

    # By disclosure convention the first amount is 2016, the second is 2015
    bal_2016, bal_2015 = map(float, amounts[:2])
    return bal_2016, bal_2015


def pct_increase(new: float, old: float) -> float:
    """Return the percentage increase from *old* ➡ *new*, rounded to 2-dp."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage increase.")
    return round((new - old) / old * 100, 2)

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute % increase in accrued balance for interest and penalties (2015→2016)")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # The scenario narrative (condensed to the relevant fragment plus some context)
    scenario_text = (
        "the valuation allowance as of 30 september 2016 of $ 155.2 primarily related to the tax benefit on the federal capital loss carryforward of $ 48.0 , tax benefit of foreign loss carryforwards of $ 37.7 , and capital assets of $ 58.0 that were generated from the loss recorded on the exit from the energy-from-waste business in 2016 . "
        "interest and penalties related to unrecognized tax benefits are recorded as a component of income tax expense and totaled $ 2.3 in 2016 , $ ( 1.8 ) in 2015 , and $ 1.2 in 2014 . "
        "our accrued balance for interest and penalties was $ 9.8 and $ 7.5 as of 30 september 2016 and 2015 , respectively. ."
    )

    # Extract & compute
    bal_2016, bal_2015 = extract_accrued_balances(scenario_text)
    increase_pct = pct_increase(bal_2016, bal_2015)

    answer = f"{increase_pct}%"  # format exactly as expected
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
