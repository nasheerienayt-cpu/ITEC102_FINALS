from manager import create_manager_account
from student import create_student


def main():
    account_type = input("Register as student or manager? ").strip().lower()
    if account_type not in ("student", "manager"):
        print("Invalid account type. Choose student or manager.")
        return

    manager_keycard = None
    if account_type == "manager":
        manager_keycard = input("Enter an existing manager keycard: ").strip()

    username = input("Create username: ").strip().lower()
    password = input("Create password: ")

    if account_type == "student":
        create_student(username, password)
    else:
        create_manager_account(username, password, manager_keycard)


if __name__ == "__main__":
    main()
