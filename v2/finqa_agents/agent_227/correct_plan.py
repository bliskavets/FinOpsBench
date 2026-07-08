import argparse

# Import the abstractions the agent will later have access to
from tools import (
    get_company_value_on_date,
    calculate_percentage_return,
    list_available_companies,
)


APPLE_LABEL_CANDIDATES = [
    "Apple Inc.",        # exact label used when the DB was generated
    "Apple",             # additional fallback spellings (defensive coding)
    "Apple Inc",         # without the period
]

START_DATE = "2006-09-30"
END_DATE = "2011-09-30"


def find_apple_label() -> str:
    """Return the canonical label for Apple as stored in the DB.

    We scan the list of available company/index names and match it against
    common candidates for Apple Inc. This keeps the code resilient to small
    label changes between the basic and augmented DB versions.
    """
    available = set(name.lower() for name in list_available_companies())
    for cand in APPLE_LABEL_CANDIDATES:
        if cand.lower() in available:
            return cand  # found the matching label
    raise RuntimeError("Apple Inc. label not found in the database. Candidates tried: " + ", ".join(APPLE_LABEL_CANDIDATES))


def main(output_path: str):
    # Identify the correct label for Apple Inc. in the database
    apple_label = find_apple_label()

    # Retrieve the synthetic $100-basis cumulative values for the start and end dates
    start_val = get_company_value_on_date(apple_label, START_DATE)
    end_val = get_company_value_on_date(apple_label, END_DATE)

    if start_val is None or end_val is None:
        raise ValueError("Missing data for Apple Inc. on start or end date."
                         f" start_val={start_val}, end_val={end_val}")

    # Compute the cumulative percentage return over the 5-year period
    cumulative_pct = calculate_percentage_return(start_val, end_val)

    answer = f"{cumulative_pct}%"

    # Persist the answer so that the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
