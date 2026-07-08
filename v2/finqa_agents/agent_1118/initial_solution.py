import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Data extracted from the disclosure (amounts in millions)
    # Periodic minimum lease payments
    lease_data = {
        "2016": {"operating": 491, "capital": 217},
        "2017": {"operating": 446, "capital": 220},
        "2018": {"operating": 371, "capital": 198},
        "2019": {"operating": 339, "capital": 184},
        "2020": {"operating": 282, "capital": 193},
        "later years": {"operating": 1501, "capital": 575}
    }

    # Total minimum lease payments (provided directly in the note)
    total_minimum_lease_payments = {
        "operating": 3430,  # $ 3430 million
        "capital": 1587     # $ 1587 million
    }

    # 1. Calculate the portion due in 2016 across both operating and capital leases
    due_2016 = lease_data["2016"]["operating"] + lease_data["2016"]["capital"]

    # 2. Calculate the aggregate total minimum lease payments for both categories
    total_payments = total_minimum_lease_payments["operating"] + total_minimum_lease_payments["capital"]

    # 3. Compute the percentage
    percent_due_2016 = (due_2016 / total_payments) * 100

    # Round to one decimal place as shown in the provided answer format (14.1%)
    formatted_answer = f"{percent_due_2016:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(formatted_answer)

if __name__ == "__main__":
    main()
