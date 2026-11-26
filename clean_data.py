from pathlib import Path

import pandas as pd


def parse_date(value):
    for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%Y/%m/%d"):
        try:
            return pd.to_datetime(value, format=date_format).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            continue
    return pd.NA


project_dir = Path(__file__).resolve().parent
input_path = project_dir / "data" / "raw_tickets.csv"
output_path = project_dir / "data" / "clean_tickets.csv"

tickets = pd.read_csv(input_path)
rows_before = len(tickets)

text_columns = tickets.select_dtypes(include=["object", "string"]).columns
tickets[text_columns] = tickets[text_columns].apply(lambda column: column.str.strip())
tickets[text_columns] = tickets[text_columns].replace(r"^\s*$", pd.NA, regex=True)

tickets["customer_name"] = tickets["customer_name"].str.title()
tickets["category"] = tickets["category"].str.title()
tickets["status"] = tickets["status"].str.lower()

tickets["customer_name"] = tickets["customer_name"].fillna("Unknown")
tickets["email"] = tickets["email"].fillna("Unknown")
tickets = tickets.dropna(subset=["message"])
tickets = tickets.drop_duplicates()

tickets["created_date"] = tickets["created_date"].apply(parse_date)

tickets.to_csv(output_path, index=False)

print(f"Rows before cleaning: {rows_before}")
print(f"Rows after cleaning: {len(tickets)}")
