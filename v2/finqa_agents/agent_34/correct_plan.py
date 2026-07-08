import argparse
from pathlib import Path
from tools import (
    get_company_value_by_year,
    calculate_percentage_growth,
)


def main(output_path: str):
    """Compute the percentage growth of The Priceline Group Inc. from 2014 to 2015 using the exposed tools."""

    company_name = "The Priceline Group Inc."
    year_start, year_end = 2014, 2015

    # 1. Collect the two yearly values via the database abstraction tool.
    value_2014 = get_company_value_by_year(company_name, year_start)
    value_2015 = get_company_value_by_year(company_name, year_end)

    if value_2014 is None or value_2015 is None:
        raise ValueError(
            "Required data missing from database: cannot compute growth."
        )

    # 2. Calculate the percentage growth using the dedicated tool.
    growth_str = calculate_percentage_growth(value_2014, value_2015, decimals=1)

    # 3. Persist the answer to the designated output file.
    output_path = Path(output_path)
    output_path.write_text(growth_str, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage growth for The Priceline Group Inc. between 2014 and 2015 using provided tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the answer will be written.",
    )

    args = parser.parse_args()
    main(args.output)
