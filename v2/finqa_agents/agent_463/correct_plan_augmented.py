import argparse
from tools_augmented import (
    resolve_company_identifier,
    get_year_end_cumulative_return,
    calculate_percentage_return,
)

# ---------------------------------------------------------------------------
# Constants that define our five-year window
# ---------------------------------------------------------------------------
_START_YEAR = 2006
_END_YEAR = 2011
# We purposely use a *non-canonical* identifier to demonstrate that the
# augmented toolbox can resolve aliases as well.
_COMPANY_IDENTIFIER = "Ball Corp."


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def compute_five_year_return() -> str:
    """Return the rounded five-year shareholder return for Ball Corporation.

    The computation follows three distinct hops using the augmented toolbox:
        1. resolve_company_identifier      → company_id
        2. get_year_end_cumulative_return  → numerical values for the start & end
        3. calculate_percentage_return     → human-readable percentage string
    """

    # 1. Map the human identifier (ticker / name / alias) to the internal id.
    company_id = resolve_company_identifier(_COMPANY_IDENTIFIER)
    if company_id is None:
        raise RuntimeError(f"Unable to resolve identifier '{_COMPANY_IDENTIFIER}' to a company_id")

    # 2. Retrieve the cumulative return figures for the boundary years.
    start_value = get_year_end_cumulative_return(company_id, _START_YEAR)
    end_value = get_year_end_cumulative_return(company_id, _END_YEAR)

    if start_value is None or end_value is None:
        raise RuntimeError("Missing cumulative return data for one of the boundary years")

    # 3. Transform the two raw numbers into the reported percentage.
    return calculate_percentage_return(start_value, end_value)


# ---------------------------------------------------------------------------
# Entry-point – compliant with the evaluation harness
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Derive five-year return using augmented tools")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    answer = compute_five_year_return()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
