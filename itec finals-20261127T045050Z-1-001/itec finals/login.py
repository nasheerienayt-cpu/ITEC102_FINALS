from database import authenticate_account, get_manager_keycard


def login(account_type):
    """Prompt for credentials and return the username on successful login."""
    username = input("Enter username: ").strip().lower()
    password = input("Enter password: ")

    authenticated, error = authenticate_account(account_type, username, password)
    if not authenticated:
        print(error)
        return None

    print("Login successful.")
    if account_type.strip().lower() == "manager":
        print(f"Your manager keycard number: {get_manager_keycard(username)}")
    return username


if __name__ == "__main__":
    account_type = input("Login as student or manager? ").strip().lower()
    if account_type not in ("student", "manager"):
        print("Invalid account type. Choose student or manager.")
    else:
        login(account_type)