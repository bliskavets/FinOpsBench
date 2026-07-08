import argparse

# Import augmented tool set
from tools_augmented import (
    get_instrument_id,
    get_fiscal_year_id,
    fetch_one_day_var,
    compute_difference,
)

def main():
    """Derive the net change in interest-rate instruments from FY-2017 to FY-2018.

    The computation is deliberately executed via several helper tools to
    reflect the multi-hop reasoning path expected from an agent:

        1. Resolve the internal *instrument_id* for the human-readable name.
        2. Resolve the primary keys for the two fiscal years of interest.
        3. Pull the one-day VaR values for both (instrument, year) pairs.
        4. Compute their arithmetic difference using a dedicated helper.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Translate the instrument name into its internal surrogate key
    # ------------------------------------------------------------------
    instrument_id = get_instrument_id("interest rate instruments")

    # ------------------------------------------------------------------
    # Step 2: Fetch fiscal-year keys for 2018 (new) and 2017 (old)
    # ------------------------------------------------------------------
    fy2018_id = get_fiscal_year_id(2018)
    fy2017_id = get_fiscal_year_id(2017)

    # ------------------------------------------------------------------
    # Step 3: Retrieve one-day VaR values for each year
    # ------------------------------------------------------------------
    fv_2018 = fetch_one_day_var(instrument_id, fy2018_id)
    fv_2017 = fetch_one_day_var(instrument_id, fy2017_id)

    # ------------------------------------------------------------------
    # Step 4: Compute the net change (2018 – 2017)
    # ------------------------------------------------------------------
    net_change = compute_difference(fv_2018, fv_2017)

    # Persist the result as a plain string (e.g., "8.1")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()