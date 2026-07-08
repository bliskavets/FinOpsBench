import argparse

from tools_augmented import (
    get_acquisition_id_by_target,
    get_item_amount,
    compute_percentage,
    prettify_percentage,
)

def main():
    """Derive: Goodwill as a % of Net Assets for the Implex transaction.

    Logical path (multi-hop):
        1. Identify the unique acquisition record for target "Implex".
        2. Pull the Goodwill monetary amount for that acquisition.
        3. Pull the Net Assets Acquired amount for the same acquisition.
        4. Compute Goodwill ÷ Net Assets × 100 (rounded to 1 decimal place).
        5. Convert numeric result to human-readable percentage string.
    """

    parser = argparse.ArgumentParser(description="Compute goodwill percentage (augmented env)")
    parser.add_argument("--output", required=True, help="Where to write the final answer string")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Locate acquisition row for Implex (returns acquisition_id)
    # ------------------------------------------------------------------
    acq_id = get_acquisition_id_by_target("Implex")
    if acq_id is None:
        raise RuntimeError("Implex acquisition not found in database – cannot proceed")

    # ------------------------------------------------------------------
    # Step-2  Retrieve individual financial line-items for that acquisition
    # ------------------------------------------------------------------
    goodwill_amt = get_item_amount(acq_id, "goodwill")
    net_assets_amt = get_item_amount(acq_id, "net assets acquired")

    # ------------------------------------------------------------------
    # Step-3  Perform percentage computation (1-decimal rounding)
    # ------------------------------------------------------------------
    goodwill_pct = compute_percentage(goodwill_amt, net_assets_amt, decimals=1)

    # ------------------------------------------------------------------
    # Step-4  Pretty print & persist answer
    # ------------------------------------------------------------------
    answer_str = prettify_percentage(goodwill_pct)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
