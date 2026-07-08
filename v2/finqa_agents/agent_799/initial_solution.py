import argparse
import re

SCENARIO_TEXT = """
performance graph the performance graph below shows the five-year cumulative total stockholder return on applied common stock during the period from october 28 , 2007 through october 28 , 2012 .
this is compared with the cumulative total return of the standard & poor 2019s 500 stock index and the rdg semiconductor composite index over the same period .
the comparison assumes $ 100 was invested on october 28 , 2007 in applied common stock and in each of the foregoing indices and assumes reinvestment of dividends , if any .
dollar amounts in the graph are rounded to the nearest whole dollar .
the performance shown in the graph represents past performance and should not be considered an indication of future performance .
comparison of 5 year cumulative total return* among applied materials , inc. , the s&p 500 index and the rdg semiconductor composite index * $ 100 invested on 10/28/07 in stock or 10/31/07 in index , including reinvestment of dividends .
indexes calculated on month-end basis .
copyright a9 2012 s&p , a division of the mcgraw-hill companies inc .
all rights reserved. .

----
Table:

||10/28/2007|10/26/2008|10/25/2009|10/31/2010|10/30/2011|10/28/2012|
|-|-|-|-|-|-|-|
|applied materials|100.00|61.22|71.06|69.23|72.37|62.92|
|s&p 500 index|100.00|63.90|70.17|81.76|88.37|101.81|
|rdg semiconductor composite index|100.00|54.74|68.59|84.46|91.33|82.37|
----

dividends during fiscal 2012 , applied 2019s board of directors declared three quarterly cash dividends in the amount of $ 0.09 per share each and one quarterly cash dividend in the amount of $ 0.08 per share .
during fiscal 2011 , applied 2019s board of directors declared three quarterly cash dividends in the amount of $ 0.08 per share each and one quarterly cash dividend in the amount of $ 0.07 per share .
during fiscal 2010 , applied 2019s board of directors declared three quarterly cash dividends in the amount of $ 0.07 per share each and one quarterly cash dividend in the amount of $ 0.06 .
dividends declared during fiscal 2012 , 2011 and 2010 amounted to $ 438 million , $ 408 million and $ 361 million , respectively .
applied currently anticipates that it will continue to pay cash dividends on a quarterly basis in the future , although the declaration and amount of any future cash dividends are at the discretion of the board of directors and will depend on applied 2019s financial condition , results of operations , capital requirements , business conditions and other factors , as well as a determination that cash dividends are in the best interests of applied 2019s stockholders .
10/28/07 10/26/08 10/25/09 10/31/10 10/30/11 10/28/12 applied materials , inc .
s&p 500 rdg semiconductor composite .
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def word_to_int(word: str) -> int:
    """Convert textual number (e.g., 'three') to its integer value (3)."""
    mapping = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
    }
    return mapping[word.lower()]


# ---------------------------------------------------------------------------
# Core extraction logic
# ---------------------------------------------------------------------------

def extract_per_share_dividend_total(text: str) -> float:
    """Return the SUM of all per-share dividends (USD) declared for fiscal 2012.

    The 10-K sentence has the pattern:
    "three quarterly cash dividends in the amount of $ 0.09 per share each and
    one quarterly cash dividend in the amount of $ 0.08 per share."

    We look for <word> quarterly … $ <amount> and multiply appropriately.
    """

    # Use DOTALL so that the `[^$]*?` section can span newlines (if any)
    pattern = re.compile(
        r"(one|two|three|four|five|six|seven|eight|nine|ten)\s+quarterly[^$]*?\$\s*([0-9]+\.[0-9]+)",
        flags=re.IGNORECASE | re.DOTALL,
    )

    total = 0.0
    for word, amount_str in pattern.findall(text):
        count = word_to_int(word)
        amount = float(amount_str)
        total += count * amount

    if total == 0.0:
        raise ValueError("Failed to locate any per-share dividend declarations for 2012")

    return total


def extract_total_dividends_amount(text: str) -> float:
    """Extract the aggregate dividends declared for fiscal 2012 (in millions USD)."""
    match = re.search(
        r"dividends declared during fiscal\s+2012[^$]*?\$\s*([0-9]+)\s*million",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        raise ValueError("Could not parse the total dividends amount for 2012 (in millions)")
    return float(match.group(1))


def compute_shares_outstanding_millions(text: str) -> float:
    """Compute shares outstanding (in millions) used to pay 2012 dividends.

    Formula: shares = total_dividends_millions / per_share_dividends_dollars
    """
    per_share_total_dollars = extract_per_share_dividend_total(text)
    total_dividends_millions = extract_total_dividends_amount(text)

    shares_millions = total_dividends_millions / per_share_total_dollars
    # The SEC normally rounds to one decimal place, emulate that.
    return round(shares_millions, 1)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the number of common shares (in millions) for which dividends were paid in 2012.")
    parser.add_argument("--output", required=True, help="Path to the output answer file")
    args = parser.parse_args()

    answer_value = compute_shares_outstanding_millions(SCENARIO_TEXT)

    with open(args.output, "w") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()