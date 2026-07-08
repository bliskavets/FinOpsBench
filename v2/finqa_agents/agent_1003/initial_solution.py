import argparse
import re

SCENARIO_DESCRIPTION = (
    "guaranteed by the company with guarantees from the joint venture partners for their proportionate amounts of any guaranty payment the company is obligated to make ( see guarantee table above ) .\n"
    "non-recourse mortgage debt is generally defined as debt whereby the lenders 2019 sole recourse with respect to borrower defaults is limited to the value of the property collateralized by the mortgage .\n"
    "the lender generally does not have recourse against any other assets owned by the borrower or any of the constituent members of the borrower , except for certain specified exceptions listed in the particular loan documents ( see footnote 7 of the notes to consolidated financial statements included in this form 10-k ) .\n"
    "these investments include the following joint ventures : venture ownership interest number of properties total gla thousands ) recourse mortgage payable ( in millions ) number of encumbered properties average interest weighted average ( months ) .\n\n"
    "the company has various other unconsolidated real estate joint ventures with varying structures .\n"
    "as of december 31 , 2014 , these other unconsolidated joint ventures had individual non-recourse mortgage loans aggregating $ 1.2 billion .\n"
    "the aggregate debt as of december 31 , 2014 , of all of the company 2019s unconsolidated real estate joint ventures is $ 4.6 billion , of which the company 2019s proportionate share of this debt is $ 1.8 billion .\n"
    "as of december 31 , 2014 , these loans had scheduled maturities ranging from one month to 19 years and bear interest at rates ranging from 1.92% ( 1.92 % ) to 8.39% ( 8.39 % ) .\n"
    "approximately $ 525.7 million of the aggregate outstanding loan balance matures in 2015 , of which the company 2019s proportionate share is $ 206.0 million .\n"
    "these maturing loans are anticipated to be repaid with operating cash flows , debt refinancing and partner capital contributions , as deemed appropriate ( see footnote 7 of the notes to consolidated financial statements included in this form 10-k ) . ."
)

def extract_billions(text: str):
    """Extracts monetary values expressed in billions (e.g. "$ 4.6 billion") from text.
    Returns a list of floats in the order they appear."""
    pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", re.IGNORECASE)
    return [float(match) for match in pattern.findall(text)]

def compute_proportionate_share(description: str) -> str:
    """Compute the proportionate share percentage from the scenario description.

    Logic:
    1. Find all monetary amounts given in billions.
    2. The pattern of the sentence we target is: "aggregate debt ... is $ X billion , of which the company's proportionate share ... is $ Y billion".
       Therefore we expect to see the total (X) first and the company's share (Y) second.
    3. The desired percentage = Y / X * 100, round to one decimal place.
    """
    billions = extract_billions(description)
    if len(billions) < 2:
        raise ValueError("Could not find enough monetary values to compute proportionate share.")

    # Heuristic: take the first two occurrences after the phrase "aggregate debt".
    agg_pattern = re.compile(r"aggregate debt.*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion.*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", re.IGNORECASE | re.DOTALL)
    match = agg_pattern.search(description)
    if not match:
        # Fallback: assume the first value is total, second is proportionate share
        total, share = billions[0], billions[1]
    else:
        total, share = float(match.group(1)), float(match.group(2))

    proportion = round(share / total * 100, 1)
    return f"{proportion}%"

def main():
    parser = argparse.ArgumentParser(description="Compute the answer for the synthetic environment question.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_proportionate_share(SCENARIO_DESCRIPTION)
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
