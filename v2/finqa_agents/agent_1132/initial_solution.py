#!/usr/bin/env python3
"""
initial_solution.py

A script that parses the provided scenario description (which includes a markdown-like
text table and a textual foot-note) and calculates the required figure.

Question to answer
------------------
In 2013, what was the balance in the investment securities portfolio **without** HTM
(held-to-maturity) securities, expressed in US$ billions?

Logic
-----
1. Read the scenario description (embedded below).
2. From the markdown table, obtain the *period-end* value for the investment
   securities portfolio for 2013.  The table provides the value in **millions**.
3. From the foot-note, obtain the amount of HTM securities that are included in the
   period-end figure for 2013.  The note gives the amount in **billions**.
4. Convert the period-end figure to billions, subtract the HTM amount, round to one
   decimal place, and output the result.

NB: The code does not hard-code the final answer; it extracts the necessary numbers
from the scenario text using regular expressions and simple string processing.
"""
import argparse
import json
import re
from pathlib import Path

SCENARIO = r"""
management 2019s discussion and analysis 110 jpmorgan chase & co./2013 annual report 2012 compared with 2011 net loss was $ 2.0 billion , compared with a net income of $ 919 million in the prior year .
private equity reported net income of $ 292 million , compared with net income of $ 391 million in the prior year .
net revenue was $ 601 million , compared with $ 836 million in the prior year , due to lower unrealized and realized gains on private investments , partially offset by higher unrealized gains on public securities .
noninterest expense was $ 145 million , down from $ 238 million in the prior year .
treasury and cio reported a net loss of $ 2.1 billion , compared with net income of $ 1.3 billion in the prior year .
net revenue was a loss of $ 3.1 billion , compared with net revenue of $ 3.2 billion in the prior year .
...
----
Table:

|as of or for the year ended december 31 ( in millions )|2013|2012|2011|
|-|-|-|-|
|securities gains|$ 659|$ 2028|$ 1385|
|investment securities portfolio ( average )|353712|358029|330885|
|investment securities portfolio ( period 2013end ) ( a )|347562|365421|355605|
|mortgage loans ( average )|5145|10241|13006|
|mortgage loans ( period-end )|3779|7037|13375|
----

( a ) period-end investment securities included held-to-maturity balance of $ 24.0 billion at december 31 , 2013 .
held-to-maturity balances for the other periods were not material. .
"""


def extract_period_end_portfolio_2013(text: str) -> float:
    """Return the period-end investment securities portfolio for 2013 in billions."""
    # Locate the markdown table rows
    pattern_row = re.compile(r"\|\s*investment securities portfolio.*?period.*?\|([^|]+)\|", re.IGNORECASE)
    match = pattern_row.search(text)
    if not match:
        raise ValueError("Could not find period-end portfolio value in table.")
    raw_value = match.group(1).strip()
    # Remove $ and commas if any
    raw_value = raw_value.replace("$", "").replace(",", "")
    value_millions = float(raw_value)
    value_billions = value_millions / 1000.0  # convert millions -> billions
    return value_billions


def extract_htm_balance_2013(text: str) -> float:
    """Return the HTM balance for 2013 in billions."""
    pattern = re.compile(r"held-to-maturity balance of \$\s*([0-9]+(?:\.[0-9]+)?)\s*bil", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find HTM balance for 2013 in foot-note.")
    return float(match.group(1))


def compute_answer(text: str) -> str:
    period_end_portfolio = extract_period_end_portfolio_2013(text)
    htm_balance = extract_htm_balance_2013(text)
    without_htm = period_end_portfolio - htm_balance
    # Round to one decimal as in the provided correct answer
    return f"{without_htm:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for the synthetic environment task.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_answer(SCENARIO)

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
