import argparse
from tools_augmented import (
    find_services_by_distribution,
    get_latest_subscribers,
    get_service_name,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute combined subscribers (in millions) for the top-2 pay TV services using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Obtain *all* service IDs that belong to the 'pay' distribution.
    # ------------------------------------------------------------------
    pay_service_ids = find_services_by_distribution("pay")
    if not pay_service_ids:
        raise RuntimeError("No pay-distribution services found in DB – something is wrong.")

    # ------------------------------------------------------------------
    # 2) Build a list of tuples (service_id, subscribers_mln)
    # ------------------------------------------------------------------
    id_to_subs = [
        (sid, get_latest_subscribers(sid)) for sid in pay_service_ids
    ]

    # ------------------------------------------------------------------
    # 3) Sort by subscriber count descending and keep top-2.
    # ------------------------------------------------------------------
    id_to_subs.sort(key=lambda x: x[1], reverse=True)
    top_two = id_to_subs[:2]

    # For transparency we could collect their names (not essential for math)
    top_two_names = [get_service_name(sid) for sid, _ in top_two]

    # ------------------------------------------------------------------
    # 4) Compute combined total in millions.
    # ------------------------------------------------------------------
    combined_total = sum(subs for _, subs in top_two)

    # Optional sanity check – we expect Discovery HD World and Dkiss.
    expected = {"discovery hd world", "dkiss"}
    actual = {name.lower() for name in top_two_names}
    assert expected == actual, f"Unexpected top-2 pay services: {actual}"

    # ------------------------------------------------------------------
    # 5) Persist answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(combined_total))


if __name__ == "__main__":
    main()
