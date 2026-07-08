import argparse

from tools_augmented import (
    search_acquisitions_by_keyword,
    get_specific_share_issuance,
    convert_thousands_to_dollars,
    convert_currency,
    round_to_single_decimal,
)


# ----------------------------------------------------------------------------
# Internal helper logic (mirrors what a strong agent should be able to do)
# ----------------------------------------------------------------------------

def _locate_aeg_acquisition_id() -> int:
    """Return the *primary key* of the AEG deal inside the acquisitions table."""
    # The disclosure always refers to the deal as the "AEG Acquisition" so we
    # can leverage that keyword.
    matches = search_acquisitions_by_keyword("AEG")
    if not matches:
        raise ValueError("Could not locate any acquisition with keyword 'AEG'.")

    # Inspect results – we expect a single hit but guard just in case.
    for row in matches:
        if row["name"].lower().startswith("aeg acquisition"):
            return row["id"]

    # Fall back to the first entry if nothing matches the stricter check.
    return matches[0]["id"]


def _fetch_hologic_common_issuance(acquisition_id: int):
    """Pull the exact issuance data for the Hologic common stock share class."""
    return get_specific_share_issuance(acquisition_id, "Hologic common")


def compute_per_share_fair_value() -> float:
    """Master routine that chains together tool calls to obtain the answer."""
    # 1) Find the acquisition ID corresponding to the AEG deal.
    acquisition_id = _locate_aeg_acquisition_id()

    # 2) Fetch the share issuance record for the common stock.
    issuance = _fetch_hologic_common_issuance(acquisition_id)

    shares_issued = issuance["shares_issued"]
    total_value_thousands = issuance["fair_value_thousands"]
    currency = issuance["currency"]

    # 3) Convert the aggregate fair value into plain USD dollars.
    total_value_dollars = convert_thousands_to_dollars(total_value_thousands)
    total_value_dollars = convert_currency(total_value_dollars, currency, "USD")

    # 4) Basic arithmetic and presentation formatting.
    per_share = total_value_dollars / shares_issued
    return round_to_single_decimal(per_share)


# ----------------------------------------------------------------------------
# CLI entry point – identical signature to other *_plan*.py scripts
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute fair value per Hologic share (augmented DB).")
    parser.add_argument("--output", required=True, help="Destination file for the plain-text answer.")
    args = parser.parse_args()

    answer = compute_per_share_fair_value()

    with open(args.output, "w") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
