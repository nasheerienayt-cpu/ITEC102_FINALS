from datetime import date, datetime

import books_db
import database
import toll_transaction
from Register import main as register
from login import login


def show_held_books():
    borrowed_books = books_db.get_borrowed_books()
    print("\n=== BOOKS CURRENTLY HELD ===")

    if not borrowed_books:
        print("No books are currently marked as borrowed.")
        return

    today = date.today()
    for book_id, book in borrowed_books.items():
        title = book.get("title", "Unknown title")
        borrower = book.get("borrowed_by") or "Unknown username"
        due_date = book.get("due_date") or "Not set"
        if due_date == "Not set":
            print(f"[{book_id}] {title} — held by {borrower}; due date not set")
            continue

        days_until_due = (datetime.strptime(due_date, "%Y-%m-%d").date() - today).days
        if days_until_due > 0:
            due_status = f"due in {days_until_due} day(s)"
        elif days_until_due == 0:
            due_status = "due today"
        else:
            due_status = f"overdue by {-days_until_due} day(s)"
        fine = toll_transaction.calculate_fine(due_date)
        print(
            f"[{book_id}] {title} — held by {borrower}; due {due_date} "
            f"({due_status}); fine now ₱{fine:.2f}"
        )


def show_student_current_loans(username):
    borrowed_books = books_db.get_borrowed_books(username)
    print("\n=== YOUR CURRENTLY BORROWED BOOKS ===")
    if not borrowed_books:
        print("You are not currently borrowing any books.")
        return

    today = date.today()
    for book_id, book in borrowed_books.items():
        due_date = book.get("due_date")
        if not due_date:
            raise ValueError(f"Borrowed book {book_id} has no due date.")

        days_until_due = (datetime.strptime(due_date, "%Y-%m-%d").date() - today).days
        if days_until_due > 0:
            due_status = f"{days_until_due} day(s) until due"
        elif days_until_due == 0:
            due_status = "due today"
        else:
            due_status = f"overdue by {-days_until_due} day(s)"
        fine = toll_transaction.calculate_fine(due_date)
        print(
            f"[{book_id}] {book.get('title', 'Unknown title')} — due {due_date}; "
            f"{due_status}; fine if returned today: ₱{fine:.2f}"
        )


def show_student_returned_history(username):
    records = toll_transaction.get_student_records(username)
    print("\n=== YOUR RETURNED-BOOK HISTORY ===")
    if not records:
        print("You have no returned-book records.")
        return

    for record in records:
        book = record["book_id"] or record["book"]
        if record["amount"] == 0:
            payment_status = "No fine"
        elif record["paid"]:
            payment_status = "Paid"
        else:
            payment_status = "Unpaid"
        print(
            f"#{record['record_id']} {book} — returned {record['returned']}; "
            f"fine ₱{record['amount']:.2f} ({payment_status})"
        )


def show_student_unpaid_bills(username):
    unpaid_records = toll_transaction.get_unpaid_records(username)
    bills = [
        (
            record["book_id"] or record["book"],
            record["amount"],
            f"returned {record['returned']}",
        )
        for record in unpaid_records
    ]

    for book_id, book in books_db.get_borrowed_books(username).items():
        due_date = book.get("due_date")
        if not due_date:
            raise ValueError(f"Borrowed book {book_id} has no due date.")
        fine = toll_transaction.calculate_fine(due_date)
        if fine > 0:
            bills.append(
                (book_id, fine, f"currently held; due {due_date}")
            )

    print("\n=== YOUR UNPAID BILLS ===")
    if not bills:
        print("You have no unpaid fines.")
        print("Total unpaid: ₱0.00")
        return

    total = 0
    for book, amount, details in bills:
        print(f"{book} — {details}: ₱{amount:.2f}")
        total += amount
    print(f"Total unpaid: ₱{total:.2f}")


def borrow_student_book(username):
    available_books = books_db.get_available_books()
    print("\n=== AVAILABLE BOOKS ===")
    if not available_books:
        print("No books are currently available.")
        return

    for book_id, book in available_books.items():
        print(f"[{book_id}] {book.get('title', 'Unknown title')}")

    book_id = input("Enter the book ID to borrow: ").strip()
    manager_keycard = input("Enter manager keycard to approve borrowing: ").strip()
    success, result = books_db.borrow_book(book_id, username, manager_keycard)
    if success:
        print(f"Book borrowed. It is due on {result}.")
    else:
        print(result)


def return_student_book(username):
    borrowed_books = books_db.get_borrowed_books(username)
    if not borrowed_books:
        print("You have no books to return.")
        return

    print("\n=== YOUR CURRENTLY BORROWED BOOKS ===")
    for book_id, book in borrowed_books.items():
        print(f"[{book_id}] {book.get('title', 'Unknown title')}")

    book_id = input("Enter the book ID to return: ").strip()
    success, result = books_db.return_book(book_id, username)
    if not success:
        print(result)
        return

    print(
        f"Book returned. Fine: ₱{result['fine']:.2f}. "
        "Pay any fine in person, then record the payment from your menu."
    )


def record_student_payment(username):
    records = toll_transaction.get_unpaid_records(username)
    if not records:
        print("You have no returned-book fines to mark as paid.")
        return

    print("\n=== RETURNED FINES TO PAY ===")
    for record in records:
        book = record["book_id"] or record["book"]
        print(
            f"#{record['record_id']} {book}: "
            f"₱{record['amount']:.2f}"
        )

    try:
        record_id = int(input("Record number paid in person: ").strip())
    except ValueError:
        print("Enter a valid record number.")
        return

    _, message = toll_transaction.mark_record_paid(record_id, username)
    print(message)


def adjust_student_due_date():
    show_held_books()
    book_id = input("Book ID to adjust: ").strip()
    try:
        day_change = int(input("Change due date by days (+ extend, - reduce): ").strip())
    except ValueError:
        print("Enter a whole number of days.")
        return

    manager_keycard = input("Enter your manager keycard: ").strip()
    success, result = books_db.adjust_due_date(book_id, day_change, manager_keycard)
    if success:
        print(f"Due date updated to {result}.")
    else:
        print(result)


def mark_returned_fine_paid():
    toll_transaction.show_unpaid_records()
    try:
        record_id = int(input("Transaction record number to mark paid: ").strip())
    except ValueError:
        print("Enter a valid record number.")
        return

    _, message = toll_transaction.mark_record_paid(record_id)
    print(message)


def manager_menu():
    while True:
        print(
            "\n=== MANAGER MENU ===\n"
            "1. View all books\n"
            "2. View books currently held by students\n"
            "3. Extend or reduce a book's due date\n"
            "4. View unpaid returned-book fines\n"
            "5. Mark a returned-book fine as paid\n"
            "6. Manage student and manager accounts\n"
            "7. Add a new book\n"
            "0. Log out"
        )
        choice = input("Choose an option: ").strip()

        if choice == "1":
            books_db.view_all()
        elif choice == "2":
            show_held_books()
        elif choice == "3":
            adjust_student_due_date()
        elif choice == "4":
            toll_transaction.show_unpaid_records()
        elif choice == "5":
            mark_returned_fine_paid()
        elif choice == "6":
            database.manage_accounts()
        elif choice == "7":
            books_db.add_book()
        elif choice == "0":
            return
        else:
            print("Invalid option. Choose 0-7.")


def student_menu(username):
    while True:
        print(
            "\n=== STUDENT MENU ===\n"
            "1. View all books\n"
            "2. View books by genre\n"
            "3. Borrow an available book\n"
            "4. View currently borrowed books and due dates\n"
            "5. View returned-book history\n"
            "6. View unpaid bills\n"
            "7. Return a book\n"
            "8. Record an in-person fine payment\n"
            "0. Log out"
        )
        choice = input("Choose an option: ").strip()

        if choice == "1":
            books_db.view_all()
        elif choice == "2":
            books_db.view_by_genre()
        elif choice == "3":
            borrow_student_book(username)
        elif choice == "4":
            show_student_current_loans(username)
        elif choice == "5":
            show_student_returned_history(username)
        elif choice == "6":
            show_student_unpaid_bills(username)
        elif choice == "7":
            return_student_book(username)
        elif choice == "8":
            record_student_payment(username)
        elif choice == "0":
            return
        else:
            print("Invalid option. Choose 0-8.")


def main():
    while True:
        print(
            "\n=== LIBRARY SYSTEM ===\n"
            "1. Log in\n"
            "2. Register\n"
            "0. Exit"
        )
        choice = input("Choose an option: ").strip()

        if choice == "1":
            account_type = input("Account type (student/manager): ").strip().lower()
            if account_type not in ("student", "manager"):
                print("Invalid account type. Choose student or manager.")
                continue

            username = login(account_type)
            if username is None:
                continue

            if account_type == "student":
                student_menu(username)
            else:
                manager_menu()
        elif choice == "2":
            register()
        elif choice == "0":
            print("Goodbye.")
            return
        else:
            print("Invalid option. Choose 1, 2, or 0.")


if __name__ == "__main__":
    main()
