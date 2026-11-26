import csv

rows = [
    ["ticket_id", "customer_name", "email", "category", "status", "created_date", "message"],
    ["101", "  anita sharma ", "anita@example.com", "Billing", "OPEN", "2026-11-01", "Charged twice for order #441"],
    ["101", "  anita sharma ", "anita@example.com", "Billing", "OPEN", "2026-11-01", "Charged twice for order #441"],
    ["102", "ROHIT VERMA", "", "Login", "Closed", "15/11/2026", "Cannot reset my password"],
    ["103", "meera nair  ", "meera@example.com", "  REFUND ", "Pending ", "11-20-2026", "Need refund for damaged item"],
    ["104", "", "ghost@example.com", "General", "open", "2026-11-22", ""],
    ["105", "  vikram singh", "vikram@example.com", "shipping", "OPEN", "2026/11/25", "Package stuck at hub"],
]

with open("data/raw_tickets.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerows(rows)

print("Created data/raw_tickets.csv")