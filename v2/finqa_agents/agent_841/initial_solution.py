import argparse
import re
import textwrap


def extract_outstanding_values(text: str):
    """Return the commercial-paper balances (2008, 2007) as floats.

    The narrative sentence we need looks like::
        "at december 31 , 2008 and 2007 , $ 2.59 billion and $ 2.36 billion , respectively ,\n         of commercial paper were outstanding ."

    A purpose-built regular expression that looks for the two successive
    "$ <amount> billion" phrases *followed* (somewhere later in the same
    sentence) by the words "commercial paper" and "outstanding" is the most
    robust way to capture the data without stumbling on the decimal points
    that would otherwise terminate a naïve `[^.]*` pattern.
    """

    pattern = re.compile(
        r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion\s+and\s+\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion[^.]*commercial\s+paper[^.]*outstanding",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the outstanding commercial-paper balances.")

    val_2008 = float(match.group(1))
    val_2007 = float(match.group(2))
    return val_2008, val_2007


def compute_percentage_change(new_val: float, old_val: float) -> float:
    """Percentage change from old_val to new_val."""
    return (new_val - old_val) / old_val * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Entire scenario text (table is not required for this computation).
    scenario_text = textwrap.dedent(
        """
        as described above , the borrowings are extended on a non-recourse basis .
        as such , there is no credit or market risk exposure to us on the assets , and as a result the terms of the amlf permit exclusion of the assets from regulatory leverage and risk-based capital calculations .
        the interest rate on the borrowings is set by the federal reserve bank , and we earn net interest revenue by earning a spread on the difference between the yield we earn on the assets and the rate we pay on the borrowings .
        for 2008 , we earned net interest revenue associated with this facility of approximately $ 68 million .
        separately , we currently maintain a commercial paper program under which we can issue up to $ 3 billion with original maturities of up to 270 days from the date of issue .
        at december 31 , 2008 and 2007 , $ 2.59 billion and $ 2.36 billion , respectively , of commercial paper were outstanding .
        in addition , state street bank currently has board authority to issue bank notes up to an aggregate of $ 5 billion , including up to $ 2.48 billion of senior notes under the fdic 2019s temporary liquidity guarantee program , instituted by the fdic in october 2008 for qualified senior debt issued through june 30 , 2009 , and up to $ 1 billion of subordinated bank notes ( see note 10 ) .
        at december 31 , 2008 and 2007 , no notes payable were outstanding , and at december 31 , 2008 , all $ 5 billion was available for issuance .
        state street bank currently maintains a line of credit of cad $ 800 million , or approximately $ 657 million , to support its canadian securities processing operations .
        the line of credit has no stated termination date and is cancelable by either party with prior notice .
        at december 31 , 2008 , no balance was due on this line of credit .
        note 9 .
        restructuring charges in december 2008 , we implemented a plan to reduce our expenses from operations and support our long- term growth .
        in connection with this plan , we recorded aggregate restructuring charges of $ 306 million in our consolidated statement of income .
        the primary component of the plan was an involuntary reduction of approximately 7% ( 7 % ) of our global workforce , which reduction we expect to be substantially completed by the end of the first quarter of 2009 .
        other components of the plan included costs related to lease and software license terminations , restructuring of agreements with technology providers and other costs .
        of the aggregate restructuring charges of $ 306 million , $ 243 million related to severance , a portion of which will be paid in a lump sum or over a defined period , and a portion of which will provide related benefits and outplacement services for approximately 2100 employees identified for involuntary termination in connection with the plan ; $ 49 million related to future lease obligations and write-offs of capitalized assets , including $ 23 million for impairment of other intangible assets ; $ 10 million of costs associated with information technology and $ 4 million of other restructuring costs .
        the severance component included $ 47 million related to accelerated vesting of equity-based compensation .
        in december 2008 , approximately 620 employees were involuntarily terminated and left state street .
        the following table presents the activity in the related balance sheet reserve for 2008 .
        ( in millions ) severance lease and write-offs information technology other total .
        """
    )

    val_2008, val_2007 = extract_outstanding_values(scenario_text)
    pct_change = round(compute_percentage_change(val_2008, val_2007), 1)
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()