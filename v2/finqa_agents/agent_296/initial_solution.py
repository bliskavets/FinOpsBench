import argparse

def calculate_percentage():
    # Values extracted from the provided table in the scenario description
    common_stock_under_stock_and_option_plans = 17739
    common_stock_under_vertex_purchase_plan = 842
    common_stock_under_vertex_401k_plan = 270
    total_common_stock = 18851

    # Calculate the percentage of the total common stock that is under the Vertex 401(k) plan
    percentage = (common_stock_under_vertex_401k_plan / total_common_stock) * 100

    # Round to one decimal place to match the required format (e.g., 1.4%)
    percentage_rounded = round(percentage, 1)

    # Return the formatted percentage string
    return f"{percentage_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate the percentage of total common stock under the Vertex 401(k) plan.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    result = calculate_percentage()

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()