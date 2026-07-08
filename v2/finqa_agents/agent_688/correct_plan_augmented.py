import argparse

from tools_augmented import (
    find_grant_ids_by_date,
    get_grant_fair_value_million,
    get_component_amount_million,
    difference,
    percentage,
)

JULY_GRANT_DATE = "2011-07-01"
POST_MERGER_COMPONENT_NAME = "post_merger_services"


def main():
    parser = argparse.ArgumentParser(
        description="Correct augmented plan – compute percentage of July-2011 performance share value not related to post-merger services using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # 1️⃣ Locate the relevant grant (there should be exactly one for 2011-07-01)
    grant_ids = find_grant_ids_by_date(JULY_GRANT_DATE)
    if not grant_ids:
        raise RuntimeError("No grant record found for 2011-07-01 in the database.")
    if len(grant_ids) > 1:
        # In case of data issues, pick the first but warn via exception to surface the anomaly
        raise RuntimeError("Multiple grants found for the target date; expected unique row.")

    jul_grant_id = grant_ids[0]

    # 2️⃣ Fetch high-level total fair value for that grant
    total_millions = get_grant_fair_value_million(jul_grant_id)
    if total_millions is None:
        raise RuntimeError("Total fair value missing for the identified July-2011 grant.")

    # 3️⃣ Retrieve the component amount that relates to post-merger services
    post_merger_millions = get_component_amount_million(jul_grant_id, POST_MERGER_COMPONENT_NAME)
    if post_merger_millions is None:
        raise RuntimeError("Post-merger component not found for the July-2011 grant.")

    # 4️⃣ Compute non-post-merger value and its percentage share
    non_post_merger_millions = difference(total_millions, post_merger_millions)
    pct_non_post_merger = percentage(non_post_merger_millions, total_millions)

    # 5️⃣ Format as required (one decimal place with % sign)
    answer = f"{pct_non_post_merger:.1f}%"

    # 6️⃣ Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
