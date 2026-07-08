import re
import argparse
import textwrap

###############################################################################
# Helpers
###############################################################################

def _normalize_hyphenated_words(raw: str) -> str:
    """Join words that have been split across lines with a hyphen.

    The JPM annual-report text is OCR-extracted and therefore contains many
    occurrences of "secu- rities", "non-daily" → "non- daily", etc.  Such broken
    tokens make a *literal* regex search fail.  We therefore join any sequence
    of letters that is split as  "abc-  def" → "abcdef".
    """
    return re.sub(r"([A-Za-z]+)-\s+([A-Za-z]+)", r"\1\2", raw)


def extract_cash_collateral_millions(text: str) -> int:
    """Return the amount (in *millions*) of **cash collateral received**.

    Inside the table row labelled  ``nettingadjustment 2013 cash collateral
    received/paid`` we have a cell   "-65468 ( 65468 )".  The *parenthetical*
    figure is the amount *received* and is expressed in **millions**.  We
    capture that integer and return it as an ``int``.
    """
    row_pat = re.compile(
        r"nettingadjustment[^\n]*cash collateral received/paid[^\n]*",
        re.IGNORECASE,
    )
    m_row = row_pat.search(text)
    if not m_row:
        raise ValueError("Cash-collateral row not found")

    # First integer inside parentheses
    m_num = re.search(r"\(\s*([0-9]+)\s*\)", m_row.group(0))
    if not m_num:
        raise ValueError("Could not extract cash-collateral figure")
    return int(m_num.group(1))


def extract_liquid_securities_collateral_billions(text: str) -> float:
    """Return *liquid securities collateral received* (in **billions**).

    We look for the sentence fragment:
        "... had received and posted liquid securities collateral in the amount
        of $ 15.5 billion and $ 11.7 billion, respectively."

    After hyphen-normalisation the string ``liquid securities collateral`` is
    contiguous, making the regex straightforward.
    """
    pat = re.compile(
        r"received\s+and\s+posted\s+liquid\s+securities\s+collateral[^$]*\$\s*([0-9]+\.?[0-9]*)\s*billion",
        re.IGNORECASE,
    )
    m = pat.search(text)
    if not m:
        raise ValueError("Liquid-securities collateral sentence not found")
    return float(m.group(1))


def compute_total_collateral_dollars(raw_text: str) -> int:
    """Compute *total* collateral (all types) in **dollars**.

    Steps:
      1. Join hyphen-split words so our regexes match reliably.
      2. Extract cash collateral (mn USD) and convert → bn USD.
      3. Extract liquid securities collateral (bn USD).
      4. Sum and convert → whole dollars.
    """
    text = _normalize_hyphenated_words(raw_text)

    cash_collateral_mn = extract_cash_collateral_millions(text)
    cash_collateral_bn = cash_collateral_mn / 1_000.0  # 1,000 mn = 1 bn

    liquid_sec_collateral_bn = extract_liquid_securities_collateral_billions(text)

    total_bn = cash_collateral_bn + liquid_sec_collateral_bn
    total_dollars = int(round(total_bn * 1_000_000_000))
    return total_dollars

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute total collateral (all types) – 31 Dec 2009")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # The scenario text (would normally be read from file; in this synthetic
    # environment we inline it).
    scenario_text = textwrap.dedent(
        """
        jpmorgan chase & co./2009 annual report 181 the following table shows the current credit risk of derivative receivables after netting adjustments , and the current liquidity risk of derivative payables after netting adjustments , as of december 31 , 2009. .

        ----
        Table:

        |december 31 2009 ( in millions )|derivative receivables|derivative payables|
        |-|-|-|
        |gross derivative fair value|$ 1565518|$ 1519183|
        |nettingadjustment 2013 offsetting receivables/payables|-1419840 ( 1419840 )|-1419840 ( 1419840 )|
        |nettingadjustment 2013 cash collateral received/paid|-65468 ( 65468 )|-39218 ( 39218 )|
        |carrying value on consolidated balance sheets|$ 80210|$ 60125|
        ----

        in addition to the collateral amounts reflected in the table above , at december 31 , 2009 , the firm had received and posted liquid secu- rities collateral in the amount of $ 15.5 billion and $ 11.7 billion , respectively .
        the firm also receives and delivers collateral at the initiation of derivative transactions , which is available as security against potential exposure that could arise should the fair value of the transactions move in the firm 2019s or client 2019s favor , respectively .
        furthermore , the firm and its counterparties hold collateral related to contracts that have a non-daily call frequency for collateral to be posted , and collateral that the firm or a counterparty has agreed to return but has not yet settled as of the reporting date .
        at december 31 , 2009 , the firm had received $ 16.9 billion and delivered $ 5.8 billion of such additional collateral .
        these amounts were not netted against the derivative receivables and payables in the table above , because , at an individual counterparty level , the collateral exceeded the fair value exposure at december 31 , 2009 .
        """
    )

    answer_int = compute_total_collateral_dollars(scenario_text)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
