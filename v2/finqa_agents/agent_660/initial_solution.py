import argparse
import re


def extract_numbers_from_table(scenario_text: str):
    """Parse the markdown table in *scenario_text* and return the three
    numeric values from the row that starts with **common share repurchases**.

    The function is purposely written to be tolerant of typical formatting
    glitches (leading spaces, optional trailing pipe, $ signs, commas, etc.).
    """

    # `^\s*\|` – allow for any leading whitespace before the opening pipe.
    pattern = re.compile(
        r"^\s*\|\s*common\s+share\s+repurchases\s*\|"  # row header
        r"(?P<y2016>[^|]+)\|"                               # 2016 cell
        r"(?P<y2015>[^|]+)\|"                               # 2015 cell
        r"(?P<y2014>[^|]+)\|?",                            # 2014 cell (trailing pipe optional)
        re.IGNORECASE | re.MULTILINE,
    )

    m = pattern.search(scenario_text)
    if not m:
        raise ValueError("Could not find the 'common share repurchases' row in the provided scenario text.")

    def _clean(cell: str) -> float:
        """Remove $, commas and spaces then cast to *float*."""
        return float(re.sub(r"[,$ ]", "", cell.strip()))

    return _clean(m.group("y2016")), _clean(m.group("y2015")), _clean(m.group("y2014"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # In the real task the agent receives the *entire* scenario text. For
    # this deterministic, reference implementation we embed only the table
    # snippet that contains the needed data so we can parse it.
    # ------------------------------------------------------------------
    scenario_text = """
        |in millions except per share amounts|year ended december 2016|year ended december 2015|year ended december 2014|
        |-|-|-|-|
        |common share repurchases|36.6|22.1|31.4|
        |average cost per share|$ 165.88|$ 189.41|$ 171.79|
        |total cost of common share repurchases|$ 6069|$ 4195|$ 5469|
    """

    n2016, n2015, n2014 = extract_numbers_from_table(scenario_text)
    total = round(n2016 + n2015 + n2014, 1)  # keep one decimal place

    with open(args.output, "w") as f:
        f.write(str(total))


if __name__ == "__main__":
    main()