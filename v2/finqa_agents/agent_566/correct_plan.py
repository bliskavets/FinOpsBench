import argparse
from pathlib import Path

# Import the high-level tools that the agent will later rely on
from tools import list_operating_companies, get_company_payment


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return ``numerator / denominator`` as a percentage string with the requested precision."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    pct = numerator / denominator * 100.0
    return f"{pct:.{decimals}f}%"


def main(output: Path):
    # ---------------------------------------------------------------------
    # Step 1: Discover which companies are present (illustrates multi-hop)
    # ---------------------------------------------------------------------
    companies = list_operating_companies()

    # We look up the exact display names from the list to avoid any hard-
    # coding mistakes and to demonstrate realistic use of the tools.
    def _find(name_substr: str) -> str:
        for comp in companies:
            if name_substr.lower() in comp.lower():
                return comp
        raise ValueError(f"Could not find company containing substring '{name_substr}' in DB.")

    new_orleans_name = _find("new orleans")
    texas_name = _find("texas")

    # ---------------------------------------------------------------------
    # Step 2: Fetch the numeric amounts for each company
    # ---------------------------------------------------------------------
    new_orleans_payment = get_company_payment(new_orleans_name)
    texas_payment = get_company_payment(texas_name)

    # Defensive programming: make sure we actually retrieved numbers
    if new_orleans_payment is None or texas_payment is None:
        raise RuntimeError("Failed to retrieve payment figures from the database.")

    # ---------------------------------------------------------------------
    # Step 3: Compute the requested percentage
    # ---------------------------------------------------------------------
    answer = compute_percentage(new_orleans_payment, texas_payment, decimals=1)

    # ---------------------------------------------------------------------
    # Step 4: Persist the answer so the evaluation harness can read it
    # ---------------------------------------------------------------------
    output.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the correct multi-hop plan to solve the Entergy payments task.")
    parser.add_argument("--output", type=Path, required=True, help="File where the final answer will be stored.")
    args = parser.parse_args()
    main(args.output)
