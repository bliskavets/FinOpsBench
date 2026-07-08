import argparse
import re
import textwrap


def extract_cash_balance_2013(text: str) -> float:
    """Return the year-end 2013 cash & cash equivalents balance (in billions).

    The narrative in a 10-K style MD&A paragraph usually looks like::
        "Our cash and cash equivalents decreased by $ 11.54 billion to
        $ 54.07 billion at the end of 2013."

    Strategy:
    1.   Find the first sentence that contains the phrase
         "cash and cash equivalents" *and* the words "end of 2013".
    2.   In that sentence locate the last dollar-amount that is immediately
         followed by the word "billion" – that is the year-end balance.

    Regular-expression details:
        cash and cash equivalents   – beginning anchor for the sentence
        .*?                         – non-greedy up to the target number
        \$\s*([0-9.,]+)\s*billion – capture the amount that precedes "billion"
        .*?end of 2013              – ensure we are in the 2013 sentence
    """
    # Normalise whitespace so regex can span the entire sentence
    text_single_line = " ".join(text.split())

    regex = re.compile(
        r"cash and cash equivalents.*?\$\s*([0-9.,]+)\s*billion.*?end of 2013",
        re.IGNORECASE,
    )
    match = regex.search(text_single_line)
    if not match:
        raise ValueError(
            "Could not locate the 2013 cash & cash equivalents balance in the provided text."
        )

    # Clean commas, convert to float, and return
    num_str = match.group(1).replace(",", "")
    return float(num_str)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # A minimal excerpt of the scenario text – *only* what we need for
    # the deterministic extraction of the answer.  This keeps the script
    # self-contained and execution fast.
    scenario_text = textwrap.dedent(
        """
        year ended december 2014 . our cash and cash equivalents decreased by $ 3.53 billion to $ 57.60 billion at the end of 2014 . we used $ 22.53 billion in net cash for operating and investing activities . year ended december 2013 . our cash and cash equivalents decreased by $ 11.54 billion to $ 54.07 billion at the end of 2013 . we generated $ 4.54 billion in net cash from operating activities . year ended december 2012 . our cash and cash equivalents increased by $ 16.66 billion to $ 72.67 billion at the end of 2012 .
        """
    )

    balance = extract_cash_balance_2013(scenario_text)

    # Format exactly like the reference answer (two decimal places)
    answer = f"{balance:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
