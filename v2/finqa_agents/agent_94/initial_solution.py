import re
import argparse

# -----------------------------------------------------------------------------
# Step-1 initial_solution.py – Stand-alone script to compute the correct answer
# -----------------------------------------------------------------------------
# We keep only the **publicly visible** scenario description (no tabular data),
# and we programmatically extract the quantities we need (principal & first
#-installment percentage) and then compute the amount payable in *billions*.
# The final answer is written to the path supplied via --output.
# -----------------------------------------------------------------------------

SCENARIO_DESCRIPTION = (
    """
    table of contents notes to consolidated financial statements of american airlines group inc .
    secured financings are collateralized by assets , primarily aircraft , engines , simulators , rotable aircraft parts , airport leasehold rights , route authorities and airport slots .
    at december 31 , 2015 , the company was operating 35 aircraft under capital leases .
    leases can generally be renewed at rates based on fair market value at the end of the lease term for a number of additional years .
    at december 31 , 2015 , the maturities of long-term debt and capital lease obligations are as follows ( in millions ) : .

    ( a ) 2013 credit facilities on june 27 , 2013 , american and aag entered into a credit and guaranty agreement ( as amended , restated , amended and restated or otherwise modified , the 2013 credit agreement ) with deutsche bank ag new york branch , as administrative agent , and certain lenders that originally provided for a $ 1.9 billion term loan facility scheduled to mature on june 27 , 2019 ( the 2013 term loan facility ) and a $ 1.0 billion revolving credit facility scheduled to mature on june 27 , 2018 ( the 2013 revolving facility ) .
    on may 21 , 2015 , american amended and restated the 2013 credit agreement pursuant to which it refinanced the 2013 term loan facility ( the $ 1.9 billion 2015 term loan facility and , together with the 2013 revolving facility , the 2013 credit facilities ) to extend the maturity date to june 2020 and reduce the libor margin from 3.00% ( 3.00 % ) to 2.75% ( 2.75 % ) .
    in addition , american entered into certain amendments to reflect the ability for american to make future modifications to the collateral pledged , subject to certain restrictions .
    the $ 1.9 billion 2015 term loan facility is repayable in annual installments , with the first installment in an amount equal to 1.25% ( 1.25 % ) of the principal amount commencing on june 27 , 2016 and installments thereafter , in an amount equal to 1.0% ( 1.0 % ) of the principal amount , with any unpaid balance due on the maturity date .
    as of december 31 , 2015 , $ 1.9 billion of principal was outstanding under the $ 1.9 billion 2015 term loan facility .
    voluntary prepayments may be made by american at any time .
    """
)


# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def extract_principal_and_percentage(text: str):
    """Return principal (in billions) and first-installment percentage.

    Args:
        text: Full scenario description.
    Returns:
        (principal_billion: float, percentage: float)
    """
    # 1️⃣ PRINCIPAL – look for "$ 1.9 billion 2015 term loan" (robust to spacing)
    principal_pattern = re.compile(
        r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion\s*2015\s*term\s*loan",
        re.IGNORECASE,
    )
    principal_match = principal_pattern.search(text)
    if not principal_match:
        raise ValueError("Principal amount for 2015 term loan facility not found.")
    principal_billion = float(principal_match.group(1))  # already in billions

    # 2️⃣ PERCENTAGE – look for "first installment ... ( 1.25 % )" or "1.25%"
    percent_pattern = re.compile(
        r"first\s+installment[\s\S]*?([0-9]+(?:\.[0-9]+)?)\s*%",
        re.IGNORECASE,
    )
    percent_match = percent_pattern.search(text)
    if not percent_match:
        raise ValueError("First-installment percentage not found in the text.")
    percentage = float(percent_match.group(1))

    return principal_billion, percentage


def compute_first_installment(principal_billion: float, percentage: float) -> float:
    """Compute the first installment amount in *billions* of USD."""
    return principal_billion * (percentage / 100.0)


# -----------------------------------------------------------------------------
# Main CLI entry-point
# -----------------------------------------------------------------------------


def main():  # noqa: D401
    """Parse CLI args, compute answer, write to --output."""
    parser = argparse.ArgumentParser(
        description="Compute the first installment of the $1.9 B 2015 term loan facility payable on 27-Jun-2016 (in billions)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    principal, pct = extract_principal_and_percentage(SCENARIO_DESCRIPTION)
    installment_billion = compute_first_installment(principal, pct)

    # Format to three decimal places as required (e.g., 0.024)
    answer_str = f"{installment_billion:.3f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
