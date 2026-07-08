import argparse

# ---------------------------------------------------------------------------
# Make sure the *augmented* SQLite DB with its complex star-schema exists
# **before** we import any tool that relies on it.  The creator function is
# idempotent, so it is safe to invoke on every run.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database, DB_PATH  # type: ignore

# Import the full tool-set that operates on the augmented database.
from tools_augmented import (
    get_product_id_by_exact_name,
    get_measure_id_by_exact_name,
    get_measure_value,
    compute_percentage_growth,
)

###############################################################################
# Helper for pretty-printing percentages
###############################################################################

def format_percentage(value: float) -> str:
    """Return a human-friendly percentage string (trims trailing zeros)."""
    txt = f"{value:.2f}"
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    return txt + "%"

###############################################################################
# Correct plan – now with explicit multi-hop calls on the augmented schema
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the growth rate of LOCOM loans held-for-sale from 2009 to 2010 using the augmented DB."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1️⃣ Ensure the augmented DB exists.
    create_database(DB_PATH)

    # 2️⃣ Resolve *names* to *IDs* (first hop for each).
    product_name = "loans_held_for_sale_locom"
    measure_name = "fair_value"
    product_id = get_product_id_by_exact_name(product_name)  # hop #1
    measure_id = get_measure_id_by_exact_name(measure_name)  # hop #2

    # 3️⃣ Fetch the numeric values for each year (another hop per call).
    fv_2009 = get_measure_value(product_id, "2009", measure_id)  # hop #3
    fv_2010 = get_measure_value(product_id, "2010", measure_id)  # hop #4

    # 4️⃣ Compute the percentage growth.
    growth = compute_percentage_growth(fv_2009, fv_2010)          # hop #5 (logical, no DB)

    # 5️⃣ Format & persist the answer.
    answer = format_percentage(growth)
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
