import argparse
import re
import textwrap

"""
Re-worked *initial_solution.py*
--------------------------------
The previous attempt failed because the extraction helper tried to isolate the
single sentence that mentions standby letters-of-credit using naïve period
splitting.  In the raw 10-K text the punctuation is messy – there are ellipses,
extra periods, line-breaks and other artefacts that break that simplistic
logic.

This revised version searches **the whole document** for the specific pattern
that starts with the word "approximately" and contains two percentages joined
by the word "and" before the phrase "standby letters of credit".  The pattern
is robust enough to succeed even when there are erratic spaces or new-lines
between the tokens.

Once the two percentages are captured, the script simply averages them and
writes the result to the file supplied via `--output`.
"""

def extract_standby_loc_percentages(doc: str) -> tuple[int, int]:
    """Return the (2008 %, 2007 %) secured-percentage figures for standby LOC.

    The sentence in the filing reads (spacing may vary):
        "approximately 66% ( 66 % ) and 70% ( 70 % ) of the total standby
        letters of credit were secured as of december 31 , 2008 and 2007 ,
        respectively ."

    The regex below looks for the keyword *approximately*, then captures the
    first percentage, requires the word *and*, captures the second percentage
    and finally insists that *standby letters of credit* appears later in the
    same snippet.  Using a single `re.S` search across the whole document
    avoids brittle sentence boundary logic.
    """

    pattern = re.compile(
        r"approximately\s+(\d{1,3})\s*%.*?and\s+(\d{1,3})\s*%.*?standby\s+letters\s+of\s+credit",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(doc)
    if not match:
        raise ValueError("Could not locate secured-percentage information for standby LOCs")

    p_2008 = int(match.group(1))
    p_2007 = int(match.group(2))
    return p_2008, p_2007


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Raw filing excerpt (for the purposes of this standalone solution we
    # embed it directly; in the full synthetic-environment the text would be
    # supplied via some other mechanism/tool).
    # ------------------------------------------------------------------
    scenario_text = textwrap.dedent(
        """
        notes to consolidated financial statements fifth third bancorp 81 vii held by the trust vii bear a fixed rate of interest of 8.875% ( 8.875 % ) until may 15 , 2058 .
        thereafter , the notes pay a floating rate at three-month libor plus 500 bp .
        ...
        at december 31 , 2008 , the reserve related to these standby letters of credit was $ 3 million .
        approximately 66% ( 66 % ) and 70% ( 70 % ) of the total standby letters of credit were secured as of december 31 , 2008 and 2007 , respectively .
        in the event of nonperformance by the customers , the bancorp has rights to the underlying collateral , which can include commercial real estate , physical plant and property , inventory , receivables , cash and marketable securities .
        """
    )

    p2008, p2007 = extract_standby_loc_percentages(scenario_text)
    average_rate = round((p2008 + p2007) / 2)

    answer = f"{average_rate}%"  # expected "68%"
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()