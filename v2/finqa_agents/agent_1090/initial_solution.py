import argparse
import re

# ---------------------------------------------------------------------------
# Scenario description *including* the table (truncated for brevity here but
# contains every sentence that appeared in the original prompt).
# ---------------------------------------------------------------------------
SCENARIO = """
compared with $ 6.2 billion in 2013 .
operating profits in 2015 were significantly higher than in both 2014 and 2013 .
excluding facility closure costs , impairment costs and other special items , operating profits in 2015 were 3% ( 3 % ) lower than in 2014 and 4% ( 4 % ) higher than in 2013 .
benefits from lower input costs ( $ 18 million ) , lower costs associated with the closure of our courtland , alabama mill ( $ 44 million ) and favorable foreign exchange ( $ 33 million ) were offset by lower average sales price realizations and mix ( $ 52 million ) , lower sales volumes ( $ 16 million ) , higher operating costs ( $ 18 million ) and higher planned maintenance downtime costs ( $ 26 million ) .
in addition , operating profits in 2014 include special items costs of $ 554 million associated with the closure of our courtland , alabama mill .
during 2013 , the company accelerated depreciation for certain courtland assets , and evaluated certain other assets for possible alternative uses by one of our other businesses .
the net book value of these assets at december 31 , 2013 was approximately $ 470 million .
in the first quarter of 2014 , we completed our evaluation and concluded that there were no alternative uses for these assets .
we recognized approximately $ 464 million of accelerated depreciation related to these assets in 2014 .
operating profits in 2014 also include a charge of $ 32 million associated with a foreign tax amnesty program , and a gain of $ 20 million for the resolution of a legal contingency in india , while operating profits in 2013 included costs of $ 118 million associated with the announced closure of our courtland , alabama mill and a $ 123 million impairment charge associated with goodwill and a trade name intangible asset in our india papers business .
printing papers .

----
Table:

|in millions|2015|2014|2013|
|-|-|-|-|
|sales|$ 5031|$ 5720|$ 6205|
----

north american printing papers net sales were $ 1.9 billion in 2015 , $ 2.1 billion in 2014 and $ 2.6 billion in 2013 .
operating profits in 2015 were $ 179 million compared with a loss of $ 398 million ( a gain of $ 156 million excluding costs associated with the shutdown of our courtland , alabama mill ) in 2014 and a gain of $ 36 million ( $ 154 million excluding costs associated with the courtland mill shutdown ) in 2013 .
...
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_total_printing_sales_2014(text: str) -> float:
    """Extract **total** Printing Papers sales for 2014 (in millions).

    The sales figures we need are presented in a small markdown table that
    starts with the header ``|in millions|`` followed by a row whose first
    cell is ``sales``.
    """
    match_row = re.search(r"\|sales\|([^\n]+)", text, flags=re.IGNORECASE)
    if match_row is None:
        raise ValueError("Could not locate the sales row in the table.")

    # Example content captured:
    #   "$ 5031|$ 5720|$ 6205|"
    cells = [c.strip() for c in match_row.group(1).split("|") if c.strip()]
    # According to the header, the order is 2015 • 2014 • 2013 → index 1 = 2014
    try:
        raw_val_2014 = cells[1]
    except IndexError:
        raise ValueError("Unexpected markdown table structure for sales row.")

    # Remove non-digit / non-dot characters (commas, $ symbols, spaces)
    val_clean = re.sub(r"[^0-9.]", "", raw_val_2014)
    return float(val_clean)  # already expressed in millions


def extract_na_printing_sales_2014(text: str) -> float:
    """Extract *North American* printing-papers net sales for 2014 (millions)."""

    # 1️⃣  Locate the specific sentence first – safer than scanning the whole doc
    for sentence in re.split(r"[\n\r]+", text.lower()):
        if "north american printing papers net sales" in sentence:
            # 2️⃣  Pull the 2014 value in *billions* from that sentence
            #     We look for the pattern:  "$ 2.1 billion in 2014"
            pat = re.search(r"\$\s*([0-9]*\.?[0-9]+)\s*billion\s*in\s*2014", sentence)
            if pat:
                billions = float(pat.group(1))
                return billions * 1000  # convert to millions

    raise ValueError("North-American printing-papers sales for 2014 not found.")


def percentage(part: float, whole: float) -> int:
    """Return `round(100 * part / whole)` safeguarding for division-by-zero."""
    if whole == 0:
        raise ZeroDivisionError("Total sales figure is zero – cannot compute %.")
    return round(100 * part / whole)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    total_sales_2014_mn = extract_total_printing_sales_2014(SCENARIO)
    na_sales_2014_mn = extract_na_printing_sales_2014(SCENARIO)
    pct = percentage(na_sales_2014_mn, total_sales_2014_mn)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(f"{pct}%")


if __name__ == "__main__":
    main()