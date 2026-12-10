import os
import docx
from report_builder_core import (
    TEMPLATE_PATH, OUT_DIR, set_title_page, append_common_lab7_intro,
    append_code_modules, append_screenshots_and_conclusion
)

LAB_TITLE = "ЛАБОРАТОРНАЯ РАБОТА №7"
TOPIC = "Тема: «Создание web-приложения для работы с БД»"

def save_doc(doc, out_path):
    try:
        doc.save(out_path)
        print(f"Успешно сохранен: {out_path} ({os.path.getsize(out_path)} байт)")
    except PermissionError:
        temp_path = out_path.replace(".docx", "_ready.docx")
        doc.save(temp_path)
        print(f"Файл {out_path} занят. Сохранен как: {temp_path}")

def build_v17():
    out_path = os.path.join(OUT_DIR, "ЛР 7 ПБЗ.docx")
    print(f"Генерация {out_path} (Вариант 17 - Манцевич Р.С.)...")
    doc = docx.Document(TEMPLATE_PATH)

    set_title_page(
        doc,
        lab_num_str=LAB_TITLE,
        topic_str=TOPIC,
        variant_num=17,
        student_line1="Выполнил:",
        student_line2="Студент 3 курса",
        student_name="Манцевич Р.С."
    )

    variant_desc = "Вариант 17: Предметная область «Библиотека». Организовано web-представление таблицы BOOKS (Книги) на базе SQLite и встроенного HTTP-сервера Python."
    table_title = "Таблица BOOKS — каталог книжного фонда библиотечной сети."
    table_rows = [
        ("shifr", "TEXT NOT NULL", "PK_Books (первичный ключ)", "Каталожный шифр книги (напр. B001)"),
        ("author", "TEXT NOT NULL", "—", "Фамилия и инициалы автора книги"),
        ("title", "TEXT NOT NULL", "—", "Наименование литературного произведения"),
        ("publisher", "TEXT NOT NULL", "—", "Издательство"),
        ("year", "INTEGER NOT NULL", "CHECK(year > 0)", "Год публикации книги"),
    ]
    append_common_lab7_intro(doc, variant_desc, table_title, table_rows)

    base_proj = r"D:\study\projects\third\pbz\pbz7"
    code_files = [
        ("Программный код модуля базы данных (database.py):", os.path.join(base_proj, "database.py")),
        ("Программный код web-сервера и интерфейса GridView (app.py):", os.path.join(base_proj, "app.py")),
    ]
    append_code_modules(doc, code_files)

    img_dir = os.path.join(base_proj, "report_images")
    screenshots = [
        ("Главная страница web-приложения (таблица «Книги», страница 1)", os.path.join(img_dir, "web_main.png")),
        ("Сортировка записей таблицы по столбцу «Год издания» по убыванию", os.path.join(img_dir, "web_sorted.png")),
        ("Постраничный вывод (страница 2) и выделение выбранной строки", os.path.join(img_dir, "web_paging_select.png")),
        ("Режим интерактивного редактирования записи прямо в таблице", os.path.join(img_dir, "web_edit.png")),
        ("Добавление новой записи в базу данных через web-форму", os.path.join(img_dir, "web_added.png")),
    ]
    conclusion = (
        "в ходе выполнения лабораторной работы №7 были получены практические навыки разработки web-приложений для работы "
        "с реляционными базами данных и организации табличного пользовательского интерфейса. Реализовано web-приложение "
        "для таблицы BOOKS («Книги») с оформлением в стиле GridView AutoFormat, поддержкой постраничного вывода, сортировки "
        "по любому столбцу, выделения выбранной строки, а также добавления, редактирования и удаления записей в реальном времени."
    )
    append_screenshots_and_conclusion(doc, screenshots, conclusion)
    save_doc(doc, out_path)

def build_v16():
    out_path = os.path.join(OUT_DIR, "ЛР 7 ПБЗ Антон.docx")
    print(f"Генерация {out_path} (Вариант 16 - Малич А.В.)...")
    doc = docx.Document(TEMPLATE_PATH)

    set_title_page(
        doc,
        lab_num_str=LAB_TITLE,
        topic_str=TOPIC,
        variant_num=16,
        student_line1="Выполнил:",
        student_line2="Студент 3 курса",
        student_name="Малич А.В."
    )

    variant_desc = "Вариант 16: Предметная область «Читатели и абонемент библиотеки». Организовано web-представление таблицы READERS (Читатели) на базе SQLite и HTTP-сервера Python."
    table_title = "Таблица READERS — картотека зарегистрированных читателей библиотеки."
    table_rows = [
        ("reader_id", "INTEGER NOT NULL", "PK_Readers (первичный ключ)", "Номер читательского билета (напр. 501)"),
        ("full_name", "TEXT NOT NULL", "—", "Фамилия, имя и отчество читателя"),
        ("address", "TEXT NOT NULL", "—", "Адрес фактического проживания"),
        ("phone", "TEXT NOT NULL", "—", "Контактный номер телефона"),
        ("education", "TEXT NOT NULL", "—", "Уровень образования абонента"),
    ]
    append_common_lab7_intro(doc, variant_desc, table_title, table_rows)

    base_proj = r"D:\study\projects\third\pbz\pbz7\pbz7_16"
    code_files = [
        ("Программный код модуля базы данных (database.py):", os.path.join(base_proj, "database.py")),
        ("Программный код web-сервера и интерфейса GridView (app.py):", os.path.join(base_proj, "app.py")),
    ]
    append_code_modules(doc, code_files)

    img_dir = os.path.join(base_proj, "report_images")
    screenshots = [
        ("Главная страница web-приложения (таблица «Читатели», страница 1)", os.path.join(img_dir, "web_main.png")),
        ("Сортировка записей таблицы по столбцу «ФИО читателя» по возрастанию", os.path.join(img_dir, "web_sorted.png")),
        ("Постраничный вывод (страница 2) и выделение выбранной карточки читателя", os.path.join(img_dir, "web_paging_select.png")),
        ("Режим интерактивного редактирования данных читателя в таблице", os.path.join(img_dir, "web_edit.png")),
        ("Регистрация нового читателя через web-форму добавления записи", os.path.join(img_dir, "web_added.png")),
    ]
    conclusion = (
        "в ходе выполнения лабораторной работы №7 были освоены практические навыки создания web-приложений для работы "
        "с базами данных и организации табличного представления информации. Для предметной области «Читатели и абонемент» "
        "реализовано web-приложение по таблице READERS с оформлением в стиле GridView, поддержкой пагинации, сортировки "
        "по всем столбцам, выбора активной строки, а также полного цикла операций добавления, изменения и удаления записей."
    )
    append_screenshots_and_conclusion(doc, screenshots, conclusion)
    save_doc(doc, out_path)

def build_v15():
    out_path = os.path.join(OUT_DIR, "ЛР 7 ПБЗ Маковей.docx")
    print(f"Генерация {out_path} (Вариант 15 - Маковей Е.В.)...")
    doc = docx.Document(TEMPLATE_PATH)

    set_title_page(
        doc,
        lab_num_str=LAB_TITLE,
        topic_str=TOPIC,
        variant_num=15,
        student_line1="Выполнила:",
        student_line2="Студентка 3 курса",
        student_name="Маковей Е.В."
    )

    variant_desc = "Вариант 15: Предметная область «Склад товаров». Организовано web-представление таблицы TOVARY (Товары) на базе SQLite и HTTP-сервера Python."
    table_title = "Таблица TOVARY — номенклатурный учет товаров на складах предприятия."
    table_rows = [
        ("kod_tovara", "INTEGER NOT NULL", "PK_Tovary (AUTOINCREMENT)", "Уникальный код товара в номенклатуре"),
        ("name_t", "TEXT NOT NULL", "—", "Наименование товарной позиции"),
        ("sklad", "TEXT NOT NULL", "—", "Склад / организация размещения"),
        ("proizvoditel", "TEXT NOT NULL", "—", "Завод-производитель продукции"),
        ("edizmer", "TEXT NOT NULL", "—", "Единица измерения (шт, меш, м, банка)"),
        ("kol", "INTEGER NOT NULL", "CHECK(kol >= 0)", "Текущее количество на складе"),
    ]
    append_common_lab7_intro(doc, variant_desc, table_title, table_rows)

    base_proj = r"D:\study\projects\third\pbz\pbz7\pbz7_15"
    code_files = [
        ("Программный код модуля базы данных (database.py):", os.path.join(base_proj, "database.py")),
        ("Программный код web-сервера и интерфейса GridView (app.py):", os.path.join(base_proj, "app.py")),
    ]
    append_code_modules(doc, code_files)

    img_dir = os.path.join(base_proj, "report_images")
    screenshots = [
        ("Главная страница web-приложения АСУ «Склад товаров» (таблица «Товары»)", os.path.join(img_dir, "web_main.png")),
        ("Сортировка таблицы товаров по столбцу «Количество» по убыванию", os.path.join(img_dir, "web_sorted.png")),
        ("Постраничный вывод (страница 2) и выделение выбранной позиции", os.path.join(img_dir, "web_paging_select.png")),
        ("Режим интерактивного редактирования товарной позиции в таблице", os.path.join(img_dir, "web_edit.png")),
        ("Добавление новой товарной позиции через web-форму", os.path.join(img_dir, "web_added.png")),
    ]
    conclusion = (
        "в ходе выполнения лабораторной работы №7 были приобретены практические навыки создания web-приложений для работы "
        "с базами данных и организации табличного пользовательского интерфейса. Реализовано web-приложение складского учета "
        "для таблицы TOVARY («Товары») с оформлением GridView, поддержкой постраничного вывода, сортировки по столбцам, "
        "выделения выбранной строки, а также добавления, редактирования и удаления записей."
    )
    append_screenshots_and_conclusion(doc, screenshots, conclusion)
    save_doc(doc, out_path)

if __name__ == "__main__":
    build_v17()
    build_v16()
    build_v15()
    print("Все 3 отчета ЛР 7 успешно сгенерированы!")
