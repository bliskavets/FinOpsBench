import argparse
import sqlite3
import os

# Data derived from the markdown table contained in the scenario description.
# For rows that contain several expiration years, the square footage is entered for each year
# to simplify querying on a single expiration year.
RAW_DATA = [
    # (property_name, occupied_square_footage, list_of_expiration_years)
    ("4 Overlook Point and other locations, Lincolnshire, Illinois", 1224000, [2017, 2013, 2024]),
    ("2601 Research Forest Drive, The Woodlands, Texas", 414000, [2020]),
    ("DLF City and Unitech Cyber Park, Gurgaon, India", 413000, [2014, 2013, 2015]),
    ("200 E. Randolph Street, Chicago, Illinois", 396000, [2028]),
    ("2300 Discovery Drive, Orlando, Florida", 364000, [2020]),
    ("199 Water Street, New York, New York", 319000, [2018]),
    ("7201 Hewitt Associates Drive, Charlotte, North Carolina", 218000, [2015]),
]

def create_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS leased_properties")

    # Create table
    cur.execute(
        """
        CREATE TABLE leased_properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_name TEXT NOT NULL,
            occupied_square_footage INTEGER NOT NULL,
            lease_expiration_year INTEGER NOT NULL
        )
        """
    )

    # Insert rows
    for prop_name, sqft, years in RAW_DATA:
        for year in years:
            cur.execute(
                "INSERT INTO leased_properties (property_name, occupied_square_footage, lease_expiration_year) VALUES (?,?,?)",
                (prop_name, sqft, year),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()