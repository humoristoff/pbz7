import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library16.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS readers (
        reader_id INTEGER PRIMARY KEY,
        full_name TEXT NOT NULL,
        address TEXT NOT NULL,
        phone TEXT NOT NULL,
        education TEXT NOT NULL
    );
    """)

    cur.execute("SELECT COUNT(*) FROM readers")
    if cur.fetchone()[0] == 0:
        readers_data = [
            (501, 'Смирнов Алексей Игоревич', 'ул. Московская, д. 24, кв. 12', '+375-29-111-22-33', 'Высшее'),
            (502, 'Коваленко Мария Сергеевна', 'ул. Советская, д. 15, кв. 4', '+375-29-222-33-44', 'Высшее'),
            (503, 'Петров Дмитрий Викторович', 'б-р Космонавтов, д. 8, кв. 19', '+375-33-333-44-55', 'Среднее специальное'),
            (504, 'Волкова Елена Андреевна', 'ул. Гоголя, д. 41, кв. 7', '+375-29-444-55-66', 'Незаконченное высшее'),
            (505, 'Новиков Максим Олегович', 'ул. Ленина, д. 9, кв. 31', '+375-44-555-66-77', 'Среднее'),
            (506, 'Морозова Анна Павловна', 'ул. Пушкинская, д. 17, кв. 2', '+375-29-666-77-88', 'Высшее'),
            (507, 'Соколов Артем Николаевич', 'пр. Машерова, д. 52, кв. 88', '+375-33-777-88-99', 'Незаконченное высшее'),
            (508, 'Лебедева Ольга Ивановна', 'ул. Кирова, д. 33, кв. 15', '+375-29-888-99-00', 'Высшее'),
            (509, 'Федоров Никита Дмитриевич', 'ул. Янки Купалы, д. 11, кв. 6', '+375-44-999-00-11', 'Среднее специальное'),
            (510, 'Зайцева Дарья Владимировна', 'ул. Набережная, д. 20, кв. 42', '+375-29-123-45-67', 'Высшее'),
            (511, 'Павлов Игорь Алексеевич', 'ул. Орловская, д. 7, кв. 9', '+375-33-234-56-78', 'Среднее'),
            (512, 'Орлова Виктория Романовна', 'ул. Мицкевича, д. 28, кв. 5', '+375-29-345-67-89', 'Высшее'),
        ]
        cur.executemany(
            "INSERT INTO readers (reader_id, full_name, address, phone, education) VALUES (?, ?, ?, ?, ?)",
            readers_data
        )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized:", DB_PATH)
