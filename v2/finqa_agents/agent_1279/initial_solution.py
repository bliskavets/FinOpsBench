import argparse
import re
import sys
import textwrap


def extract_berths(text: str):
    """Return the berth counts that are mentioned *together with* the phrases
    "beginning of 2007" and "end of 2011".  We assume that each of those
    phrases appears in the same sentence that also contains the numeric berth
    value we need.  The numeric value can appear either *before* or *after*
    the key phrase, so we capture it in a flexible way.
    """

    # Collapse consecutive whitespace so that regexes do not have to account
    # for new-lines or excessive spaces.
    cleaned = re.sub(r"\s+", " ", text.lower())

    # We look for a number (at least 2 digits) followed by the literal word
    # "berths" *somewhere* in a window that also contains "beginning of 2007"
    # (respectively "end of 2011").  The simplest way is to use a *non-greedy*
    # "catch-all" between the numeric value & key phrase (both orders).
    def _find(patterns):
        for pat in patterns:
            m = re.search(pat, cleaned)
            if m:
                return int(m.group(1))
        return None

    # Patterns where the number appears *before* the year phrase
    begin_patterns = [
        r"(\d{2,}) berths[^.]{0,100}?beginning of 2007",
        r"beginning of 2007[^.]{0,100}?(\d{2,}) berths",
    ]
    end_patterns = [
        r"(\d{2,}) berths[^.]{0,100}?end of 2011",
        r"end of 2011[^.]{0,100}?(\d{2,}) berths",
    ]

    begin_value = _find(begin_patterns)
    end_value = _find(end_patterns)

    if begin_value is None or end_value is None:
        raise ValueError("Could not locate berth numbers for the required years.")

    return begin_value, end_value


def calculate_percentage_increase(start: int, end: int) -> int:
    """Return rounded percentage increase from *start* to *end*."""
    increase_pct = (end - start) / start * 100
    return round(increase_pct)


def main():
    parser = argparse.ArgumentParser(description="Compute 2007–2011 berth growth %.")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # The scenario description (minus the big data table – the agent will see
    # the same text).  In a real setup this would be read from a file, but for
    # the purposes of this *initial solution* we embed the text directly so
    # that the script is completely self-contained and reproducible.
    scenario_text = textwrap.dedent(
        """
        part i berths at the end of 2011 .
        there are approximately 10 ships with an estimated 34000 berths that are expected to be placed in service in the north american cruise market between 2012 and 2016 .
        europe in europe , cruising represents a smaller but growing sector of the vacation industry .
        it has experienced a compound annual growth rate in cruise guests of approximately 9.6% ( 9.6 % ) from 2007 to 2011 and we believe this market has significant continued growth poten- tial .
        we estimate that europe was served by 104 ships with approximately 100000 berths at the beginning of 2007 and by 121 ships with approximately 155000 berths at the end of 2011 .
        there are approximately 10 ships with an estimated 28000 berths that are expected to be placed in service in the european cruise market between 2012 and 2016 .
        the following table details the growth in the global , north american and european cruise markets in terms of cruise guests and estimated weighted-average berths over the past five years : global cruise guests ( 1 ) weighted-average supply of berths marketed globally ( 1 ) north american cruise guests ( 2 ) weighted-average supply of berths marketed in north america ( 1 ) european cruise guests ( 3 ) weighted-average supply of berths marketed in europe ( 1 ) .
        """
    )

    start_berths, end_berths = extract_berths(scenario_text)
    pct_increase = calculate_percentage_increase(start_berths, end_berths)

    answer = f"{pct_increase}%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
