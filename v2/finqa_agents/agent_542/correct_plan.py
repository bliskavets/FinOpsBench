import argparse
from tools import get_services_by_distribution, get_subscribers_for_service


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1) Retrieve *all* pay-distributed television services.
    # --------------------------------------------------------------
    pay_services = get_services_by_distribution("pay")

    # --------------------------------------------------------------
    # 2) For each service, obtain its subscriber / viewer count.
    # --------------------------------------------------------------
    service_to_subs = {
        svc: get_subscribers_for_service(svc) for svc in pay_services
    }

    # --------------------------------------------------------------
    # 3) Identify the **top-2** (highest) subscriber counts among the
    #    pay-distributed services.
    # --------------------------------------------------------------
    top_two_services = sorted(service_to_subs.items(), key=lambda x: x[1], reverse=True)[:2]

    # Optional safety check (not strictly necessary but makes the logic explicit)
    # According to the scenario the expected top-2 are "Discovery HD World" and "Dkiss".
    expected = {"discovery hd world", "dkiss"}
    actual = {svc.lower() for svc, _ in top_two_services}
    assert expected == actual, (
        "The services identified as top-2 do not match expectations. "
        f"Found: {actual}"
    )

    # --------------------------------------------------------------
    # 4) Compute the combined subscribers / viewers (in millions).
    # --------------------------------------------------------------
    combined_total = sum(count for _, count in top_two_services)

    # --------------------------------------------------------------
    # 5) Persist the answer for the evaluation harness.
    # --------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(combined_total))


if __name__ == "__main__":
    main()