import argparse
from pathlib import Path

# Import the public tools that the agent will also have access to
from tools import (
    list_available_acquisitions,
    get_aggregate_purchase_price_million,
    get_committed_site_count,
    million_to_dollars,
    compute_unit_cost,
    format_cost_for_reporting,
)


def select_colombia_movil_acquisition() -> str:
    """Return the exact acquisition name that corresponds to the Colombia Movil deal.

    We do not hard-code the name; instead we look for a name that contains the
    key words "Colombia" and "Movil" so that the logic still works if other
    irrelevant rows are added to the database.
    """
    for name in list_available_acquisitions():
        lowered = name.lower()
        if "colombia" in lowered and "movil" in lowered:
            return name
    raise ValueError("Could not locate the Colombia Movil acquisition in the database.")


def compute_final_answer() -> int:
    """Follow the same multi-step calculation logic the agent is expected to perform."""
    # 1) Identify the correct acquisition record
    acquisition_name = select_colombia_movil_acquisition()

    # 2) Fetch the aggregate purchase price (in millions of USD)
    total_price_million = get_aggregate_purchase_price_million(acquisition_name)

    # 3) Convert that figure into plain dollars
    total_price_dollars = million_to_dollars(total_price_million)

    # 4) Fetch the relevant tower count (committed / contractual maximum)
    tower_count = get_committed_site_count(acquisition_name)

    # 5) Compute the raw per-tower cost in dollars
    unit_cost_dollars = compute_unit_cost(total_price_dollars, tower_count)

    # 6) Apply the reporting convention (×10 and round to nearest integer)
    report_value = format_cost_for_reporting(unit_cost_dollars)
    return report_value


def main():
    parser = argparse.ArgumentParser(description="Derive the cost per tower for the Colombia Movil acquisition using available tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    answer_int = compute_final_answer()

    # Ensure the parent directory exists (useful in automated runners)
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
