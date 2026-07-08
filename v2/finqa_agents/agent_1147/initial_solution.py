import argparse
import re

SCENARIO_DESCRIPTION = """
2022 level and volatility of interest or capitalization rates or capital market conditions ; 2022 loss of hedge accounting treatment for interest rate swaps ; 2022 the continuation of the good credit of our interest rate swap providers ; 2022 price volatility , dislocations and liquidity disruptions in the financial markets and the resulting impact on financing ; 2022 the effect of any rating agency actions on the cost and availability of new debt financing ; 2022 significant decline in market value of real estate serving as collateral for mortgage obligations ; 2022 significant change in the mortgage financing market that would cause single-family housing , either as an owned or rental product , to become a more significant competitive product ; 2022 our ability to continue to satisfy complex rules in order to maintain our status as a reit for federal income tax purposes , the ability of the operating partnership to satisfy the rules to maintain its status as a partnership for federal income tax purposes , the ability of our taxable reit subsidiaries to maintain their status as such for federal income tax purposes , and our ability and the ability of our subsidiaries to operate effectively within the limitations imposed by these rules ; 2022 inability to attract and retain qualified personnel ; 2022 cyber liability or potential liability for breaches of our privacy or information security systems ; 2022 potential liability for environmental contamination ; 2022 adverse legislative or regulatory tax changes ; 2022 legal proceedings relating to various issues , which , among other things , could result in a class action lawsuit ; 2022 compliance costs associated with laws requiring access for disabled persons ; and 2022 other risks identified in this annual report on form 10-k including under the caption "item 1a .
risk factors" and , from time to time , in other reports we file with the securities and exchange commission , or the sec , or in other documents that we publicly disseminate .
new factors may also emerge from time to time that could have a material adverse effect on our business .
except as required by law , we undertake no obligation to publicly update or revise forward-looking statements contained in this annual report on form 10-k to reflect events , circumstances or changes in expectations after the date on which this annual report on form 10-k is filed .
item 1 .
business .
overview maa is a multifamily focused , self-administered and self-managed real estate investment trust , or reit .
we own , operate , acquire and selectively develop apartment communities located in the southeast , southwest and mid-atlantic regions of the united states .
as of december 31 , 2018 , we maintained full or partial ownership of apartment communities and commercial properties across 17 states and the district of columbia , summarized as follows: .

----
Table:

|multifamily|communities|units|
|-|-|-|
|consolidated|303|100595|
|unconsolidated|1|269|
|total|304|100864|
|commercial|properties|sq . ft. ( 1 )|
|consolidated|4|260000|
----

( 1 ) excludes commercial space located at our multifamily apartment communities , which totals approximately 615000 square feet of gross leasable space .
our business is conducted principally through the operating partnership .
maa is the sole general partner of the operating partnership , holding 113844267 op units , comprising a 96.5% ( 96.5 % ) partnership interest in the operating partnership as of december 31 , 2018 .
maa and maalp were formed in tennessee in 1993 .
as of december 31 , 2018 , we had 2508 full- time employees and 44 part-time employees. .
"""


def extract_numbers_from_table(text: str) -> tuple[int, int]:
    """Parse the markdown table embedded in *text* and return
    (unconsolidated_units, total_units).

    We iterate line-by-line through the table and stop parsing once we hit the
    commercial section.  Only the first occurrence of each target row is used.
    """

    # Keep only lines that look like markdown-table rows (start and end with '|')
    table_lines = [ln.strip() for ln in text.splitlines()
                   if ln.strip().startswith('|') and ln.strip().endswith('|')]

    unconsolidated_units = None
    total_units = None

    for line in table_lines:
        # Reaching the commercial rows means we are past the part that matters.
        if line.lower().startswith('|commercial'):
            break

        # Split the row into cells.
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 3:
            continue  # not a data row

        row_name = parts[0].lower()
        if row_name == 'unconsolidated':
            # The "units" value is in the third column.
            try:
                unconsolidated_units = int(parts[2].replace(',', ''))
            except ValueError:
                pass
        elif row_name == 'total':
            try:
                total_units = int(parts[2].replace(',', ''))
            except ValueError:
                pass

        # If both values are found we can stop early.
        if unconsolidated_units is not None and total_units is not None:
            break

    if unconsolidated_units is None or total_units is None:
        raise ValueError("Failed to locate the required rows in the table.")

    return unconsolidated_units, total_units


def compute_percentage(unconsolidated: int, total: int) -> str:
    percentage = unconsolidated * 100.0 / total
    # Round to two decimals and append the percent sign.
    return f"{percentage:.2f}%"


def main(output_path: str):
    unconsol, total = extract_numbers_from_table(SCENARIO_DESCRIPTION)
    answer = compute_percentage(unconsol, total)
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    main(args.output)
