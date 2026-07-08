import argparse
import re
import textwrap


def extract_average_cds_values(text: str):
    """Extract the 2014 and 2013 *average CDS* balances (in billions) from the
    narrative.  The relevant sentence follows the pattern:

        "... excluded average cds of $ 6.87 billion and $ 2.50 billion ,
        respectively ."

    We capture both numeric values in one shot so that we are independent of
    how the second value is introduced (it is *not* preceded by the repeated
    phrase "average cds of" but simply by the word "and").

    Returns
    -------
    tuple(float, float)
        (value_2014_bil, value_2013_bil)
    """

    # Regex that spans new-lines (re.S) and captures **two** numbers that appear
    # in the pattern "average cds of $ X billion and $ Y billion".
    pattern = re.compile(
        r"average\s+cds\s+of\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s+billion\s+and\s+\$\s*([0-9]+(?:\.[0-9]+)?)\s+billion",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the pair of average CDS values in the text.")

    value_2014, value_2013 = map(float, match.groups())
    return value_2014, value_2013


def compute_percent_change(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*."""
    return (new_value - old_value) / old_value * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Scenario excerpt (only the part needed for the calculation)
    # ------------------------------------------------------------------
    scenario_text = textwrap.dedent(
        """
        client deposits ( 1 ) $ 195276 $ 182268 $ 167470 $ 143043 ( 1 ) balance as of december 31 , 2014 excluded term wholesale certificates of deposit , or cds , of $ 13.76 billion ; average balances for the year ended december 31 , 2014 and 2013 excluded average cds of $ 6.87 billion and $ 2.50 billion , respectively .
        """
    )

    # 1️⃣  Extract figures
    cds_2014_bil, cds_2013_bil = extract_average_cds_values(scenario_text)

    # 2️⃣  Compute % change (2013 ➜ 2014)
    pct_change = compute_percent_change(cds_2014_bil, cds_2013_bil)

    # 3️⃣  Round to nearest whole percent and format
    answer = f"{round(pct_change)}%"

    # 4️⃣  Persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()