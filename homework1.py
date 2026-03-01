from collections import UserDict
from datetime import datetime, timedelta

# ==========================================
# МОДЕЛІ ДАНИХ (КЛАСИ)
# ==========================================

class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)

class Name(Field):
    pass

class Phone(Field):
    def __init__(self, value):
        if not (isinstance(value, str) and value.isdigit() and len(value) == 10):
            raise ValueError("Phone number must be exactly 10 digits.")
        super().__init__(value)

class Birthday(Field):
    def __init__(self, value):
        try:
            # Перевірка коректності формату
            datetime.strptime(value, "%d.%m.%Y")
            super().__init__(value)
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone_number):
        self.phones.append(Phone(phone_number))

    def remove_phone(self, phone_number):
        phone_obj = self.find_phone(phone_number)
        if phone_obj:
            self.phones.remove(phone_obj)

    def edit_phone(self, old_phone, new_phone):
        for i, phone in enumerate(self.phones):
            if phone.value == old_phone:
                self.phones[i] = Phone(new_phone)
                return
        raise ValueError(f"Phone number {old_phone} not found.")

    def find_phone(self, phone_number):
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, birthday_date):
        self.birthday = Birthday(birthday_date)

    def __str__(self):
        phones_str = '; '.join(p.value for p in self.phones)
        birthday_str = f", birthday: {self.birthday.value}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones_str}{birthday_str}"

class AddressBook(UserDict):
    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)

    def delete(self, name):
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        today = datetime.today().date()
        upcoming = []
        
        for record in self.data.values():
            if record.birthday:
                b_date = datetime.strptime(record.birthday.value, "%d.%m.%Y").date()
                
                try:
                    b_date_this_year = b_date.replace(year=today.year)
                except ValueError:
                    # Обробка 29 лютого для не високосного року
                    b_date_this_year = b_date.replace(year=today.year, day=28)

                if b_date_this_year < today:
                    try:
                        b_date_this_year = b_date_this_year.replace(year=today.year + 1)
                    except ValueError:
                        b_date_this_year = b_date_this_year.replace(year=today.year + 1, day=28)

                days_until = (b_date_this_year - today).days

                if 0 <= days_until <= 7:
                    # Якщо випадає на вихідні, переносимо на понеділок
                    if b_date_this_year.weekday() == 5:  # Субота
                        b_date_this_year += timedelta(days=2)
                    elif b_date_this_year.weekday() == 6:  # Неділя
                        b_date_this_year += timedelta(days=1)
                    
                    upcoming.append({
                        "name": record.name.value, 
                        "congratulation_date": b_date_this_year.strftime("%d.%m.%Y")
                    })
        return upcoming

# ==========================================
# ОБРОБКА ПОМИЛОК ТА КОМАНД
# ==========================================

def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            if "not enough values to unpack" in str(e):
                return "Give me name and phone/birthday please."
            return str(e)
        except IndexError:
            return "Enter the argument for the command."
        except KeyError:
            return "Contact not found."
    return inner

def parse_input(user_input):
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args

@input_error
def add_contact(args, book: AddressBook):
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message

@input_error
def change_contact(args, book: AddressBook):
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record:
        record.edit_phone(old_phone, new_phone)
        return "Phone number updated."
    else:
        raise KeyError

@input_error
def show_phone(args, book: AddressBook):
    name = args[0]
    record = book.find(name)
    if record:
        return f"{name}'s phones: {', '.join(p.value for p in record.phones)}"
    else:
        raise KeyError

def show_all(book: AddressBook):
    if not book.data:
        return "Address book is empty."
    return "\n".join(str(record) for record in book.data.values())

@input_error
def add_birthday(args, book: AddressBook):
    name, birthday, *_ = args
    record = book.find(name)
    if record:
        record.add_birthday(birthday)
        return "Birthday added."
    else:
        raise KeyError

@input_error
def show_birthday(args, book: AddressBook):
    name = args[0]
    record = book.find(name)
    if record:
        if record.birthday:
            return f"{name}'s birthday: {record.birthday.value}"
        return "Birthday not set for this contact."
    else:
        raise KeyError

@input_error
def birthdays(args, book: AddressBook):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays for the next week."
    
    result = "Upcoming birthdays:\n"
    for info in upcoming:
        result += f"- {info['name']}: {info['congratulation_date']}\n"
    return result.strip()

def show_help():
    """Виводить список доступних команд."""
    print("""
Available commands:
  hello                                   - Get a greeting
  add [name] [phone]                      - Add a new contact or phone
  change [name] [old_phone] [new_phone]   - Change a contact's phone number
  phone [name]                            - Show phone numbers for a contact
  all                                     - Show all contacts in the address book
  add-birthday [name] [DD.MM.YYYY]        - Add a birthday for a contact
  show-birthday [name]                    - Show the birthday of a contact
  birthdays                               - Show upcoming birthdays for the next week
  help                                    - Show this help menu
  close / exit                            - Close the program
""")

# ==========================================
# ГОЛОВНИЙ ЦИКЛ (Точка входу)
# ==========================================

def main():
    book = AddressBook()
    print("Welcome to the assistant bot!")
    show_help()
    
    while True:
        user_input = input("Enter a command: ")
        if not user_input.strip():
            continue
            
        command, *args = parse_input(user_input)

        if command in ["close", "exit"]:
            print("Good bye!")
            break
        elif command == "hello":
            print("How can I help you?")
        elif command == "add":
            print(add_contact(args, book))
        elif command == "change":
            print(change_contact(args, book))
        elif command == "phone":
            print(show_phone(args, book))
        elif command == "all":
            print(show_all(book))
        elif command == "add-birthday":
            print(add_birthday(args, book))
        elif command == "show-birthday":
            print(show_birthday(args, book))
        elif command == "birthdays":
            print(birthdays(args, book))
        elif command == "help":
            show_help()
        else:
            print("Invalid command. Type 'help' to see available commands.")

if __name__ == "__main__":
    main()