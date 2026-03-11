# ============================================================
# LIBRARY MANAGEMENT SYSTEM (SOLID REFACTOR)
# Principles: ISP (Interface Segregation) & LSP (Liskov Substitution)
# ============================================================

import pandas as pd
from datetime import datetime, timedelta
from abc import ABC, abstractmethod

FINE_PER_DAY = 1
BORROW_PERIOD = 15


# ===================== UTILITIES ============================

def get_date(days):
    now = datetime.now() + timedelta(days=days)
    return now.strftime('%d-%m-%Y')


def calculate_fine(due_date, return_date):

    if pd.isna(due_date) or due_date == "":
        return 0

    d1 = datetime.strptime(due_date, "%d-%m-%Y")
    d2 = datetime.strptime(return_date, "%d-%m-%Y")

    diff = (d2 - d1).days

    if diff < 0:
        return 0

    return diff * FINE_PER_DAY


# ======================= LSP ================================

class LibraryItem(ABC):
    """Base class for library items"""

    def __init__(self, code, title):
        self.code = code
        self.title = title

    @abstractmethod
    def can_borrow(self):
        pass


class BorrowableBook(LibraryItem):
    """Books that can be borrowed"""

    def can_borrow(self):
        return True


class ReferenceBook(LibraryItem):
    """Reference books (not borrowable)"""

    def can_borrow(self):
        return False


# ======================= ISP ================================

# ---------- Repository Interface ----------

class IBookRepository(ABC):

    @abstractmethod
    def get_all_books(self):
        pass

    @abstractmethod
    def get_available_books(self):
        pass

    @abstractmethod
    def get_book_by_code(self, code):
        pass

    @abstractmethod
    def update_book(self, code, status=None, borrower=None, due_date=None):
        pass

    @abstractmethod
    def save(self):
        pass


# ---------- CSV Repository Implementation ----------

class CSVBookRepository(IBookRepository):

    def __init__(self, file):
        self.file = file
        self.df = pd.read_csv(file)
        self.df.columns = self.df.columns.str.strip().str.upper()

    def get_all_books(self):
        return self.df

    def get_available_books(self):
        return self.df[self.df["AVAILABILITY"] == "AVAILABLE"]

    def get_book_by_code(self, code):

        book = self.df[self.df["BOOK CODE"] == code]

        if len(book) == 0:
            return None

        return book

    def update_book(self, code, status=None, borrower=None, due_date=None):

        idx = self.df[self.df["BOOK CODE"] == code].index

        if len(idx) == 0:
            return

        if status is not None:
            self.df.loc[idx, "AVAILABILITY"] = status

        if borrower is not None:
            self.df.loc[idx, "BORROWER ID"] = borrower

        if due_date is not None:
            self.df.loc[idx, "DUE DATE"] = due_date

    def save(self):
        self.df.to_csv(self.file, index=False)


# =================== BUSINESS LOGIC =========================

class BorrowService:

    def __init__(self, repo: IBookRepository):
        self.repo = repo

    def create_item(self, code, title, item_type):
        """Create item object (LSP)"""

        if item_type == "REFERENCE":
            return ReferenceBook(code, title)

        return BorrowableBook(code, title)

    def borrow_book(self, code, borrower_id):

        book = self.repo.get_book_by_code(code)

        if book is None:
            print("Invalid book code.")
            return

        title = book.iloc[0]["TITLE"]
        status = book.iloc[0]["AVAILABILITY"]
        item_type = book.iloc[0]["TYPE"]

        item = self.create_item(code, title, item_type)

        if not item.can_borrow():
            print("Reference books cannot be borrowed.")
            return

        if status == "BORROWED":
            print("Book already borrowed.")
            return

        due_date = get_date(BORROW_PERIOD)

        self.repo.update_book(
            code,
            status="BORROWED",
            borrower=borrower_id,
            due_date=due_date
        )

        print("Book borrowed successfully.")
        print("Due Date:", due_date)

    def return_book(self, code, borrower_id):

        book = self.repo.get_book_by_code(code)

        if book is None:
            print("Invalid book code.")
            return

        current_borrower = book.iloc[0]["BORROWER ID"]

        if pd.isna(current_borrower):
            print("This book is not borrowed.")
            return

        if current_borrower != borrower_id:
            print("This book was not borrowed by this user.")
            return

        due_date = book.iloc[0]["DUE DATE"]

        fine = calculate_fine(due_date, get_date(0))

        self.repo.update_book(
            code,
            status="AVAILABLE",
            borrower="",
            due_date=""
        )

        print("Book returned successfully.")
        print("Late Fine:", fine, "Rupees")


# ===================== USER INTERFACE =======================

class LibraryUI:

    def __init__(self, service: BorrowService):
        self.service = service

    def display_books(self):
        print(self.service.repo.get_all_books())

    def display_available(self):
        print("Available Books:")
        print(self.service.repo.get_available_books())

    def borrow(self):

        borrower_id = input("Enter borrower ID: ")
        code = input("Enter book code: ")

        self.service.borrow_book(code, borrower_id)

    def return_book(self):

        borrower_id = input("Enter borrower ID: ")
        code = input("Enter book code: ")

        self.service.return_book(code, borrower_id)


# ======================== MAIN ===============================

repo = CSVBookRepository("Book_list.csv")
service = BorrowService(repo)
ui = LibraryUI(service)

while True:

    try:
        print("")
        print("***************************************************")
        print("            LIBRARY MANAGEMENT SYSTEM              ")
        print("Date:", get_date(0))
        print("***************************************************")

        print("1. Display all books")
        print("2. Display available books")
        print("3. Borrow a book")
        print("4. Return a book")
        print("5. Quit")

        choice = input("Enter option: ")

        if choice == "1":
            ui.display_books()

        elif choice == "2":
            ui.display_available()

        elif choice == "3":
            ui.borrow()

        elif choice == "4":
            ui.return_book()

        elif choice == "5":
            repo.save()
            print("Data saved.")
            break

        else:
            print("Invalid option")

        input("Press ENTER to continue...")

    except KeyboardInterrupt:
        print("\nProgram stopped by user.")
        repo.save()
        break