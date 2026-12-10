import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS books (
        shifr TEXT PRIMARY KEY,
        author TEXT NOT NULL,
        title TEXT NOT NULL,
        publisher TEXT NOT NULL,
        year INTEGER NOT NULL CHECK(year > 0)
    );
    """)

    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] == 0:
        books_data = [
            ('B001', 'Пушкин А.С.', 'Евгений Онегин', 'Эксмо', 2020),
            ('B002', 'Толстой Л.Н.', 'Война и мир', 'АСТ', 2018),
            ('B003', 'Достоевский Ф.М.', 'Преступление и наказание', 'Питер', 2019),
            ('B004', 'Булгаков М.А.', 'Мастер и Маргарита', 'АСТ', 2015),
            ('B005', 'Гоголь Н.В.', 'Мертвые души', 'Эксмо', 2021),
            ('B006', 'Чехов А.П.', 'Вишневый сад', 'Наука', 2017),
            ('B007', 'Тургенев И.С.', 'Отцы и дети', 'Азбука', 2019),
            ('B008', 'Лермонтов М.Ю.', 'Герой нашего времени', 'Эксмо', 2022),
            ('B009', 'Гончаров И.А.', 'Обломов', 'АСТ', 2016),
            ('B010', 'Островский А.Н.', 'Гроза', 'Просвещение', 2020),
            ('B011', 'Куприн А.И.', 'Гранатовый браслет', 'Азбука', 2021),
            ('B012', 'Шолохов М.А.', 'Тихий Дон', 'Наука', 2018),
        ]
        cur.executemany(
            "INSERT INTO books (shifr, author, title, publisher, year) VALUES (?, ?, ?, ?, ?)",
            books_data
        )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized:", DB_PATH)
