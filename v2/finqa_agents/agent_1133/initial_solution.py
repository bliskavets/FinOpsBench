import argparse
import re
import textwrap


def extract_value(row_name: str, text: str) -> int:
    """Extract an integer value that appears in the table row identified by *row_name*.

    Args:
        row_name: The (case–insensitive) row label to search for inside the table.
        text:     The full scenario text that contains the markdown-style table.

    Returns:
        The numeric value in that table row, converted to ``int``.
    """
    # Regex:   |  <row_name>  |   $  123,456
    pattern = rf"\|\s*{re.escape(row_name)}\s*\|\s*\$?\s*([0-9,]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found or has no numeric value.")

    number_str = match.group(1).replace(",", "")  # strip thousands-separators
    return int(number_str)


def compute_percentage(numerator: int, denominator: int) -> str:
    """Return *numerator / denominator* as a percentage with one decimal place."""
    pct = (numerator / denominator) * 100
    return f"{pct:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # Entire scenario (including the markdown-style table)
    scenario_with_table = textwrap.dedent(
        """
        57 annual report 2009 duke realty corporation | | use of estimates the preparation of the financial statements requires management to make a number of estimates and assumptions that affect the reported amount of assets and liabilities and the disclosure of contingent assets and liabilities at the date of the financial statements and the reported amounts of revenues and expenses during the period .
        the most significant estimates , as discussed within our summary of significant accounting policies , pertain to the critical assumptions utilized in testing real estate assets for impairment as well as in estimating the fair value of real estate assets when an impairment event has taken place .
        actual results could differ from those estimates .
        ( 3 ) significant acquisitions and dispositions consolidation of retail joint ventures through march 31 , 2009 , we were a member in two retail real estate joint ventures with a retail developer .
        both entities were jointly controlled by us and our partner , through equal voting interests , and were accounted for as unconsolidated subsidiaries under the equity method .
        as of april 1 , 2009 , we had made combined equity contributions of $ 37.9 million to the two entities and we also had combined outstanding principal and accrued interest of $ 173.0 million on advances to the two entities .
        we advanced $ 2.0 million to the two entities , who then distributed the $ 2.0 million to our partner in exchange for the redemption of our partner 2019s membership interests , effective april 1 , 2009 , at which time we obtained 100% ( 100 % ) control of the voting interests of both entities .
        we entered these transactions to gain control of these two entities because it will allow us to operate or dispose of the entities in a manner that best serves our capital needs .
        in conjunction with the redemption of our partner 2019s membership interests , we entered a profits interest agreement that entitles our former partner to additional payments should the combined sale of the two acquired entities , as well as the sale of another retail real estate joint venture that we and our partner still jointly control , result in an aggregate profit .
        aggregate profit on the sale of these three projects will be calculated by using a formula defined in the profits interest agreement .
        we have estimated that the fair value of the potential additional payment to our partner is insignificant .
        a summary of the fair value of amounts recognized for each major class of assets and liabilities acquired is as follows ( in thousands ) : .

        ----
        Table:

        |operating rental properties|$ 176038|
        |-|-|
        |undeveloped land|6500|
        |total real estate investments|182538|
        ----

        the fair values recognized from the real estate and related assets acquired were primarily determined using the income approach .
        the most significant assumptions in the fair value estimates were the discount rates and the exit capitalization rates .
        the estimates of fair value were determined to have primarily relied upon level 3 inputs. .
        """
    )

    # Extract values from the table
    operating_rental = extract_value("operating rental properties", scenario_with_table)
    total_investments = extract_value("total real estate investments", scenario_with_table)

    answer = compute_percentage(operating_rental, total_investments)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()