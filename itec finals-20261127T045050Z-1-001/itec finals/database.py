import json
import secrets
from pathlib import Path

STUDENTS_FILE = Path(__file__).with_name("students.json")
MANAGERS_FILE = Path(__file__).with_name("managers.json")


def _account_file(account_type):
    account_type = account_type.strip().lower()
    if account_type == "student":
        return STUDENTS_FILE
    if account_type == "manager":
        return MANAGERS_FILE
    raise ValueError("Account type must be 'student' or 'manager'.")


def _load_accounts(account_type):
    account_file = _account_file(account_type)
    if not account_file.exists():
        return []

    with account_file.open("r", encoding="utf-8") as file:
        accounts = json.load(file)

    if not isinstance(accounts, list):
        raise ValueError(f"{account_file.name} must contain a JSON list.")
    return accounts


def _save_accounts(account_type, accounts):
    account_file = _account_file(account_type)
    with account_file.open("w", encoding="utf-8") as file:
        json.dump(accounts, file, indent=4)


def _new_manager_keycard(accounts):
    existing_numbers = {
        account.get("keycard_number")
        for account in accounts
        if account.get("keycard_number")
    }
    if len(existing_numbers) >= 900_000:
        raise RuntimeError("No unused six-digit manager keycard numbers remain.")

    while True:
        keycard_number = str(secrets.randbelow(900_000) + 100_000)
        if keycard_number not in existing_numbers:
            return keycard_number


def add_account(account_type, username, password, manager_keycard=None):
    account_type = account_type.strip().lower()
    if account_type == "manager" and not is_valid_manager_keycard(manager_keycard):
        return False

    username = username.strip().lower()
    if not username or not password:
        raise ValueError("Username and password cannot be empty.")

    accounts = _load_accounts(account_type)
    if any(account["username"].lower() == username for account in accounts):
        return False

    account = {"username": username, "password": password}
    if account_type == "manager":
        account["keycard_number"] = _new_manager_keycard(accounts)

    accounts.append(account)
    _save_accounts(account_type, accounts)
    return True


def delete_account(account_type, username):
    username = username.strip().lower()
    accounts = _load_accounts(account_type)
    updated_accounts = [
        account for account in accounts
        if account["username"].lower() != username
    ]
    if len(updated_accounts) == len(accounts):
        return False

    _save_accounts(account_type, updated_accounts)
    return True


def change_username(account_type, old_username, new_username):
    old_username = old_username.strip().lower()
    new_username = new_username.strip().lower()
    if not new_username:
        raise ValueError("Username cannot be empty.")

    accounts = _load_accounts(account_type)
    account = next(
        (item for item in accounts if item["username"].lower() == old_username),
        None,
    )
    if account is None:
        return False
    if any(
        item is not account and item["username"].lower() == new_username
        for item in accounts
    ):
        return False

    account["username"] = new_username
    _save_accounts(account_type, accounts)
    return True


def change_password(account_type, username, new_password):
    username = username.strip().lower()
    if not new_password:
        raise ValueError("Password cannot be empty.")

    accounts = _load_accounts(account_type)
    account = next(
        (item for item in accounts if item["username"].lower() == username),
        None,
    )
    if account is None:
        return False

    account["password"] = new_password
    _save_accounts(account_type, accounts)
    return True


def get_account_usernames(account_type):
    return [account["username"] for account in _load_accounts(account_type)]


def authenticate_account(account_type, username, password):
    username = username.strip().lower()
    for account in _load_accounts(account_type):
        if account["username"].lower() == username:
            if account["password"] == password:
                return True, None
            return False, "Invalid password."
    return False, "Invalid username."


def get_manager_keycard(username):
    username = username.strip().lower()
    accounts = _load_accounts("manager")
    account = next(
        (item for item in accounts if item["username"].lower() == username),
        None,
    )
    if account is None:
        raise ValueError("Manager account was not found.")

    keycard_number = account.get("keycard_number")
    is_valid = (
        isinstance(keycard_number, str)
        and len(keycard_number) == 6
        and keycard_number.isdigit()
    )
    is_duplicate = any(
        item is not account and item.get("keycard_number") == keycard_number
        for item in accounts
    )
    if not is_valid or is_duplicate:
        account["keycard_number"] = _new_manager_keycard(accounts)
        _save_accounts("manager", accounts)

    return account["keycard_number"]


def is_valid_manager_keycard(keycard_number):
    if not isinstance(keycard_number, str):
        return False

    keycard_number = keycard_number.strip()
    if len(keycard_number) != 6 or not keycard_number.isdigit():
        return False

    managers = _load_accounts("manager")
    assigned_keycards = {
        get_manager_keycard(manager["username"])
        for manager in managers
    }
    return keycard_number in assigned_keycards


def show_accounts(account_type):
    accounts = _load_accounts(account_type)
    if not accounts:
        print(f"No {account_type} accounts found.")
        return

    print(f"Current {account_type} accounts:")
    for account in accounts:
        print(f"- Username: {account['username']} | Password: {account['password']}")
    print(f"Total: {len(accounts)}")


def save_student(username, password):
    return add_account("student", username, password)


def save_manager(username, password, manager_keycard):
    return add_account("manager", username, password, manager_keycard)


def get_student_usernames():
    return get_account_usernames("student")


def show_student_accounts():
    show_accounts("student")


def _prompt_account_type():
    account_type = input("Account type (student/manager): ").strip().lower()
    if account_type not in ("student", "manager"):
        print("Invalid account type.")
        return None
    return account_type


def manage_accounts():
    while True:
        print(
            "\n=== ACCOUNT DATABASE ===\n"
            "1. View accounts (shows passwords)\n"
            "2. Add account\n"
            "3. Delete account\n"
            "4. Change username\n"
            "5. Change password\n"
            "0. Exit"
        )
        choice = input("Choose an option: ").strip()

        if choice == "0":
            return
        if choice == "1":
            account_type = _prompt_account_type()
            if account_type:
                show_accounts(account_type)
        elif choice == "2":
            account_type = _prompt_account_type()
            if account_type:
                manager_keycard = None
                if account_type == "manager":
                    manager_keycard = input("Manager keycard: ").strip()
                    if not is_valid_manager_keycard(manager_keycard):
                        print("Invalid manager keycard. Account not created.")
                        continue

                username = input("Username: ")
                password = input("Password: ")
                if add_account(account_type, username, password, manager_keycard):
                    print("Account added.")
                else:
                    print("That username already exists.")
        elif choice == "3":
            account_type = _prompt_account_type()
            if account_type:
                username = input("Username to delete: ")
                if delete_account(account_type, username):
                    print("Account deleted.")
                else:
                    print("Account not found.")
        elif choice == "4":
            account_type = _prompt_account_type()
            if account_type:
                old_username = input("Current username: ")
                new_username = input("New username: ")
                if change_username(account_type, old_username, new_username):
                    print("Username changed.")
                else:
                    print("Account not found or new username already exists.")
        elif choice == "5":
            account_type = _prompt_account_type()
            if account_type:
                username = input("Username: ")
                new_password = input("New password: ")
                if change_password(account_type, username, new_password):
                    print("Password changed.")
                else:
                    print("Account not found.")
        else:
            print("Invalid option.")


if __name__ == "__main__":
    manage_accounts()
