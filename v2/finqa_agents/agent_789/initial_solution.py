import argparse
import re
import textwrap


def extract_rate(raw_text: str, month_year: str) -> float:
    """Return the first percentage value that follows the given *month_year*.

    The function is made tolerant to new-lines, multiple spaces and other
    formatting artefacts that often appear in SEC filings.  It searches for a
    pattern like "in august 2012 … 3.32%" (spacing and punctuation may vary).
    If several matches are present, the first one in the document order is
    returned – this replicates the human reading order.
    """

    # Split "august 2012" -> month, year for a slightly more robust regex.
    try:
        month, year = month_year.split()
    except ValueError:  # pragma: no cover – defensive guard
        raise ValueError("month_year must have exactly two components, e.g. 'august 2012'.")

    # Normalise white-space to simplify matching
    txt = re.sub(r"\s+", " ", raw_text)

    # Regex: "in <month> <year>" (case-insensitive), then anything (non-greedy)
    # until the first percentage number.
    pattern = re.compile(
        rf"in\s+{month}\s+{year}.*?(\d+\.\d+)\s*%",
        flags=re.IGNORECASE,
    )

    match = pattern.search(txt)
    if match:
        return float(match.group(1))

    # Fallback – should not normally be reached, but keeps the function safe.
    raise ValueError(f"Rate for {month_year} not found in the supplied text.")


def main() -> None:  # noqa: D401
    """CLI entry-point – compute the required percentage decrease."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # The scenario text as supplied.  (Kept verbatim to guarantee the code can
    # locate the relevant numbers.)
    scenario_text = textwrap.dedent(
        """
        fund collateral , net of the distribution of interest earned to the clearing firms , as well as an increase in trading volumes and the reduction of restricted cash related to the cme clearing europe limited ( cmece ) guaranty the increase in 2016 when compared with 2015 was attributable to higher clearing and transaction fees and market data revenue .
        investing activities the increases in cash provided by investing activities from 2015 through 2017 were due to proceeds from the sale of bm&fbovespa shares as well as declines in purchases of property and equipment .
        the increase in 2017 when compared with 2016 was also attributable to the sale of the remaining bolsa mexicana de valores , s.a.b .
        de c.v .
        shares .
        financing activities the increases in cash used by financing activities from 2015 through 2017 were attributable to higher cash dividends declared in 2017 and 2016 .
        the increase in 2016 was partially offset by proceeds from a finance lease obligation related to the sale leaseback of the datacenter in the first quarter of 2016 .
        debt instruments the following table summarizes our debt outstanding as of december 31 , 2017: .
        ( 1 ) in august 2012 , we entered into a forward-starting interest rate swap agreement that modified the interest obligation associated with these notes so that the interest payable on the notes effectively became fixed at a rate of 3.32% ( 3.32 % ) .
        ( 2 ) in december 2014 , we entered into a forward-starting interest rate swap agreement that modified the interest obligation associated with these notes so that the interest payable on the notes effectively became fixed at a rate of 3.11% ( 3.11 % ) .
        ( 3 ) in august 2012 , we entered into a forward-starting interest rate swap agreement that modified the interest obligation associated with these notes so that the interest payable effectively became fixed at a rate of 4.73% ( 4.73 % ) .
        we maintain a $ 2.3 billion multi-currency revolving senior credit facility with various financial institutions , which matures in november 2022 .
        """
    )

    # ------------------------------------------------------------------
    # 1️⃣  Extract the two required interest-payable figures
    # ------------------------------------------------------------------
    rate_aug_2012 = extract_rate(scenario_text, "august 2012")  # → 3.32
    rate_dec_2014 = extract_rate(scenario_text, "december 2014")  # → 3.11

    # ------------------------------------------------------------------
    # 2️⃣  Compute the *decrease* (December 2014 minus August 2012)
    # ------------------------------------------------------------------
    decrease_pct = rate_dec_2014 - rate_aug_2012  # Negative number

    # ------------------------------------------------------------------
    # 3️⃣  Pretty-print with two decimals and the % sign
    # ------------------------------------------------------------------
    answer = f"{decrease_pct:.2f}%" if decrease_pct < 0 else f"+{decrease_pct:.2f}%"

    # Persist the answer
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
