import argparse
import re
import textwrap

# ---------------------------------------------------------------------------
# Helper logic
# ---------------------------------------------------------------------------

def find_unrealized_gain_loss_2005(full_txt: str) -> int:
    """Return the unrealised gain / loss (cost – market value) for the
    available-for-sale securities at 31-Mar-2005.

    The disclosure in the scenario states that *“the cost of these securities
    approximates market value and was $ 4 218 000 at March 31 , 2005 …”*.
    Whenever the cost *approximates* market value, the unrealised gain/loss is
    trivially **0**.  We first check for the presence of that sentence.  If the
    sentence is not found (or its wording differs) we fall back to extracting
    both cost and market-value figures explicitly and compute the difference.
    """

    # 1️⃣  If the wording says cost ≈ market value → answer is 0
    approx_pattern = re.compile(
        r"cost\s+of\s+[^.]*?approximates\s+market\s+value[^.]*?march\s*31\s*,\s*2005",
        flags=re.IGNORECASE | re.DOTALL,
    )
    if approx_pattern.search(full_txt):
        return 0

    # 2️⃣  Otherwise extract *cost* and *market value* numbers for 2005.
    #     Example snippet:
    #     “… were approximately $ 29,669,000 and $ 29,570,000 at March 31 , 2005 …”
    num_pattern = re.compile(
        r"\$\s*([0-9,]+)\s*and\s*\$\s*([0-9,]+)\s*at\s*march\s*31\s*,\s*2005",
        flags=re.IGNORECASE,
    )
    m = num_pattern.search(full_txt)
    if not m:
        raise ValueError("Could not locate both cost and market-value figures for 2005.")

    cost, market = (int(x.replace(",", "")) for x in m.groups())
    return cost - market


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Compute unrealised gain/loss for AFS securities at 31-Mar-2005.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # Embed the scenario text verbatim so the script is self-contained
    scenario_txt = textwrap.dedent(
        """
        abiomed , inc .
        and subsidiaries notes to consolidated financial statements 2014 ( continued ) the calculation of diluted weighted-average shares outstanding for the fiscal years ended march 31 , 2004 , 2005 and 2006 excludes potential stock from unexercised stock options that have an exercise price below the average market price as shown below .
        year ended march 31 , potential dilutive shares from exercise of common stock options .

        |year ended march 31,|potential dilutive shares from exercise of common stock options|
        |-| -|
        |2004|222593|
        |2005|980147|
        |2006|577845|

        the calculation of diluted weighted average shares outstanding excludes unissued shares of common stock associated with outstanding stock options that have exercise prices greater than the average market price .
        for the fiscal years ending march 31 , 2004 , 2005 and 2006 , the weighted average number of these potential shares totaled 1908347 , 825014 and 1417130 shares , respectively .
        the calculation of diluted weighted average shares outstanding for these fiscal years also excludes warrants to purchase 400000 share of common stock issued in connection with the acquisition of intellectual property ( see note 5 ) .
        ( k ) cash and cash equivalents the company classifies any marketable security with a maturity date of 90 days or less at the time of purchase as a cash equivalent .
        at march 31 , 2005 and march 31 , 2006 , the company had restricted cash of approximately $ 97000 and $ 261000 , respectively , which are included in other assets at march 31 , 2005 and prepaid expenses and other current assets at march 31 , 2006 , respectively .
        this cash represents security deposits held in the company 2019s european banks for certain facility and auto leases .
        ( l ) marketable securities and long-term investments the company classifies any security with a maturity date of greater than 90 days at the time of purchase as marketable securities and classifies marketable securities with a maturity date of greater than one year from the balance sheet date as long-term investments based upon the ability and intent of the company .
        in accordance with statement of financial accounting standards ( sfas ) no .
        115 , accounting for certain investments in debt and equity securities , securities that the company has the positive intent and ability to hold to maturity are reported at amortized cost and classified as held-to-maturity securities .
        at march 31 , 2006 the held-to-maturity investment portfolio consisted primarily of government securities and corporate bonds with maturities of one year or less .
        the amortized cost , including interest receivable , and market value of held 2013to-maturity short-term marketable securities were approximately $ 29669000 and $ 29570000 at march 31 , 2005 , and $ 16901000 and $ 16866000 at march 31 , 2006 , respectively .
        the company has classified its portion of the investment portfolio consisting of corporate asset-backed securities as available-for 2013sale securities .
        the cost of these securities approximates market value and was $ 4218000 at march 31 , 2005 and $ 6102000 at march 31 , 2006 .
        principal payments of these available-for-sale securities are typically made on an expected pre-determined basis rather than on the longer contractual maturity date. .
        """
    )

    answer_int = find_unrealized_gain_loss_2005(scenario_txt)

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()  # pragma: no cover