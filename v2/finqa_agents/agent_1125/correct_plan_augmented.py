import argparse

from tools_augmented import (
    resolve_movement_type_id,
    get_award_movement_shares,
    get_price_metric,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the approximate fair value of the shares vested in 2009 using the *augmented* tool set."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: translate the human-readable movement code 'vested' into its
    #         numeric ID (the augmented DB uses an indirection table).
    # ------------------------------------------------------------------
    vested_type_id = resolve_movement_type_id("vested")
    if vested_type_id is None:
        raise RuntimeError("Could not resolve movement type id for 'vested'.")

    # ------------------------------------------------------------------
    # Step-2: fetch the *absolute* number of shares that vested in 2009.
    # ------------------------------------------------------------------
    vested_shares_2009 = get_award_movement_shares(year=2009, movement_type_id=vested_type_id)

    # ------------------------------------------------------------------
    # Step-3: obtain the weighted-average market value per share for those
    #         2009 vestings (stored under metric key 'wa_mv_vesting').
    # ------------------------------------------------------------------
    price_per_share_2009 = get_price_metric(year=2009, metric="wa_mv_vesting")

    # ------------------------------------------------------------------
    # Step-4: compute the approximate fair value.
    # ------------------------------------------------------------------
    fair_value = vested_shares_2009 * price_per_share_2009

    answer = f"{fair_value:.2f}"

    # Write the answer to the designated output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
