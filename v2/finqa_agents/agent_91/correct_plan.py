import argparse
from pathlib import Path

from tools import (
    get_authorized_share_count,
    get_par_value_per_share,
    compute_total_par_value,
)


def main():
    parser = argparse.ArgumentParser(description="Compute total common stock par value if all authorised shares are outstanding.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Fetch authorised share count for common stock
    authorised_common_shares = get_authorized_share_count("common")

    # Step 2: Fetch par value per common share
    common_par_value = get_par_value_per_share("common")

    # Guard: Ensure common stock indeed has a par value
    if common_par_value is None:
        raise ValueError("Common stock has no par value recorded in the database – cannot compute total par value.")

    # Step 3: Compute total par value for all authorised common shares
    total_par_value = compute_total_par_value(authorised_common_shares, common_par_value)

    # Step 4: Persist the answer
    Path(args.output).write_text(str(total_par_value))


if __name__ == "__main__":
    main()
