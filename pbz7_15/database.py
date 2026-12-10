import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sklad.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS tovary (
        kod_tovara INTEGER PRIMARY KEY AUTOINCREMENT,
        name_t TEXT NOT NULL,
        sklad TEXT NOT NULL,
        proizvoditel TEXT NOT NULL,
        edizmer TEXT NOT NULL,
        kol INTEGER NOT NULL CHECK(kol >= 0)
    );
    """)

    cur.execute("SELECT COUNT(*) FROM tovary")
    if cur.fetchone()[0] == 0:
        tovary_data = [
            ('Дрель электрическая', 'ООО "Склад-Сервис"', 'ООО "ТехноПром"', 'шт', 50),
            ('Болгарка (УШМ)', 'ООО "Склад-Сервис"', 'Bosch GmbH', 'шт', 30),
            ('Цемент М500', 'ЗАО "Логистик-Центр"', 'ООО "СтройМир"', 'меш', 100),
            ('Шуруповерт аккумуляторный', 'ООО "Хранение+"', 'ООО "ТехноПром"', 'шт', 25),
            ('Перфоратор SDS+', 'ООО "Хранение+"', 'Bosch GmbH', 'шт', 15),
            ('Шлифмашина угловая', 'ООО "Логистика+"', 'Makita Corp.', 'шт', 20),
            ('Мультиметр цифровой', 'ЗАО "Складской комплекс"', 'ООО "Электроника"', 'шт', 45),
            ('Лазерный уровень', 'ООО "Склад-Сервис"', 'Bosch GmbH', 'шт', 18),
            ('Лобзик электрический', 'ООО "Логистика+"', 'Makita Corp.', 'шт', 22),
            ('Кабель силовой ВВГнг', 'ЗАО "Логистик-Центр"', 'ООО "БелКабель"', 'м', 450),
            ('Краска акриловая белая', 'ЗАО "Складской комплекс"', 'ООО "СтройМир"', 'банка', 64),
            ('Сварочный инвертор', 'ООО "Хранение+"', 'ООО "ТехноПром"', 'шт', 12),
        ]
        cur.executemany(
            "INSERT INTO tovary (name_t, sklad, proizvoditel, edizmer, kol) VALUES (?, ?, ?, ?, ?)",
            tovary_data
        )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized:", DB_PATH)
