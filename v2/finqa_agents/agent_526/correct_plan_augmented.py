import argparse

from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_metric_amount_for_year,
    add_two_numbers,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # 1. Resolve natural-language identifiers to surrogate keys
    marathon_id = get_company_id("Marathon Oil")
    aro_metric_id = get_metric_id("asset retirement obligations")

    # 2. Fetch individual year amounts (in millions)
    aro_2007 = get_metric_amount_for_year(marathon_id, aro_metric_id, 2007)
    aro_2008 = get_metric_amount_for_year(marathon_id, aro_metric_id, 2008)

    # 3. Aggregate – add the two amounts
    total_aro = add_two_numbers(aro_2007, aro_2008)

    # 4. Persist answer for evaluation harness
    with open(args.output, "w") as fp:
        fp.write(str(total_aro))


if __name__ == "__main__":
    main()
