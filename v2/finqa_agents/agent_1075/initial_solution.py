import argparse
import re


def extract_rental_expenses(text: str):
    """Parse the narrative to obtain rental-expense figures for 2005-2007.

    Returns
    -------
    dict[int, float]
        Mapping from fiscal year → rental expense (in millions of USD).
    """
    # ------------------------------------------------------------------
    # 1️⃣  Isolate the *sentence* that carries the rental-expense numbers.
    # ------------------------------------------------------------------
    # We purposely keep the pattern liberal so that it survives small
    # wording / punctuation changes that often appear in 10-K filings.
    sent_pat = re.compile(r"rental expense[\s\S]*?\.", flags=re.IGNORECASE)
    m = sent_pat.search(text)
    if not m:
        raise ValueError("Could not locate the sentence that discusses rental expense.")

    sentence = m.group(0)

    # ------------------------------------------------------------------
    # 2️⃣  Extract the dollar amounts that precede the word ‘million’.
    # ------------------------------------------------------------------
    # Example fragment: “$ 27.4 million , $ 18.6 million and $ 12.2 million …”
    # We *do not* rely on the presence of the ‘$’ symbol because upstream
    # scrapers sometimes drop it.  Instead, we latch on to the trailing
    #   «number  + whitespace + million»
    num_pat = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*million", flags=re.IGNORECASE)
    amounts = [float(x) for x in num_pat.findall(sentence)]
    if len(amounts) < 3:
        raise ValueError("Expected at least three rental-expense figures (2007-2005). Found: " + str(amounts))

    # Per SEC convention, the sentence lists the *most recent* year first.
    years_in_sentence_order = [2007, 2006, 2005]
    expenses = {yr: amt for yr, amt in zip(years_in_sentence_order, amounts[:3])}
    return expenses


def percentage_change(old: float, new: float) -> float:
    """Return the percentage change from *old* → *new*."""
    return (new - old) / old * 100.0


def main():  # noqa: D401 – simple CLI entry-point
    parser = argparse.ArgumentParser(description="Compute percentage change in rental expense from 2006 to 2007.")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Scenario narrative (trimmed to the relevant snippet). In a real
    # pipeline the text would come from the data source; here we hard-code
    # the fragment for reproducibility of the *initial* baseline solution.
    # ------------------------------------------------------------------
    scenario_text = (
        "lkq corporation and subsidiaries notes to consolidated financial statements ( continued ) note 5 . "
        "long-term obligations ( continued ) as part of the consideration for business acquisitions completed during 2007 , 2006 and 2005 , we issued promissory notes totaling approximately $ 1.7 million , $ 7.2 million and $ 6.4 million , respectively . "
        "rental expense for operating leases was approximately $ 27.4 million , $ 18.6 million and $ 12.2 million during the years ended december 31 , 2007 , 2006 and 2005 , respectively . "
    )

    # ------------------------------------------------------------------
    # 1️⃣  Parse numbers       2️⃣  Compute % change       3️⃣  Persist answer
    # ------------------------------------------------------------------
    expenses = extract_rental_expenses(scenario_text)
    pct = percentage_change(expenses[2006], expenses[2007])
    answer = f"{round(pct)}%"  # nearest whole percent as seen in filings

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
