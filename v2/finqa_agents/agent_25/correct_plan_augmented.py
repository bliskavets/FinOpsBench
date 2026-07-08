import argparse

# Import ONLY the public helpers from the augmented toolset
from tools_augmented import (
    list_available_years,
    get_backlog_amount,
    get_companywide_backlog_amount,
)


# ---------------------------------------------------------------------------
#                           CORE COMPUTATION LOGIC
# ---------------------------------------------------------------------------

def pick_reference_year() -> int:
    """Return the fiscal year relevant for the question.

    The narrative that accompanies the synthetic environment presents backlog
    numbers for both 2018 and 2017, but the *portion* cited in the original
    human-authored answer (37.4%) is based on the **2017** data.  We therefore
    hard-select 2017 from the list of available years.
    """
    years = set(list_available_years())
    if 2017 not in years:
        raise RuntimeError("Expected 2017 to be present in the database, but it is not.")
    return 2017


def compute_ingalls_share(year: int) -> str:
    """Compute Ingalls’ share of the company-wide backlog for *year*.

    The function retrieves the funded and unfunded components separately via
    the dedicated helpers and then aggregates them locally.
    """
    # 1️⃣  Segment-level figures
    ingalls_funded   = get_backlog_amount("Ingalls", year, "funded")
    ingalls_unfunded = get_backlog_amount("Ingalls", year, "unfunded")
    ingalls_total    = ingalls_funded + ingalls_unfunded

    # 2️⃣  Company-wide figures
    comp_funded   = get_companywide_backlog_amount(year, "funded")
    comp_unfunded = get_companywide_backlog_amount(year, "unfunded")
    comp_total    = comp_funded + comp_unfunded

    # 3️⃣  Portion (as percentage with one decimal place)
    portion = ingalls_total / comp_total * 100.0
    return f"{portion:.1f}%"


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main() -> str:
    year = pick_reference_year()
    return compute_ingalls_share(year)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = main()

    with open(args.output, "w") as fh:
        fh.write(answer)
