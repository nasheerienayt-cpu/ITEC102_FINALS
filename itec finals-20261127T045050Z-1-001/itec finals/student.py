
from database import save_student

def create_student(username, password):
    if save_student(username, password):
        print("Student account created!")
    else:
        print("Username already exists.")
