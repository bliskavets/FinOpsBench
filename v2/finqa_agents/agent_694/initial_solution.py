import argparse
import re
import textwrap

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_notional_amounts(text: str):
    """Return the 2012 and 2011 notional amounts (in billions) for FX hedges.

    The narrative sentence we need to parse typically looks like::

        "The aggregate notional amount of our outstanding foreign currency
        hedges at December 31, 2012 and 2011 was $ 1.3 billion and $ 1.7
        billion."

    Unfortunately, real SEC text can contain arbitrary whitespace, line-breaks
    or even miss the leading "$" sign.  We therefore use a *very* tolerant
    regular-expression strategy:

    1.  First, find the *sentence* that talks about "aggregate notional amount"
        **and** "foreign currency hedges".
    2.  Inside that sentence, extract the first **two** occurrences of a number
        followed by the word "billion" or "million" (case-insensitive).
    3.  Convert the captured numbers to a *common* scale – we choose **billions**.
    4.  By wording, the *first* number is 2012, the *second* is 2011.
    """

    # Normalise whitespace to simplify the regex work that follows.
    clean_text = re.sub(r"\s+", " ", text.lower())

    # 1️⃣  Locate the relevant sentence -------------------------------------------------
    sent_pat = re.compile(
        r"[^.]*aggregate notional amount[^.]*foreign currency hedges[^.]*\."
    )
    m_sent = sent_pat.search(clean_text)
    if not m_sent:
        raise ValueError("Could not find the FX-hedge notional sentence.")
    sentence = m_sent.group(0)

    # 2️⃣  Extract the two numerical amounts -------------------------------------------
    #    We capture *any* number (int or float) that is optionally preceded by a
    #    dollar sign and followed by 'billion' **or** 'million'.
    amt_pat = re.compile(r"\$?\s*([0-9]+(?:\.[0-9]+)?)\s*(billion|million)")
    amounts_raw = [(float(num), unit) for num, unit in amt_pat.findall(sentence)]

    if len(amounts_raw) < 2:
        raise ValueError(
            f"Expected at least 2 amounts in the sentence, found {amounts_raw}"
        )

    # 3️⃣  Put both numbers on a *billions* scale --------------------------------------
    def to_billions(value: float, unit: str) -> float:
        return value if unit == "billion" else value / 1000.0  # million → billion

    amounts_billions = [to_billions(v, u) for v, u in amounts_raw[:2]]
    amount_2012, amount_2011 = amounts_billions[0], amounts_billions[1]
    return amount_2012, amount_2011


def percentage_change(new: float, old: float) -> float:
    """Return percentage change from *old* → *new*."""
    return (new - old) / old * 100.0


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # The *only* information we are officially allowed to hard-code at this
    # stage is the *scenario description* supplied in the task statement.
    scenario_text = textwrap.dedent(
        """
        until the hedged transaction is recognized in earnings .
        changes in the fair value of the derivatives that are attributable to the ineffective portion of the hedges , or of derivatives that are not considered to be highly effective hedges , if any , are immediately recognized in earnings .
        the aggregate notional amount of our outstanding foreign currency hedges at december 31 , 2012 and 2011 was $ 1.3 billion and $ 1.7 billion .
        the aggregate notional amount of our outstanding interest rate swaps at december 31 , 2012 and 2011 was $ 503 million and $ 450 million .
        derivative instruments did not have a material impact on net earnings and comprehensive income during 2012 , 2011 , and 2010 .
        substantially all of our derivatives are designated for hedge accounting .
        see note 15 for more information on the fair value measurements related to our derivative instruments .
        stock-based compensation 2013 compensation cost related to all share-based payments including stock options and restricted stock units is measured at the grant date based on the estimated fair value of the award .
        we generally recognize the compensation cost ratably over a three-year vesting period .
        income taxes 2013 we periodically assess our tax filing exposures related to periods that are open to examination .
        based on the latest available information , we evaluate our tax positions to determine whether the position will more likely than not be sustained upon examination by the internal revenue service ( irs ) .
        if we cannot reach a more-likely-than-not determination , no benefit is recorded .
        if we determine that the tax position is more likely than not to be sustained , we record the largest amount of benefit that is more likely than not to be realized when the tax position is settled .
        we record interest and penalties related to income taxes as a component of income tax expense on our statements of earnings .
        interest and penalties are not material .
        accumulated other comprehensive loss 2013 changes in the balance of accumulated other comprehensive loss , net of income taxes , consisted of the following ( in millions ) : postretirement benefit plan adjustments other , net accumulated comprehensive .
        """
    )

    # ---------------------------------------------------------------------
    # Execute the deterministic plan
    # ---------------------------------------------------------------------
    amount_2012, amount_2011 = extract_notional_amounts(scenario_text)
    pct_change = percentage_change(amount_2012, amount_2011)

    # The expected presentation rounds to one decimal place (−23.5%)
    answer = f"{pct_change:.1f}%"

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
