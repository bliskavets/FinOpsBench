import argparse
import re


def extract_rent_expenses(text: str):
    """Extract rent expenses for 2012 and 2013 from the narrative text.

    The narrative sentence looks like::
        the company incurred total rent expense of $ 94 million , $ 89 million and $ 76 million in fiscal 2013 , 2012 and 2011 , respectively .

    The amounts always appear in the order 2013, 2012, 2011.  We capture the
    three dollar‐amounts that precede the words "in fiscal" and return the
    first two (2013 and 2012).
    """
    # 1️⃣  Grab the sentence that contains the phrase "total rent expense".
    sentence_match = re.search(r"total rent expense[^.]*\.", text, flags=re.IGNORECASE)
    if not sentence_match:
        raise ValueError("Could not locate the rent-expense sentence in the text.")

    sentence = sentence_match.group(0)

    # 2️⃣  Extract all dollar amounts (in millions) that appear before the period.
    amounts = re.findall(r"\$\s*([\d.]+)\s*million", sentence, flags=re.IGNORECASE)
    if len(amounts) < 2:
        raise ValueError("Found fewer than two rent-expense figures in the sentence.")

    # According to the disclosure, the order is 2013, 2012, 2011.
    expense_2013 = float(amounts[0])
    expense_2012 = float(amounts[1])
    return expense_2012, expense_2013


def calculate_percent_increase(old: float, new: float) -> float:
    """Return percent increase from *old* to *new* (as a float, not formatted)."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percent increase in rent expense from 2012 to 2013.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # For the initial solution we embed the narrative text verbatim because
    # later pipeline stages will replace direct access to the table with
    # database + tools abstractions.
    scenario_text = (
        "visa inc .\n"
        "notes to consolidated financial statements 2014 ( continued ) september 30 , 2013 market condition is based on the company 2019s total shareholder return ranked against that of other companies that are included in the standard & poor 2019s 500 index .\n"
        "the fair value of the performance- based shares , incorporating the market condition , is estimated on the grant date using a monte carlo simulation model .\n"
        "the grant-date fair value of performance-based shares in fiscal 2013 , 2012 and 2011 was $ 164.14 , $ 97.84 and $ 85.05 per share , respectively .\n"
        "earned performance shares granted in fiscal 2013 and 2012 vest approximately three years from the initial grant date .\n"
        "earned performance shares granted in fiscal 2011 vest in two equal installments approximately two and three years from their respective grant dates .\n"
        "all performance awards are subject to earlier vesting in full under certain conditions .\n"
        "compensation cost for performance-based shares is initially estimated based on target performance .\n"
        "it is recorded net of estimated forfeitures and adjusted as appropriate throughout the performance period .\n"
        "at september 30 , 2013 , there was $ 15 million of total unrecognized compensation cost related to unvested performance-based shares , which is expected to be recognized over a weighted-average period of approximately 1.0 years .\n"
        "note 17 2014commitments and contingencies commitments .\n"
        "the company leases certain premises and equipment throughout the world with varying expiration dates .\n"
        "the company incurred total rent expense of $ 94 million , $ 89 million and $ 76 million in fiscal 2013 , 2012 and 2011 , respectively .\n"
        "future minimum payments on leases , and marketing and sponsorship agreements per fiscal year , at september 30 , 2013 , are as follows: .\n"
    )

    expense_2012, expense_2013 = extract_rent_expenses(scenario_text)
    percent_increase = calculate_percent_increase(expense_2012, expense_2013)

    # Visa rounds to one decimal place in similar contexts; we follow suit.
    answer = f"{percent_increase:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
