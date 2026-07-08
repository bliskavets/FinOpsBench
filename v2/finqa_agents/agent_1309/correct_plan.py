import argparse
from pathlib import Path

from tools import (
    list_all_usage_events,
    get_usage_amount_billions_by_id,
    get_net_ipo_proceeds_amount,
    compute_percentage,
)


def find_event_id_by_keyword(keyword: str) -> int:
    """Return the id of the first usage event whose description contains `keyword`."""
    keyword_lower = keyword.lower()
    for event in list_all_usage_events():
        if keyword_lower in event["description"].lower():
            return event["id"]
    raise ValueError(f"No event description containing '{keyword}' was found.")


def main(output_path: str):
    # 1) Find the event id corresponding to the escrow funding
    escrow_event_id = find_event_id_by_keyword("escrow account")

    # 2) Retrieve the outflow amount (stored as negative number, billions USD)
    escrow_amount = get_usage_amount_billions_by_id(escrow_event_id)

    # 3) Retrieve the total net proceeds (positive number, billions USD)
    net_proceeds = get_net_ipo_proceeds_amount()

    # 4) Compute the percentage (absolute value of outflow divided by proceeds)
    answer = compute_percentage(escrow_amount, net_proceeds)

    # 5) Write the answer to the requested file
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute what portion of IPO net proceeds funded the escrow account."
    )
    parser.add_argument("--output", required=True, help="Where to write the computed answer")
    args = parser.parse_args()
    main(args.output)
