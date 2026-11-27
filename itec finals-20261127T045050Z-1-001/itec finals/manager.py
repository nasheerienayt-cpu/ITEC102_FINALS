from database import is_valid_manager_keycard, save_manager


def create_manager_account(username, password, manager_keycard):
    if not is_valid_manager_keycard(manager_keycard):
        print("Invalid manager keycard. Manager account not created.")
    elif save_manager(username, password, manager_keycard):
        print("Manager account created successfully.")
    else:
        print("Username already exists.")
