import argparse
import re
import sys
from textwrap import dedent

def extract_table_dict(raw_text: str):
    """Parse the markdown-looking table from the raw scenario and return a
    dictionary {label: numeric_value} where numeric_value is a float ("in
    millions").
    Only rows that look like |label|value| are considered.
    """

    inside_table = False
    rows = {}
    for line in raw_text.splitlines():
        stripped = line.strip()
        # The table is surrounded by ---- lines in the prompt.
        if stripped.startswith('----'):
            # toggle the inside_table flag whenever we hit the ---- delimiter
            inside_table = not inside_table
            continue

        if not inside_table:
            continue

        # Only consider the markdown rows that start with a pipe and have at
        # least another pipe.
        if stripped.startswith('|') and stripped.count('|') >= 2:
            # Remove leading and trailing pipes then split
            parts = [p.strip() for p in stripped.strip('|').split('|')]
            if len(parts) < 2:
                continue  # malformed row
            label, raw_value = parts[0], parts[1]

            # Clean the raw value – remove $ signs, commas, any text in
            # parentheses, and whitespace.
            # Handle negatives specified with a leading '-' or by parentheses.
            value_clean = raw_value.replace('$', '').replace(',', '').strip()
            # If the value contains a parenthetical number like "-24 ( 24 )",
            # we only care about the first token (the numeric value before any
            # space or parenthesis).
            value_clean = re.split(r'[\s(]', value_clean)[0]

            try:
                value = float(value_clean)
            except ValueError:
                continue  # skip non-numeric rows

            rows[label.lower()] = value
    return rows


def calculate_portion(table_rows: dict) -> str:
    """Given the parsed table rows, compute what portion of the net change in
    net revenue is due to the retail electric price. Return a formatted
    percentage string (one decimal place, with a % sign)."""

    try:
        rev_2009 = table_rows['2009 net revenue']
        rev_2010 = table_rows['2010 net revenue']
        retail_variance = table_rows['retail electric price']
    except KeyError as e:
        raise RuntimeError(f"Missing expected table row: {e}")

    net_change = rev_2010 - rev_2009
    if net_change == 0:
        raise ZeroDivisionError("Net change in revenue is zero; cannot compute portion.")

    portion = retail_variance / net_change * 100.0
    # Round to one decimal as in the reference answer.
    return f"{portion:.1f}%"


def main(raw_text: str):
    table_rows = extract_table_dict(raw_text)
    return calculate_portion(table_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    # Entire scenario copied here so the script is self-contained. In a real
    # setting this could be loaded from an external source.
    SCENARIO_TEXT = dedent(
        """
        entergy corporation and subsidiaries management's financial discussion and analysis refer to 201cselected financial data - five-year comparison of entergy corporation and subsidiaries 201d which accompanies entergy corporation 2019s financial statements in this report for further information with respect to operating statistics .
        in november 2007 the board approved a plan to pursue a separation of entergy 2019s non-utility nuclear business from entergy through a spin-off of the business to entergy shareholders .
        in april 2010 , entergy announced that it planned to unwind the business infrastructure associated with the proposed spin-off transaction .
        as a result of the plan to unwind the business infrastructure , entergy recorded expenses in 2010 for the write-off of certain capitalized costs incurred in connection with the planned spin-off transaction .
        these costs are discussed in more detail below and throughout this section .
        net revenue utility following is an analysis of the change in net revenue comparing 2010 to 2009 .
        amount ( in millions ) .

        ----
        Table:

        ||amount ( in millions )|
        |-|-|
        |2009 net revenue|$ 4694|
        |volume/weather|231|
        |retail electric price|137|
        |provision for regulatory proceedings|26|
        |rough production cost equalization|19|
        |ano decommissioning trust|-24 ( 24 )|
        |fuel recovery|-44 ( 44 )|
        |other|12|
        |2010 net revenue|$ 5051|
        ----

        the volume/weather variance is primarily due to an increase of 8362 gwh , or 8% ( 8 % ) , in billed electricity usage in all retail sectors , including the effect on the residential sector of colder weather in the first quarter 2010 compared to 2009 and warmer weather in the second and third quarters 2010 compared to 2009 .
        the industrial sector reflected strong sales growth on continuing signs of economic recovery .
        the improvement in this sector was primarily driven by inventory restocking and strong exports with the chemicals , refining , and miscellaneous manufacturing sectors leading the improvement .
        the retail electric price variance is primarily due to : increases in the formula rate plan riders at entergy gulf states louisiana effective november 2009 , january 2010 , and september 2010 , at entergy louisiana effective november 2009 , and at entergy mississippi effective july 2009 ; a base rate increase at entergy arkansas effective july 2010 ; rate actions at entergy texas , including base rate increases effective in may and august 2010 ; a formula rate plan provision of $ 16.6 million recorded in the third quarter 2009 for refunds that were made to customers in accordance with settlements approved by the lpsc ; and the recovery in 2009 by entergy arkansas of 2008 extraordinary storm costs , as approved by the apsc , which ceased in january 2010 .
        the recovery of storm costs is offset in other operation and maintenance expenses .
        see note 2 to the financial statements for further discussion of the proceedings referred to above.
        """
    )

    answer = main(SCENARIO_TEXT)

    # Write the answer to the specified output path.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)
