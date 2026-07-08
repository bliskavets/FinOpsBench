import argparse
import tools


def main():
    parser = argparse.ArgumentParser(description="Compute net change in Entergy New Orleans receivables between 2015 and 2016 using tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the exact company name stored inside the DB.
    # ------------------------------------------------------------------
    # We do not assume we know the exact string – instead discover it via
    # the list_companies() tool and pick the one that contains the words
    # "Entergy New Orleans" (case-insensitive).
    # ------------------------------------------------------------------
    company_name = None
    for comp in tools.list_companies():
        if "entergy new orleans" in comp.lower():
            company_name = comp
            break

    if company_name is None:
        raise RuntimeError("Failed to locate Entergy New Orleans in company list.")

    # ------------------------------------------------------------------
    # 2. Obtain money-pool receivable figures (in thousands of dollars)
    #    for 2016 and 2015 via the dedicated tool.
    # ------------------------------------------------------------------
    receivable_2016 = tools.fetch_receivable_for_year(company_name, 2016)
    receivable_2015 = tools.fetch_receivable_for_year(company_name, 2015)

    # ------------------------------------------------------------------
    # 3. Compute net change: 2016 value minus 2015 value.
    # ------------------------------------------------------------------
    net_change = receivable_2016 - receivable_2015  # keeps the “in thousands” unit

    # ------------------------------------------------------------------
    # 4. Persist the result as a plain string in the requested output file.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
