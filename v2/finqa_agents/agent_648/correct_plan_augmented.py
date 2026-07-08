import argparse
from typing import Optional

from tools_augmented import (
    list_investments_by_target,
    get_stake_percentage_by_investment,
    get_investment_amount,
    convert_to_usd,
    calculate_total_enterprise_value,
)

TARGET_COMPANY = "UTI Asset Management Company and affiliate"


def _find_tev_for_target(target_company: str) -> Optional[float]:
    """Walk through all investments targeting *target_company* and return the
    first valid enterprise value that can be derived. If none can be derived
    (missing data), returns None.
    """
    inv_ids = list_investments_by_target(target_company)
    if not inv_ids:
        return None

    for inv_id in inv_ids:
        stake = get_stake_percentage_by_investment(inv_id)
        amt_tuple = get_investment_amount(inv_id)
        if stake is None or amt_tuple is None:
            # incomplete record – skip
            continue
        amount_raw, currency = amt_tuple
        # Convert to USD (function will return same value for USD)
        amount_usd = convert_to_usd(amount_raw, currency)
        if amount_usd is None:
            # unknown currency, skip
            continue
        try:
            tev = calculate_total_enterprise_value(amount_usd, stake)
            return tev
        except ValueError:
            continue
    # Nothing yielded a valid result
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Compute total enterprise value using augmented toolset."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written."
    )
    args = parser.parse_args()

    tev = _find_tev_for_target(TARGET_COMPANY)
    if tev is None:
        raise RuntimeError("Unable to derive TEV – required investment data missing.")

    answer_str = f"{tev:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
