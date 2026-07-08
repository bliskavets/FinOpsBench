import argparse
import re
from typing import Optional

SCENARIO_TEXT = """
contractual obligations the following table summarizes our significant contractual obligations as of december 28 , 2013: .

----
Table:

|( in millions )|payments due by period total|payments due by period less than1 year|payments due by period 1 20133 years|payments due by period 3 20135 years|payments due by period more than5 years|
|-|-|-|-|-|-|
|operating lease obligations|$ 870|$ 208|$ 298|$ 166|$ 198|
|capital purchase obligations1|5503|5375|125|2014|3|
|other purchase obligations and commitments2|1859|772|744|307|36|
|long-term debt obligations3|22372|429|2360|3761|15822|
|other long-term liabilities4 5|1496|569|663|144|120|
|total6|$ 32100|$ 7353|$ 4190|$ 4378|$ 16179|
----

capital purchase obligations1 5503 5375 125 2014 3 other purchase obligations and commitments2 1859 772 744 307 36 long-term debt obligations3 22372 429 2360 3761 15822 other long-term liabilities4 , 5 1496 569 663 144 120 total6 $ 32100 $ 7353 $ 4190 $ 4378 $ 16179 1 capital purchase obligations represent commitments for the construction or purchase of property , plant and equipment .
2 other purchase obligations and commitments include payments due under various types of licenses and agreements to purchase goods or services , as well as payments due under non-contingent funding obligations .
3 amounts represent principal and interest cash payments over the life of the debt obligations , including anticipated interest payments that are not recorded on our consolidated balance sheets .
4 we are unable to reliably estimate the timing of future payments related to uncertain tax positions ; therefore , $ 188 million of long-term income taxes payable has been excluded from the preceding table .
5 amounts represent future cash payments to satisfy other long-term liabilities recorded on our consolidated balance sheets , including the short-term portion of these long-term liabilities . expected required contributions to our u.s . and non-u.s . pension plans and other postretirement benefit plans of $ 62 million to be made during 2014 are also included ; however , funding projections beyond 2014 are not practicable to estimate .
6 total excludes contractual obligations already recorded on our consolidated balance sheets as current liabilities except for the short-term portions of long-term debt obligations and other long-term liabilities .
"""

def extract_other_long_term_liabilities_total(text: str) -> int:
    """Extract the *total* amount (in millions) for other long-term liabilities from the table."""
    for line in text.splitlines():
        if "other long-term liabilities" in line.lower():
            # Example row: |other long-term liabilities4 5|1496|569|663|144|120|
            parts = line.strip().strip("|").split("|")
            if len(parts) >= 2:
                raw_total = parts[1].strip()
                raw_total = raw_total.replace("$", "").replace(",", "")
                raw_total = raw_total.split()[0]  # in case there are trailing words
                try:
                    return int(raw_total)
                except ValueError:
                    pass
    raise ValueError("Could not find total for other long-term liabilities in the table.")

def _search_regex(text: str, pattern: str) -> Optional[int]:
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if match:
        return int(match.group(1))
    return None

def extract_pension_plan_contributions(text: str) -> int:
    """Extract expected contributions (in millions) to pension & post-retirement plans."""
    # Pattern 1: "pension plans and other postretirement benefit plans of $ 62 million"
    pat1 = r"pension plans and other postretirement benefit plans[^$]*\$\s*(\d{1,6})\s*million"
    # Pattern 2: "$ 62 million ... pension plans and other postretirement benefit plans"
    pat2 = r"\$\s*(\d{1,6})\s*million[^.]*pension plans and other postretirement benefit plans"

    for pat in (pat1, pat2):
        result = _search_regex(text, pat)
        if result is not None:
            return result

    raise ValueError("Could not find pension plan contribution amount in text.")

def calculate_percentage(part: int, whole: int) -> float:
    return (part / whole) * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of pension/post-retirement contributions in other long-term liabilities.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    total_other_liabilities = extract_other_long_term_liabilities_total(SCENARIO_TEXT)
    pension_contribution = extract_pension_plan_contributions(SCENARIO_TEXT)
    percent = calculate_percentage(pension_contribution, total_other_liabilities)

    answer = f"{percent:.1f}%"  # one decimal place as in expected answer

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
