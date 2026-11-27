from datetime import datetime
from pathlib import Path

DATA_FILE = Path(__file__).with_name("transaction_data.txt")


def calculate_fine(due_date, return_date=None):
    if return_date is None:
        return_date = datetime.now().strftime("%Y-%m-%d")

    due = datetime.strptime(due_date, "%Y-%m-%d")
    returned = datetime.strptime(return_date, "%Y-%m-%d")
    days_late = max(0, (returned - due).days)

    return sum((day - 1) // 7 + 1 for day in range(1, days_late + 1))


def save_record(
    book_name,
    borrower,
    due_date,
    return_date,
    amount,
    book_id="",
    paid=False,
):
    """Save one record permanently."""
    paid_status = "paid" if paid else "unpaid"
    with DATA_FILE.open("a", encoding="utf-8") as file:
        file.write(
            f"{book_name}|{borrower}|{due_date}|{return_date}|{amount}|"
            f"{book_id}|{paid_status}\n"
        )


def get_all_records():
    """Read all saved records."""
    all_records = []
    if not DATA_FILE.exists():
        return all_records

    with DATA_FILE.open("r", encoding="utf-8") as file:
        lines = file.readlines()

    for line in lines:
        line = line.strip()
        if not line:
            continue

        parts = line.split("|")
        if len(parts) < 5:
            raise ValueError(f"Invalid transaction record: {line}")

        all_records.append({
            "record_id": len(all_records) + 1,
            "book": parts[0],
            "borrower": parts[1],
            "due": parts[2],
            "returned": parts[3],
            "amount": float(parts[4]),
            "book_id": parts[5] if len(parts) > 5 else "",
            "paid": len(parts) > 6 and parts[6].lower() == "paid",
        })

    return all_records


def get_student_records(username):
    username = username.strip().lower()
    return [
        record for record in get_all_records()
        if record["borrower"].strip().lower() == username
    ]


def get_unpaid_records(username=None):
    records = get_all_records()
    if username is not None:
        username = username.strip().lower()
        records = [
            record for record in records
            if record["borrower"].strip().lower() == username
        ]
    return [
        record for record in records
        if record["amount"] > 0 and not record["paid"]
    ]


def mark_record_paid(record_id, borrower=None):
    if not DATA_FILE.exists():
        return False, "No transaction records found."

    with DATA_FILE.open("r", encoding="utf-8") as file:
        lines = file.readlines()

    current_record_id = 0
    for line_index, line in enumerate(lines):
        if not line.strip():
            continue

        current_record_id += 1
        if current_record_id != record_id:
            continue

        parts = line.strip().split("|")
        if len(parts) < 5:
            raise ValueError(f"Invalid transaction record: {line.strip()}")
        if borrower is not None and parts[1].strip().lower() != borrower.strip().lower():
            return False, "This fine does not belong to your account."
        if float(parts[4]) <= 0:
            return False, "This record has no fine to pay."
        if len(parts) > 6 and parts[6].lower() == "paid":
            return False, "This fine is already marked as paid."

        while len(parts) < 7:
            parts.append("")
        parts[6] = "paid"
        lines[line_index] = "|".join(parts) + "\n"

        with DATA_FILE.open("w", encoding="utf-8") as file:
            file.writelines(lines)
        return True, "Fine marked as paid."

    return False, "Transaction record not found."


def show_unpaid_records():
    records = get_unpaid_records()
    print("\n" + "=" * 70)
    print("UNPAID RETURNED-BOOK FINES")
    print("=" * 70)
    if not records:
        print("No unpaid returned-book fines.")
        return

    total = 0
    for record in records:
        book = record["book_id"] or record["book"]
        print(
            f"#{record['record_id']} {book} — {record['borrower']}: "
            f"₱{record['amount']:.2f}"
        )
        total += record["amount"]
    print(f"Total unpaid returned-book fines: ₱{total:.2f}")


def show_billing():
    """Show all records and total amount."""
    records = get_all_records()
    
    print("")
    print("=" * 55)
    print("        LIBRARY BILLING SUMMARY")
    print("=" * 55)
    
    if len(records) == 0:
        print("        No records found.")
        print("=" * 55)
        print("")
        return
    
    print("Book Name".ljust(25) + "Borrower".ljust(15) + "Amount".ljust(12) + "Status")
    print("-" * 55)
    
    total = 0
    for rec in records:
        if rec["amount"] == 0:
            status = "No fine"
        elif rec["paid"]:
            status = "Paid"
        else:
            status = "Unpaid"
            total += rec["amount"]
        print(
            rec["book"].ljust(25)
            + rec["borrower"].ljust(15)
            + f"₱{rec['amount']:.2f}".ljust(12)
            + status
        )
    
    print("-" * 55)
    print("TOTAL UNPAID".ljust(40) + f"₱{total:.2f}")
    print("=" * 55)
    print("")


def get_total():
    """Return the total unpaid amount for returned-book fines."""
    return sum(record["amount"] for record in get_unpaid_records())


def process_return():
    """Process a book return and calculate fine."""
    print("\n" + "=" * 55)
    print("PROCESS RETURN & CALCULATE FINE")
    print("=" * 55)
    
    book_name = input("Book Name: ").strip()
    borrower = input("Borrower Name: ").strip()
    due_date = input("Due Date (YYYY-MM-DD): ").strip()
    return_date = input("Return Date (YYYY-MM-DD): ").strip()
    
    fine = calculate_fine(due_date, return_date)
    save_record(book_name, borrower, due_date, return_date, fine)
    
    print("\n✅ Record Saved!")
    print(f"   Book:     {book_name}")
    print(f"   Due:      {due_date}")
    print(f"   Returned: {return_date}")
    print(f"   FINE:     ₱{fine}")
    print("=" * 55)
    print("")


def main():
    while True:
        print("\n" + "=" * 55)
        print("        TOLL TRANSACTION SYSTEM")
        print("=" * 55)
        print("  [1] Process Return / Calculate Fine")
        print("  [2] Show All Billing Records")
        print("  [3] Exit")
        print("=" * 55)
        
        choice = input("Enter your choice: ")
        
        if choice == "1":
            process_return()
        elif choice == "2":
            show_billing()
        elif choice == "3":
            print("\nGoodbye!")
            break
        else:
            print("❌ Invalid choice. Please choose 1-3.")
        
        input("\nPress Enter to continue...")

if __name__ == "__main__":
    main()