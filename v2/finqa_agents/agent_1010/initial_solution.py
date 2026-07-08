import argparse
import re
import json

def extract_rental_expenses(text: str):
    """Return a dict mapping year -> expense in million dollars (float)."""
    # We look for the specific sentence that mentions the three years 2009, 2008, 2007
    # Example: "rental expense for operating leases was approximately $ 57.2 million , $ 49.0 million and $ 26.6 million during the years ended december 31 , 2009 , 2008 and 2007 , respectively ."
    pattern = re.compile(
        r"rental expense for operating leases was approximately\s*\$\s*([\d\.]+)\s*million\s*,\s*\$\s*([\d\.]+)\s*million\s*and\s*\$\s*([\d\.]+)\s*million[\s\S]*?2009[\s,]+2008[\s,]+and[\s,]+2007",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate rental expense figures in the provided scenario text.")

    # According to the wording, the numbers correspond to 2009, 2008, 2007 in that order.
    expense_2009 = float(match.group(1))
    expense_2008 = float(match.group(2))
    expense_2007 = float(match.group(3))

    return {2009: expense_2009, 2008: expense_2008, 2007: expense_2007}


def compute_percentage_change(old: float, new: float) -> float:
    """Compute percentage change from old -> new as a percentage."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing rental expense percentage change.")
    parser.add_argument("--output", required=True, help="File path to write the answer string to.")
    args = parser.parse_args()

    # Scenario description (the agent will not receive the table, but our script has access for computing the ground-truth)
    scenario_text = (
        "note 9 .\n"
        "commitments and contingencies operating leases we are obligated under noncancelable operating leases for corporate office space , warehouse and distribution facilities , trucks and certain equipment .\n"
        "the future minimum lease commitments under these leases at december 31 , 2009 are as follows ( in thousands ) : years ending december 31: .\n"
        "rental expense for operating leases was approximately $ 57.2 million , $ 49.0 million and $ 26.6 million during the years ended december 31 , 2009 , 2008 and 2007 , respectively .\n"
        "we guarantee the residual values of the majority of our truck and equipment operating leases .\n"
        "the residual values decline over the lease terms to a defined percentage of original cost .\n"
        "in the event the lessor does not realize the residual value when a piece of equipment is sold , we would be responsible for a portion of the shortfall .\n"
        "similarly , if the lessor realizes more than the residual value when a piece of equipment is sold , we would be paid the amount realized over the residual value .\n"
        "had we terminated all of our operating leases subject to these guarantees at december 31 , 2009 , the guaranteed residual value would have totaled approximately $ 27.8 million .\n"
    )

    expenses = extract_rental_expenses(scenario_text)
    pct_change = compute_percentage_change(expenses[2008], expenses[2009])

    # Round to nearest integer as per expected answer format ("17%")
    final_answer = f"{round(pct_change):d}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()