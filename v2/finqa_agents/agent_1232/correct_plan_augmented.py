import argparse
from tools_augmented import (
    get_event_ids_for_year,
    get_event_financials,
    calculate_event_net_loss,
    sum_losses,
    compute_ratio,
)


def derive_yearly_net_loss(year: int) -> float:
    """Pipeline of tool calls to compute the NET catastrophe loss for a year.

    Steps for a given year (multiple hops):
    1. Retrieve every catastrophe *event_id* for the target year.
    2. For each event, fetch the trio (gross, recovery, cession).
    3. Derive the net loss for that event.
    4. After iterating over all events, aggregate the per-event losses to obtain
       the yearly total (rounded to one decimal, matching the DB summary).
    """
    event_ids = get_event_ids_for_year(year)  # hop 1

    per_event_losses = []
    for eid in event_ids:
        gross, recovery, cession = get_event_financials(eid)  # hop 2 (×n events)
        net = calculate_event_net_loss(gross, recovery, cession)  # hop 3 (×n)
        per_event_losses.append(net)

    yearly_total = sum_losses(per_event_losses)  # hop 4
    return yearly_total


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of 2010 vs 2009 pre-tax catastrophe losses using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Compute yearly net losses via multi-step tool invocations.
    loss_2010 = derive_yearly_net_loss(2010)
    loss_2009 = derive_yearly_net_loss(2009)

    # Final hop: compute ratio rounded to 2 decimals.
    ratio = compute_ratio(loss_2010, loss_2009)

    # Persist answer with two decimal places (string).
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(f"{ratio:.2f}")


if __name__ == "__main__":
    main()
