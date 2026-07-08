import argparse
from pathlib import Path

# Import augmented tool set ---------------------------------------------------
from tools_augmented import (
    search_companies_by_keyword,
    get_company_id,
    get_share_class_id,
    get_authorised_shares,
    get_par_value,
    compute_total_par_value,
)


def main():
    """Derive the total par value for all authorised common shares using ONLY
    the public augmented tools.  The steps intentionally mimic how a human
    analyst—unaware of internal IDs—would navigate the data model:

    1. Discover the exact company name by keyword search.
    2. Retrieve the internal company_id once the exact name is known.
    3. Locate the share-class ID for the *common* equity of that company.
    4. Query the authorised share count for that class.
    5. Obtain the per-share par value.
    6. Multiply to arrive at the aggregate par value.
    """

    parser = argparse.ArgumentParser(description="Compute total common stock par value using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1) Identify the company by keyword (robust to slight name variations)
    # ---------------------------------------------------------------------
    matching_names = search_companies_by_keyword("Skyworks")
    if not matching_names:
        raise RuntimeError("Could not locate company containing keyword 'Skyworks'.")
    # The scenario includes only one such company; pick the first.
    company_name = matching_names[0]

    # ---------------------------------------------------------------------
    # 2) Resolve internal company ID
    # ---------------------------------------------------------------------
    company_id = get_company_id(company_name)

    # ---------------------------------------------------------------------
    # 3) Obtain share-class ID for COMMON stock
    # ---------------------------------------------------------------------
    share_class_id = get_share_class_id(company_id, "common")

    # ---------------------------------------------------------------------
    # 4) Fetch authorised share count
    # ---------------------------------------------------------------------
    authorised_shares = get_authorised_shares(share_class_id)

    # ---------------------------------------------------------------------
    # 5) Fetch per-share par value (should not be None for common stock here)
    # ---------------------------------------------------------------------
    par_value = get_par_value(share_class_id)
    if par_value is None:
        raise ValueError("Common stock appears to have no par value—cannot compute.")

    # ---------------------------------------------------------------------
    # 6) Compute total par value
    # ---------------------------------------------------------------------
    total_par_value = compute_total_par_value(authorised_shares, par_value)

    # ---------------------------------------------------------------------
    # 7) Persist answer as plain string
    # ---------------------------------------------------------------------
    Path(args.output).write_text(str(total_par_value))


if __name__ == "__main__":
    main()
