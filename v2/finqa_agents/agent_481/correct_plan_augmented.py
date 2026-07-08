import argparse
import os

# Prior step: we rely on the augmented DB being present **before** we call any
# tool.  When the evaluation harness executes this module directly (without
# having run the DB-generator first) we must create / refresh the SQLite file
# on-the-fly.  Importing the generator and running its `main()` function is the
# most robust way to accomplish that.

from synthetic_db_generator_augmented import main as build_augmented_db

# All high-level abstractions that the agent will later use come from
# `tools_augmented`.  We merely import and invoke them in a deterministic way.
from tools_augmented import (
    list_restructuring_programs,
    get_charge_breakdown,
    sum_numbers,
    get_diluted_eps,
    compute_square_ratio,
    multiply,
    round_to_single_decimal,
)

DB_PATH = "synthetic_finance.db"  # must match path used inside the tools

###############################################################################
# Helper utilities                                                             #
###############################################################################

def ensure_database_exists() -> None:
    """Create the augmented SQLite database if it does not yet exist."""
    if not os.path.exists(DB_PATH):
        build_augmented_db(DB_PATH)


def locate_allied_program() -> str:
    """Return the exact programme name for the Allied integration."""
    for pname in list_restructuring_programs():
        if "allied" in pname.lower():
            return pname
    raise ValueError("Allied integration programme not found in DB – available: %s" % list_restructuring_programs())


def yearly_total(program: str, year: int) -> float:
    """Aggregate category breakdown into a single total for *year*."""
    breakdown = get_charge_breakdown(program, year)
    amounts = [amt for _cat, amt in breakdown]
    return sum_numbers(amounts)


###############################################################################
# Main deterministic solver                                                    #
###############################################################################

def main() -> str:
    # 0️⃣  Make sure the DB is ready
    ensure_database_exists()

    # 1️⃣  Identify the restructuring programme that relates to Allied
    allied_program = locate_allied_program()

    # 2️⃣  Collect total charges for 2009 and 2010
    charge_2009 = yearly_total(allied_program, 2009)
    charge_2010 = yearly_total(allied_program, 2010)

    # 3️⃣  Compute square of the ratio (2009 / 2010)
    square_ratio = compute_square_ratio(charge_2009, charge_2010)

    # 4️⃣  Fetch diluted EPS for 2008 and scale
    eps_2008 = get_diluted_eps(2008)
    scaled_value = multiply(square_ratio, eps_2008)

    # 5️⃣  Round to one decimal place
    answer = round_to_single_decimal(scaled_value)

    return str(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(result)
