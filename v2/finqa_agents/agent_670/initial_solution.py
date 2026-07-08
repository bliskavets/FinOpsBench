import argparse
import re

SCENARIO_DESCRIPTION = """
notes to consolidated financial statements 2014 ( continued ) the weighted average grant-date fair value of share awards granted in the years ended may 31 , 2007 and 2006 was $ 45 and $ 36 , respectively .
the total fair value of share awards vested during the years ended may 31 , 2008 , 2007 and 2006 was $ 4.1 million , $ 1.7 million and $ 1.4 million , respectively .
we recognized compensation expenses for restricted stock of $ 5.7 million , $ 2.7 million , and $ 1.6 million in the years ended may 31 , 2008 , 2007 and 2006 .
as of may 31 , 2008 , there was $ 15.2 million of total unrecognized compensation cost related to unvested restricted stock awards that is expected to be recognized over a weighted average period of 2.9 years .
employee stock purchase plan we have an employee stock purchase plan under which the sale of 2.4 million shares of our common stock has been authorized .
employees may designate up to the lesser of $ 25 thousand or 20% ( 20 % ) of their annual compensation for the purchase of stock .
for periods prior to october 1 , 2006 , the price for shares purchased under the plan was the lower of 85% ( 85 % ) of the market value on the first day or the last day of the quarterly purchase period .
with the quarterly purchase period beginning on october 1 , 2006 , the price for shares purchased under the plan is 85% ( 85 % ) of the market value on the last day of the quarterly purchase period ( the 201cpurchase date 201d ) .
at may 31 , 2008 , 0.7 million shares had been issued under this plan , with 1.7 million shares reserved for future issuance .
the weighted average grant-date fair value of each designated share purchased under this plan was $ 6 , $ 8 and $ 8 in the years ended may 31 , 2008 , 2007 and 2006 , respectively .
for the quarterly purchases after october 1 , 2006 , the fair value of each designated share purchased under the employee stock purchase plan is based on the 15% ( 15 % ) discount on the purchase date .
for purchases prior to october 1 , 2006 , the fair value of each designated share purchased under the employee stock purchase plan was estimated on the date of grant using the black-scholes valuation model using the following weighted average assumptions: .
"""


def extract_2008_compensation(description: str) -> float:
    """Return the 2008 compensation expense for restricted stock (millions).

    The sentence of interest looks like::
        "we recognized compensation expenses for restricted stock of
         $ 5.7 million , $ 2.7 million , and $ 1.6 million in the years ended
         may 31 , 2008 , 2007 and 2006 ."

    The amounts are listed in chronological order (2008, 2007, 2006).
    We grab the substring that starts with "compensation expenses" and ends
    at the following period, extract all dollar-million numbers inside it
    and pick the *first* one.
    """
    # 1️⃣  isolate the sentence which contains the figures
    match_sentence = re.search(
        r"compensation expenses[^.]+\.", description, re.IGNORECASE | re.MULTILINE
    )
    if not match_sentence:
        raise ValueError("Target sentence not found in description.")

    sentence = match_sentence.group(0)

    # 2️⃣  extract all "$ <number> million" occurrences within that sentence
    amounts = re.findall(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", sentence)
    if len(amounts) < 1:
        raise ValueError("Unable to extract dollar amounts from the sentence.")

    # First amount corresponds to fiscal 2008
    return float(amounts[0])


def compute_twenty_percent(amount_million: float) -> float:
    """Compute 20 % of the amount in millions, rounded to 2 decimals."""
    return round(amount_million * 0.20, 2)


def format_answer(amount_million: float) -> str:
    """Format amount as “$ X.XX million” (two-decimal precision)."""
    return f"$ {amount_million:.2f} million"


def main():
    parser = argparse.ArgumentParser(description="Initial deterministic solution")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    comp_2008 = extract_2008_compensation(SCENARIO_DESCRIPTION)
    twenty_percent = compute_twenty_percent(comp_2008)
    answer = format_answer(twenty_percent)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
