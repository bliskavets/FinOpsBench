import argparse
import tools


def main():
    # Step 1: resolve commodity names to internal IDs
    wti_id = tools.get_commodity_id_by_name("WTI Oil")
    natgas_id = tools.get_commodity_id_by_name("Natural Gas")
    if wti_id is None or natgas_id is None:
        raise RuntimeError("Required commodity not found in the DB")

    # Step 2: fetch the 2017 average prices for each commodity
    year = 2017
    wti_price_2017 = tools.get_yearly_average_price(wti_id, year)
    natgas_price_2017 = tools.get_yearly_average_price(natgas_id, year)
    if wti_price_2017 is None or natgas_price_2017 is None:
        raise RuntimeError("Missing price data for year 2017")

    # Step 3: compute the percentage relationship
    answer = tools.calculate_percentage(natgas_price_2017, wti_price_2017, precision=2)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
