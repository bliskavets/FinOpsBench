import argparse
import re

SCENARIO = """
morgan stanley notes to consolidated financial statements 2014 ( continued ) the following table presents a reconciliation of the beginning and ending amount of unrecognized tax benefits for 2013 , 2012 and 2011 ( dollars in millions ) : unrecognized tax benefits .

the company is under continuous examination by the irs and other tax authorities in certain countries , such as japan and the u.k. , and in states in which the company has significant business operations , such as new york .
the company is currently under review by the irs appeals office for the remaining issues covering tax years 1999 2013 2005 .
also , the company is currently at various levels of field examination with respect to audits by the irs , as well as new york state and new york city , for tax years 2006 2013 2008 and 2007 2013 2009 , respectively .
"""

# ---------------------------------------------------------------------------
# Explanation of the heuristic used below
# ---------------------------------------------------------------------------
# During the extraction of the PDF, the “en-dash” (Unicode U+2013) that usually
# denotes a range (e.g. “1999–2005”) was converted to the four-digit sequence
# “2013”.  Therefore every range of tax years inside the scenario now has the
# following structure:
#     <start-year> 2013 <end-year>
# For example:
#     "1999 2013 2005"   ->  1999–2005  (inclusive)
#     "2006 2013 2008"   ->  2006–2008  (inclusive)
#     "2007 2013 2009"   ->  2007–2009  (inclusive)
# The piece of code below detects all such patterns, expands the ranges year
# by year, puts them into a set and finally counts the number of unique years
# that are at present involved in tax controversies.
# ---------------------------------------------------------------------------

def extract_years_in_controversy(text: str) -> set:
    """Return a set of all tax years that are currently under controversy."""
    years_in_controversy = set()

    # Pattern that captures the artefact “2013” used instead of an en-dash.
    # It looks for:  <4-digit year> <space> 2013 <space> <4-digit year>
    range_pattern = re.compile(r"(\d{4})\s+2013\s+(\d{4})")

    for start, end in range_pattern.findall(text):
        start, end = int(start), int(end)
        if start > end:
            start, end = end, start  # make sure start <= end
        # Expand the inclusive range and add to the set
        years_in_controversy.update(range(start, end + 1))

    return years_in_controversy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    years = extract_years_in_controversy(SCENARIO)
    answer = str(len(years))  # how many unique years

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()