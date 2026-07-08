import argparse

from tools import (
    get_total_printing_papers_sales_millions,
    get_region_printing_papers_sales_billion,
    convert_billions_to_millions,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan (non-agentic):                                   
# 1. Obtain 2014 global Printing-Papers sales (millions USD).
# 2. Obtain 2014 North-American Printing-Papers net sales (billions USD).
# 3. Convert the regional figure from billions → millions.
# 4. Compute the percentage the regional figure represents of the global one.
# 5. Write the percentage followed by the "%" symbol to the requested file.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: total sales (millions)
    total_2014_mn = get_total_printing_papers_sales_millions(2014)

    # Step 2: NA sales (billions)
    na_2014_bn = get_region_printing_papers_sales_billion("North America", 2014)

    # Step 3: convert to millions
    na_2014_mn = convert_billions_to_millions(na_2014_bn)

    # Step 4: compute percentage
    pct = calculate_percentage(na_2014_mn, total_2014_mn)

    # Step 5: output
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{pct}%")


if __name__ == "__main__":
    main()