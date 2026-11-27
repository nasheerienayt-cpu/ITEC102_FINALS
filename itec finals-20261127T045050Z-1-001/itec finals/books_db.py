"""
books_db.py — Book Management System
Owner: [YOUR NAME]

Menu:
  1. View all books
  2. View by genre
  3. Add book
  4. Update book
  5. Delete book (needs manager keycard)
  6. Exit
"""

import json
import os
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path
from database import is_valid_manager_keycard
from toll_transaction import calculate_fine, save_record

FILE = str(Path(__file__).with_name("books.json"))
DEFAULT_LOAN_DAYS = 14


# ==================== LOAD / SAVE ====================
def load():
    """Load lahat ng books. First run, gumawa ng 4 example books (4 genres)."""
    if not os.path.exists(FILE):
        save({
            "B001": {
                "title": "Harry Potter",
                "author": "J.K. Rowling",
                "genre": "Fantasy",
                "shelf": "A1",
                "description": "A young wizard discovers his magical heritage."
            },
            "B002": {
                "title": "Dictionary",
                "author": "Oxford",
                "genre": "Reference",
                "shelf": "B1",
                "description": "English dictionary with definitions and word origins."
            },
            "B003": {
                "title": "Noli Me Tangere",
                "author": "Jose Rizal",
                "genre": "Fiction",
                "shelf": "C1",
                "description": "A novel exposing abuses of Spanish friars."
            },
            "B004": {
                "title": "A Brief History of Time",
                "author": "Stephen Hawking",
                "genre": "Science",
                "shelf": "D1",
                "description": "Explains cosmology, black holes, and the universe."
            }
        })
    with open(FILE) as f:
        return json.load(f)


def get_borrowed_books(username=None):
    """Return books currently marked as borrowed."""
    books = load()
    return {
        book_id: book
        for book_id, book in books.items()
        if _is_book_borrowed(book)
        and (
            username is None
            or (book.get("borrowed_by") or "").strip().lower() == username.strip().lower()
        )
    }


def get_available_books():
    books = load()
    return {
        book_id: book
        for book_id, book in books.items()
        if not _is_book_borrowed(book)
    }


def _is_book_borrowed(book):
    status = book.get("status") or ("borrowed" if book.get("borrowed_by") else "available")
    return status.lower() == "borrowed"


def save(data):
    with open(FILE, "w") as f:
        json.dump(data, f, indent=2)


# ==================== VIEW ====================
def view_all():
    """View lahat ng books — safe sa kulang na fields."""
    books = load()
    print("\n" + "=" * 55)
    print("ALL BOOKS")
    print("=" * 55)

    if not books:
        print("Walang books sa library.")
        return

    for bid, b in books.items():
        print(f"\n[{bid}] {b.get('title', 'N/A')}")
        print(f"  Author:      {b.get('author', 'N/A')}")
        print(f"  Genre:       {b.get('genre', 'N/A')}")
        print(f"  Shelf:       {b.get('shelf', 'N/A')}")
        print(f"  Description: {b.get('description', 'No description')}")
        if (b.get("status") or "available").lower() == "borrowed":
            print(f"  Status:      Borrowed by {b.get('borrowed_by', 'Unknown')}")
            print(f"  Due date:    {b.get('due_date', 'Not set')}")
        else:
            print("  Status:      Available")
    print("\n" + "=" * 55)


def view_by_genre():
    """View books filtered by genre."""
    books = load()

    if not books:
        print("Walang books sa library.")
        return

    genres = sorted({b.get("genre", "Unknown") for b in books.values()})
    print("\nAvailable genres:", ", ".join(genres))

    genre = input("Enter genre: ").strip()
    if not genre:
        print("Genre cannot be empty.")
        return

    found = {k: v for k, v in books.items()
             if v.get("genre", "").lower() == genre.lower()}

    if not found:
        print(f"No books in genre '{genre}'.")
        return

    print(f"\nBooks in '{genre}':")
    print("-" * 55)
    for bid, b in found.items():
        print(f"  [{bid}] {b.get('title', 'N/A')} — Shelf {b.get('shelf', 'N/A')}")


# ==================== ADD ====================
def generate_book_id(books):
    """Choose an unused random ID matching the existing B001 format."""
    available_ids = [
        f"B{number:03d}"
        for number in range(1, 1000)
        if f"B{number:03d}" not in books
    ]
    if not available_ids:
        raise ValueError("No available book IDs remain in the B001-B999 range.")
    return secrets.choice(available_ids)


def add_book():
    """Magdagdag ng bagong book — tatanungin lahat ng info."""
    print("\n" + "=" * 55)
    print("ADD NEW BOOK")
    print("=" * 55)

    books = load()
    try:
        book_id = generate_book_id(books)
    except ValueError as error:
        print(f"✗ {error}")
        return

    title = input("Title: ").strip()
    if not title:
        print("✗ Title cannot be empty.")
        return

    author = input("Author: ").strip()
    genre = input("Genre (Fantasy/Fiction/Reference/Science): ").strip()
    shelf = input("Shelf (e.g., A2): ").strip()
    description = input("Description: ").strip()
    distinctions = input("Distinctions (optional): ").strip()

    books[book_id] = {
        "title": title,
        "author": author,
        "genre": genre if genre else "Uncategorized",
        "shelf": shelf if shelf else "N/A",
        "description": description if description else "No description",
        "distinctions": distinctions if distinctions else "None",
        "status": "available",
        "borrowed_by": None,
        "borrowed_date": None,
        "due_date": None,
    }
    save(books)
    print(f"\n✓ Book '{title}' ({book_id}) added to shelf {shelf or 'N/A'}.")


def borrow_book(book_id, username, manager_keycard, loan_days=DEFAULT_LOAN_DAYS):
    if not is_valid_manager_keycard(manager_keycard):
        return False, "Invalid manager keycard. Borrowing was not processed."

    books = load()
    if book_id not in books:
        return False, "Book ID not found."

    book = books[book_id]
    status = "borrowed" if _is_book_borrowed(book) else "available"
    if status != "available":
        return False, f"Book is already borrowed by {book.get('borrowed_by', 'another student')}."

    borrowed_date = date.today()
    due_date = borrowed_date + timedelta(days=loan_days)
    book.update({
        "status": "borrowed",
        "borrowed_by": username,
        "borrowed_date": borrowed_date.isoformat(),
        "due_date": due_date.isoformat(),
    })
    save(books)
    return True, due_date.isoformat()


def return_book(book_id, username):
    books = load()
    if book_id not in books:
        return False, "Book ID not found."

    book = books[book_id]
    status = (book.get("status") or "").lower()
    if status != "borrowed":
        return False, "This book is not currently marked as borrowed."
    borrower = (book.get("borrowed_by") or "").strip().lower()
    if borrower != username.strip().lower():
        return False, "This book is not borrowed under your account."

    due_date = book.get("due_date")
    if not due_date:
        raise ValueError(f"Borrowed book {book_id} has no due date.")

    return_date = date.today().isoformat()
    fine = calculate_fine(due_date, return_date)
    save_record(
        book.get("title", book_id),
        username,
        due_date,
        return_date,
        fine,
        book_id,
    )
    book.update({
        "status": "available",
        "borrowed_by": None,
        "borrowed_date": None,
        "due_date": None,
    })
    save(books)
    return True, {"fine": fine, "return_date": return_date, "due_date": due_date}


def adjust_due_date(book_id, day_change, manager_keycard):
    if not is_valid_manager_keycard(manager_keycard):
        return False, "Invalid manager keycard."

    books = load()
    if book_id not in books:
        return False, "Book ID not found."

    book = books[book_id]
    if (book.get("status") or "").lower() != "borrowed":
        return False, "This book is not currently borrowed."
    if not book.get("due_date"):
        raise ValueError(f"Borrowed book {book_id} has no due date.")

    due_date = datetime.strptime(book["due_date"], "%Y-%m-%d").date()
    new_due_date = due_date + timedelta(days=day_change)
    book["due_date"] = new_due_date.isoformat()
    save(books)
    return True, book["due_date"]


# ==================== UPDATE ====================
def update_book():
    """Update book — blank = keep current value."""
    print("\n" + "=" * 55)
    print("UPDATE BOOK")
    print("=" * 55)

    book_id = input("Book ID to update: ").strip()
    books = load()

    if book_id not in books:
        print(f"✗ Book ID '{book_id}' not found.")
        return

    b = books[book_id]
    print(f"\nCurrent info for '{book_id}':")
    print(f"  Title:       {b.get('title', 'N/A')}")
    print(f"  Author:      {b.get('author', 'N/A')}")
    print(f"  Genre:       {b.get('genre', 'N/A')}")
    print(f"  Shelf:       {b.get('shelf', 'N/A')}")
    print(f"  Description: {b.get('description', 'No description')}")

    print("\nLeave blank to keep current value.")
    new_title = input(f"New title [{b.get('title', '')}]: ").strip()
    new_author = input(f"New author [{b.get('author', '')}]: ").strip()
    new_genre = input(f"New genre [{b.get('genre', '')}]: ").strip()
    new_shelf = input(f"New shelf [{b.get('shelf', '')}]: ").strip()
    new_desc = input(f"New description [{b.get('description', '')}]: ").strip()

    if new_title:
        books[book_id]["title"] = new_title
    if new_author:
        books[book_id]["author"] = new_author
    if new_genre:
        books[book_id]["genre"] = new_genre
    if new_shelf:
        books[book_id]["shelf"] = new_shelf
    if new_desc:
        books[book_id]["description"] = new_desc

    save(books)
    print(f"\n✓ Book '{book_id}' updated.")


# ==================== DELETE ====================
def delete_book():
    """Delete a book after verifying the manager code."""
    print("\n" + "=" * 55)
    print("DELETE BOOK")
    print("=" * 55)

    book_id = input("Book ID to delete: ").strip()
    books = load()

    if book_id not in books:
        print(f"✗ Book ID '{book_id}' not found.")
        return

    b = books[book_id]
    if (b.get("status") or "").lower() == "borrowed":
        print("✗ This book cannot be deleted while it is borrowed.")
        return

    print(f"\nBook to delete:")
    print(f"  [{book_id}] {b.get('title', 'N/A')} by {b.get('author', 'N/A')}")

    print("\nManager approval required to delete.")
    keycard_number = input("Enter manager keycard: ").strip()

    if not is_valid_manager_keycard(keycard_number):
        print("✗ Invalid manager keycard. Delete cancelled.")
        return

    del books[book_id]
    save(books)
    print(f"\n✓ Book '{b.get('title', 'N/A')}' ({book_id}) deleted.")


# ==================== MAIN MENU ====================
def main():
    while True:
        print("\n" + "=" * 55)
        print(f"{'BOOK MANAGEMENT SYSTEM':^55}")
        print("=" * 55)
        print("  [1] View all books")
        print("  [2] View by genre")
        print("  [3] Add book")
        print("  [4] Update book")
        print("  [5] Delete book (needs manager keycard)")
        print("  [6] Exit")
        print("=" * 55)

        choice = input("Enter choice: ").strip()

        if choice == "1":
            view_all()
        elif choice == "2":
            view_by_genre()
        elif choice == "3":
            add_book()
        elif choice == "4":
            update_book()
        elif choice == "5":
            delete_book()
        elif choice == "6":
            print("\nGoodbye!")
            break
        else:
            print("✗ Invalid choice. Please choose 1-6.")

        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()