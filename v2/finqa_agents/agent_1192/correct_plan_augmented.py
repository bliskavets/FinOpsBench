import argparse

from tools_augmented import (
    list_available_accounts,
    get_account_id_by_name,
    get_account_balance,
)


def find_dsi_account_id() -> int:
    """Helper that discovers the numeric id for the *Deferred Sales Inducements* account.

    The logic intentionally performs one extra hop (listing accounts) so that an
    agent would have to replicate a similar discovery process instead of
    hard-coding the id.
    """
    for acc_name in list_available_accounts():
        if acc_name.lower() == "deferred sales inducements":
            return get_account_id_by_name(acc_name)

    raise RuntimeError("Deferred Sales Inducements account not found in DB")


def compute_net_change_2010() -> int:
    """Compute END – BEGIN balance for the DSI account for calendar year 2010."""
    account_id = find_dsi_account_id()

    begin_bal = get_account_balance(account_id, 2010, "BEGIN")
    end_bal = get_account_balance(account_id, 2010, "END")

    return int(end_bal - begin_bal)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the answer using the *augmented* tool set only."
    )
    parser.add_argument("--output", required=True, help="Output file path for the answer")
    args = parser.parse_args()

    answer = compute_net_change_2010()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
