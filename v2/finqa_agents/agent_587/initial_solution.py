import argparse
import re
import textwrap


def extract_liability(description: str) -> int:
    """Return the company's liability for uncertain tax positions as of
    December 31, 2015 (in millions) as mentioned in the narrative section.

    We look for the wording that introduces the three-year disclosure of the
    liability (2015, 2014, 2013) and then capture the *first* dollar amount
    that follows the word "includes" – that amount corresponds to 2015.
    """

    # Regex explanation:
    #    1. Locate the phrase  "liability for uncertain tax positions"
    #    2. Ensure the date reference  "december 31 , 2015" appears shortly
    #       after it (non-greedy match of up to 150 chars).
    #    3. Find the word  "includes" and capture the *first* "$ <number> million"
    #       pattern that follows – this is the 2015 amount.
    pattern = re.compile(
        r"liability\s+for\s+uncertain\s+tax\s+positions.*?december\s+31\s*,?\s*2015.*?includes[^$]*\$\s*([0-9]+)\s*million",
        re.IGNORECASE | re.DOTALL,
    )

    m = pattern.search(description)
    if not m:
        raise ValueError("Could not extract 2015 liability amount from description")
    return int(m.group(1))


def extract_balance(table: str) -> int:
    """Extract the 2015 balance at December 31 from the markdown-like table."""

    # Find the row that starts with "|balance at december 31"
    balance_row = None
    for line in table.splitlines():
        if line.lower().lstrip().startswith("|balance at december 31"):
            balance_row = line
            break

    if balance_row is None:
        raise ValueError("Balance row not found in table text")

    # Row looks like: |balance at december 31|$ 218|$ 191|
    cells = balance_row.strip().strip("|").split("|")
    if len(cells) < 3:
        raise ValueError(f"Unexpected balance row format: {balance_row}")

    value_2015_raw = cells[1]
    num_match = re.search(r"([0-9]+)", value_2015_raw)
    if not num_match:
        raise ValueError("Numeric value for 2015 balance not found")

    return int(num_match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hard-coded snippet of the narrative that contains the required info
    # ------------------------------------------------------------------
    scenario_description = textwrap.dedent(
        """
        the company's liability for uncertain tax positions as of december 31 , 2015 , 2014 , and 2013 , includes $ 180 million , $ 154 million , and $ 141 million , respectively , related to amounts that would impact the effective tax rate if recognized .
        """
    )

    # ------------------------------------------------------------------
    # The markdown-like reconciliation table
    # ------------------------------------------------------------------
    table_text = textwrap.dedent(
        """
        ||2015|2014|
        |-|-|-|
        |balance at january 1|$ 191|$ 164|
        |additions based on tax positions related to the current year|31|31|
        |additions for tax positions of prior years|53|10|
        |reductions for tax positions of prior years|-18 ( 18 )|-6 ( 6 )|
        |settlements|-32 ( 32 )|2014|
        |business combinations|2014|5|
        |lapse of statute of limitations|-5 ( 5 )|-11 ( 11 )|
        |foreign currency translation|-2 ( 2 )|-2 ( 2 )|
        |balance at december 31|$ 218|$ 191|
        """
    )

    liability_2015 = extract_liability(scenario_description)
    balance_2015 = extract_balance(table_text)

    difference = balance_2015 - liability_2015  # in millions

    with open(args.output, "w") as fout:
        fout.write(str(difference))


if __name__ == "__main__":
    main()
