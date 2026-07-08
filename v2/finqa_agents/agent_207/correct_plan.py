import argparse
from pathlib import Path

# Import the abstractions the agent will also have access to
from tools import (
    list_acquisitions,
    get_total_purchase_price,
    get_cash_amount_for_acquisition,
)

def _identify_greenline_acquisition() -> str:
    """Return the exact name of the Greenline acquisition as stored in the DB.

    We purposely do *not* hard-code the name but instead inspect the list of
    acquisitions provided by the helper tool so that the logic demonstrates
    the intended two-hop reasoning path (discover → query → compute).
    """
    candidates = list_acquisitions()
    for name in candidates:
        if "greenline" in name.lower():
            return name
    raise ValueError("Could not locate the Greenline acquisition in the database.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # 1. Identify the correct acquisition record using a generic listing tool
    acquisition_name = _identify_greenline_acquisition()

    # 2. Retrieve the two numerical pieces of data necessary for the ratio
    total_price = get_total_purchase_price(acquisition_name)  # USD thousands
    cash_amount = get_cash_amount_for_acquisition(acquisition_name)  # USD thousands

    # 3. Compute the percentage of cash in the aggregate consideration
    percentage = cash_amount / total_price * 100

    # 4. Format to one decimal place followed by the percent sign
    answer = f"{percentage:.1f}%"

    # 5. Persist the answer so the evaluation harness can read it
    Path(args.output).write_text(answer)

if __name__ == "__main__":
    main()
