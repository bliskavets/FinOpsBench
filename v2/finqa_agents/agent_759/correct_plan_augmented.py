import argparse
from tools_augmented import (
    get_rate_id,
    get_swap_ids_by_rate,
    get_all_active_swap_ids,
    get_usd_current_notional_for_swaps,
)


def compute_percentage_for_rate(rate_str: str = "3.95%") -> str:
    """Return the share (as a percentage string) of total notional that
    belongs to *active* USD/current swaps carrying the specified interest
    rate.  Formatting omits decimals when the value is an integer.
    """
    # ------------------------------------------------------------------
    # 1. Translate human-readable rate string to internal rate_id.
    # ------------------------------------------------------------------
    rate_id = get_rate_id(rate_str)
    if rate_id is None:
        raise ValueError(f"Rate {rate_str} not found in database")

    # ------------------------------------------------------------------
    # 2. Obtain candidate swaps linked to that rate and intersect with the
    #    universe of active swaps so that inactive positions are ignored.
    # ------------------------------------------------------------------
    candidate_swaps = set(get_swap_ids_by_rate(rate_id))
    active_swaps = set(get_all_active_swap_ids())
    target_swap_ids = list(candidate_swaps & active_swaps)

    # ------------------------------------------------------------------
    # 3. Sum USD/current notionals for (a) the target swaps and (b) *all*
    #    active swaps to establish numerator and denominator.
    # ------------------------------------------------------------------
    target_notional = get_usd_current_notional_for_swaps(target_swap_ids)
    total_notional = get_usd_current_notional_for_swaps(list(active_swaps))

    if total_notional == 0:
        raise ValueError("Total notional is zero; cannot compute percentage")

    percentage = (target_notional / total_notional) * 100

    # ------------------------------------------------------------------
    # 4. Format nicely – if the value is an integer (e.g. 60.0) present as
    #    "60%", else keep two decimal places.
    # ------------------------------------------------------------------
    if percentage.is_integer():
        return f"{int(percentage)}%"
    else:
        return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer using augmented tools")
    parser.add_argument("--output", required=True, help="File to write the answer string to")
    args = parser.parse_args()

    answer = compute_percentage_for_rate("3.95%")

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
