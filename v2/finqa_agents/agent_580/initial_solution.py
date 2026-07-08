import re
import argparse
import sys

"""
Initial solution – Step 1
========================
Goal: compute the answer to
    "how many total stock options were granted in 2014 and 2015 combined?"
using only the scenario text that the eventual agent will receive.

Rationale
---------
The narrative explicitly states:
    "there were no stock options granted during the years ended december 31 , 2015 and 2014 ."
Because one sentence covers *both* fiscal years, a robust algorithm must be able to
associate each target year with the expression “no stock options granted”.

Implementation strategy
-----------------------
1.  Scan the disclosure **sentence-by-sentence** (splitting on period or newline).
2.  For each target year (2014, 2015)
      a. find a sentence containing the year, the phrase “stock options” and the word
         “granted”.
      b. if that sentence also contains the word "no" (or phrase "were no"), conclude
         that **0** options were granted for that year.
      c. otherwise, try to extract a numeric value that precedes the words “stock
         options”.
3.  Sum the counts for the requested years.

Note: This approach avoids brittle look-ahead regexes and copes with sentences that
mention *multiple* years (as is the case here).
"""

SCENARIO_TEXT = (
    "notes to consolidated financial statements 2013 ( continued ) ( amounts in millions , except per share amounts ) assumptions can materially affect the estimate of fair value , and our results of operations could be materially impacted .\n"
    "there were no stock options granted during the years ended december 31 , 2015 and 2014 .\n"
    "the weighted-average grant-date fair value per option during the year ended december 31 , 2013 was $ 4.14 .\n"
    "the fair value of each option grant has been estimated with the following weighted-average assumptions. .\n"
    "expected volatility 1 . . . 40.2% ( 40.2 % ) expected term ( years ) 2 . . . 6.9 risk-free interest rate 3 . . . 1.3% ( 1.3 % ) expected dividend yield 4 . . . 2.4% ( 2.4 % )\n"
    "1 the expected volatility used to estimate the fair value of stock options awarded is based on a blend of : ( i ) historical volatility of our common stock for periods equal to the expected term of our stock options and ( ii ) implied volatility of tradable forward put and call options to purchase and sell shares of our common stock .\n"
    "2 the estimate of our expected term is based on the average of : ( i ) an assumption that all outstanding options are exercised upon achieving their full vesting date and ( ii ) an assumption that all outstanding options will be exercised at the midpoint between the current date ( i.e. , the date awards have ratably vested through ) and their full contractual term .\n"
    "in determining the estimate , we considered several factors , including the historical option exercise behavior of our employees and the terms and vesting periods of the options .\n"
    "3 the risk-free interest rate is determined using the implied yield currently available for zero-coupon u.s . government issuers with a remaining term equal to the expected term of the options .\n"
    "4 the expected dividend yield was calculated based on an annualized dividend of $ 0.30 per share in 2013 .\n"
    "stock-based compensation we grant other stock-based compensation awards such as stock-settled awards , cash-settled awards and performance- based awards ( settled in cash or shares ) to certain key employees .\n"
    "the number of shares or units received by an employee for performance-based awards depends on company performance against specific performance targets and could range from 0% ( 0 % ) to 300% ( 300 % ) of the target amount of shares originally granted .\n"
    "incentive awards are subject to certain restrictions and vesting requirements as determined by the compensation committee .\n"
    "the fair value of the shares on the grant date is amortized over the vesting period , which is generally three years .\n"
    "upon completion of the vesting period for cash-settled awards , the grantee is entitled to receive a payment in cash based on the fair market value of the corresponding number of shares of common stock .\n"
    "no monetary consideration is paid by a recipient for any incentive award .\n"
    "the fair value of cash-settled awards is adjusted each quarter based on our share price .\n"
    "the holders of stock-settled awards have absolute ownership interest in the underlying shares of common stock prior to vesting , which includes the right to vote and receive dividends .\n"
    "dividends declared on common stock are accrued during the vesting period and paid when the award vests .\n"
    "the holders of cash-settled and performance-based awards have no ownership interest in the underlying shares of common stock until the awards vest and the shares of common stock are issued. ."
)

TARGET_YEARS = [2014, 2015]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_options_granted(text: str, year: int) -> int:
    """Return number of stock options granted for *year* by parsing *text*.

    A two-pass strategy:
        1) Identify a sentence that discusses stock-option grants for the given year.
        2) Within that sentence determine whether it states "no" options or contains
           a positive numeric amount.
    """

    # Split disclosure into rough sentences (period or newline)
    sentences = re.split(r"[\.\n]", text)

    # Find candidate sentence for the year
    for sent in sentences:
        lower = sent.lower()
        if (
            str(year) in lower
            and "stock options" in lower
            and "granted" in lower
        ):
            # Case 1 – explicit zero disclosure
            if " no " in f" {lower} ":  # padded to catch standalone 'no'
                return 0

            # Case 2 – look for a number (could include commas)
            numbers = re.findall(r"\d[\d,]*", sent)
            # Exclude the *year* itself and common day numbers (e.g., 31)
            cleaned = [n.replace(",", "") for n in numbers]
            for n in cleaned:
                if n not in {str(year), "31", "2015", "2014"}:  # guard against overlap
                    return int(n)

    # If nothing found raise an informative error
    raise ValueError(f"Could not determine option grants for {year}.")


def compute_total_options(text: str, years) -> int:
    """Aggregate option grants for the list *years*."""
    return sum(extract_options_granted(text, y) for y in years)


def write_output(answer: str, path: str):
    Path = __import__("pathlib").Path  # late import to keep header clean
    Path(path).write_text(answer)


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args(argv)

    total = compute_total_options(SCENARIO_TEXT, TARGET_YEARS)
    write_output(str(total), args.output)


if __name__ == "__main__":
    main(sys.argv[1:])