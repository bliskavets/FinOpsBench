import argparse
import re
import textwrap


def extract_first_int(text: str) -> int:
    """Extract first integer (possibly negative) from the given text."""
    match = re.search(r"-?\d[\d,]*", text)
    if not match:
        raise ValueError(f"No integer found in: {text}")
    return int(match.group(0).replace(",", ""))


def compute_change_in_nonvested_shares(table: str) -> int:
    """Given the markdown table as a string, compute the 2013 change in non-vested
    incentive/performance unit shares (in thousands).
    The change is defined as the difference between the balance at
    December 31 2013 and the balance at December 31 2012.
    """
    shares_2012 = None
    shares_2013 = None

    for raw_line in table.splitlines():
        line = raw_line.strip()
        # We only care about rows that start with a vertical bar (the markdown rows)
        if not line.startswith("|"):
            continue
        # Split the markdown row into its cells, removing the leading and trailing '|'.
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        first_cell_lc = cells[0].lower()
        if first_cell_lc.startswith("shares in thousands december 31 2012"):
            # The second cell contains text like
            # "nonvested incentive/ performance unit shares 1119"
            shares_2012 = extract_first_int(cells[1])
        elif first_cell_lc.startswith("december 31 2013"):
            # For 2013 row the number itself is the second cell (e.g. "1647")
            shares_2013 = extract_first_int(cells[1])

    if shares_2012 is None or shares_2013 is None:
        raise ValueError("Could not locate both 2012 and 2013 share numbers in the table.")

    return shares_2013 - shares_2012


def main():
    parser = argparse.ArgumentParser(description="Compute change in non-vested incentive/performance unit shares (thousands)")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The relevant table copied verbatim from the scenario description.
    table_markdown = textwrap.dedent(
        """
        |shares in thousands december 31 2012|nonvested incentive/ performance unit shares 1119|weighted- average grant date fair value $ 61.14|nonvested restricted stock/ share units 3061|weighted- average grant date fair value $ 60.04|
        |-|-|-|-|-|
        |granted|926|64.36|1288|65.06|
        |vested/released|-326 ( 326 )|58.26|-674 ( 674 )|55.22|
        |forfeited|-72 ( 72 )|62.02|-192 ( 192 )|62.37|
        |december 31 2013|1647|$ 63.49|3483|$ 62.70|
        """
    )

    change = compute_change_in_nonvested_shares(table_markdown)

    # Write the answer as a string to the requested output file.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(change))


if __name__ == "__main__":
    main()
