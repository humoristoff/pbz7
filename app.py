import html
import math
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from database import get_connection, init_db

HOST = "127.0.0.1"
PORT = 8017
PAGE_SIZE = 5

ALLOWED_SORT = {
    "shifr": "Шифр книги",
    "author": "Автор",
    "title": "Название книги",
    "publisher": "Издательство",
    "year": "Год издания",
}

def esc(val):
    return html.escape("" if val is None else str(val), quote=True)

def build_query(params):
    clean = {k: v for k, v in params.items() if v not in (None, "")}
    return "?" + urlencode(clean) if clean else "/"

def render_page(sort_col="shifr", sort_dir="asc", page=1, edit_id=None, select_id=None, message="", error=""):
    if sort_col not in ALLOWED_SORT:
        sort_col = "shifr"
    sort_dir = "desc" if sort_dir == "desc" else "asc"

    conn = get_connection()
    total_rows = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    total_pages = max(1, math.ceil(total_rows / PAGE_SIZE))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * PAGE_SIZE

    rows = conn.execute(
        f"SELECT shifr, author, title, publisher, year FROM books "
        f"ORDER BY {sort_col} {'DESC' if sort_dir == 'desc' else 'ASC'} LIMIT ? OFFSET ?",
        (PAGE_SIZE, offset)
    ).fetchall()

    selected_row = None
    if select_id:
        selected_row = conn.execute(
            "SELECT shifr, author, title, publisher, year FROM books WHERE shifr = ?",
            (select_id,)
        ).fetchone()
    conn.close()

    # Заголовки колонок с сортировкой
    header_cells = ['<th class="col-actions">Действия</th>']
    for col_key, col_title in ALLOWED_SORT.items():
        next_dir = "desc" if (sort_col == col_key and sort_dir == "asc") else "asc"
        arrow = ""
        if sort_col == col_key:
            arrow = " ▲" if sort_dir == "asc" else " ▼"
        href = build_query({"sort": col_key, "dir": next_dir, "page": 1, "select": select_id})
        header_cells.append(f'<th><a href="{esc(href)}">{esc(col_title)}{arrow}</a></th>')

    # Строки таблицы GridView
    body_rows = []
    for idx, r in enumerate(rows):
        pk = r["shifr"]
        row_classes = []
        if idx % 2 == 1:
            row_classes.append("alt-row")
        if select_id == pk:
            row_classes.append("selected-row")
        cls_attr = f' class="{" ".join(row_classes)}"' if row_classes else ""

        if edit_id == pk:
            cancel_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page, "select": select_id})
            body_rows.append(f"""
            <tr class="edit-row">
                <form method="POST" action="/update">
                    <input type="hidden" name="orig_shifr" value="{esc(pk)}">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <input type="hidden" name="page" value="{page}">
                    <td class="col-actions">
                        <button type="submit" class="btn-link btn-save">Сохранить</button>
                        <a class="btn-link btn-cancel" href="{esc(cancel_href)}">Отмена</a>
                    </td>
                    <td><input type="text" name="shifr" value="{esc(r['shifr'])}" class="cell-input cell-sm" readonly></td>
                    <td><input type="text" name="author" value="{esc(r['author'])}" class="cell-input" required></td>
                    <td><input type="text" name="title" value="{esc(r['title'])}" class="cell-input" required></td>
                    <td><input type="text" name="publisher" value="{esc(r['publisher'])}" class="cell-input cell-md" required></td>
                    <td><input type="number" name="year" value="{esc(r['year'])}" class="cell-input cell-sm" min="1" max="2100" required></td>
                </form>
            </tr>
            """)
        else:
            edit_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page, "edit": pk, "select": select_id})
            sel_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page, "select": pk})
            body_rows.append(f"""
            <tr{cls_attr}>
                <td class="col-actions">
                    <a class="btn-link" href="{esc(edit_href)}">Изменить</a>
                    <form method="POST" action="/delete" class="inline-form" onsubmit="return confirm('Удалить запись {esc(pk)}?');">
                        <input type="hidden" name="shifr" value="{esc(pk)}">
                        <input type="hidden" name="sort" value="{esc(sort_col)}">
                        <input type="hidden" name="dir" value="{esc(sort_dir)}">
                        <input type="hidden" name="page" value="{page}">
                        <button type="submit" class="btn-link btn-del">Удалить</button>
                    </form>
                    <a class="btn-link" href="{esc(sel_href)}">Выбрать</a>
                </td>
                <td>{esc(r['shifr'])}</td>
                <td>{esc(r['author'])}</td>
                <td>{esc(r['title'])}</td>
                <td>{esc(r['publisher'])}</td>
                <td class="num-col">{esc(r['year'])}</td>
            </tr>
            """)

    if not body_rows:
        body_rows.append('<tr><td colspan="6" class="empty-msg">Нет данных для отображения</td></tr>')

    # Пагинация (строка Pager в стиле ASP.NET GridView)
    pager_links = []
    for p in range(1, total_pages + 1):
        if p == page:
            pager_links.append(f'<span class="page-current">{p}</span>')
        else:
            href = build_query({"sort": sort_col, "dir": sort_dir, "page": p, "select": select_id})
            pager_links.append(f'<a class="page-link" href="{esc(href)}">{p}</a>')

    # Блок выбранной записи
    selected_panel = ""
    if selected_row:
        selected_panel = f"""
        <div class="selected-card">
            <div class="selected-title">Выбранная запись (Enable Selection):</div>
            <div class="selected-grid">
                <span><b>Шифр:</b> {esc(selected_row['shifr'])}</span>
                <span><b>Автор:</b> {esc(selected_row['author'])}</span>
                <span><b>Название:</b> {esc(selected_row['title'])}</span>
                <span><b>Издательство:</b> {esc(selected_row['publisher'])}</span>
                <span><b>Год издания:</b> {esc(selected_row['year'])}</span>
            </div>
        </div>
        """

    alert_html = ""
    if message:
        alert_html = f'<div class="alert alert-ok">{esc(message)}</div>'
    elif error:
        alert_html = f'<div class="alert alert-err">{esc(error)}</div>'

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Web-приложение БД «Библиотека» — Таблица «Книги»</title>
    <style>
        body {{
            margin: 0;
            padding: 24px;
            background: #F3F2F8;
            font-family: "Segoe UI", Tahoma, Arial, sans-serif;
            color: #1F2937;
        }}
        .container {{
            max-width: 1080px;
            margin: 0 auto;
            background: #FFFFFF;
            border: 1px solid #D1CEE2;
            border-radius: 6px;
            box-shadow: 0 2px 10px rgba(74, 60, 140, 0.08);
            overflow: hidden;
        }}
        .page-header {{
            background: #4A3C8C;
            color: #FFFFFF;
            padding: 18px 24px;
            border-bottom: 3px solid #35296B;
        }}
        .page-header h1 {{
            margin: 0;
            font-size: 22px;
            font-weight: 700;
        }}
        .page-subtitle {{
            margin-top: 4px;
            font-size: 13px;
            color: #E7E7FF;
        }}
        .content {{
            padding: 20px 24px 24px;
        }}
        .table-caption-bar {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
        }}
        .table-caption {{
            font-size: 17px;
            font-weight: 700;
            color: #4A3C8C;
            margin: 0;
        }}
        .table-meta {{
            font-size: 13px;
            color: #555566;
        }}
        /* Стиль ASP.NET GridView AutoFormat (Classic Purple / Slate) */
        table.gridview {{
            width: 100%;
            border-collapse: collapse;
            border: 1px solid #E7E7FF;
            font-size: 14px;
        }}
        table.gridview th {{
            background: #4A3C8C;
            color: #F7F7F7;
            font-weight: 700;
            text-align: left;
            padding: 10px 12px;
            border: 1px solid #3C3073;
            white-space: nowrap;
        }}
        table.gridview th a {{
            color: #F7F7F7;
            text-decoration: none;
            display: block;
        }}
        table.gridview th a:hover {{
            text-decoration: underline;
            color: #FFFFFF;
        }}
        table.gridview td {{
            padding: 9px 12px;
            border: 1px solid #E7E7FF;
            background: #E7E7FF;
            color: #2B235A;
        }}
        table.gridview tr.alt-row td {{
            background: #F7F7F7;
        }}
        table.gridview tr.selected-row td {{
            background: #738A9C !important;
            color: #F7F7F7 !important;
            font-weight: 700;
        }}
        table.gridview tr.selected-row .btn-link {{
            color: #FFFFFF;
        }}
        table.gridview tr.edit-row td {{
            background: #FFFBEB !important;
        }}
        .col-actions {{
            white-space: nowrap;
            width: 205px;
        }}
        .num-col {{
            text-align: center;
        }}
        .inline-form {{
            display: inline;
            margin: 0;
        }}
        .btn-link {{
            background: none;
            border: none;
            padding: 2px 5px;
            color: #4A3C8C;
            font-family: inherit;
            font-size: 13px;
            font-weight: 600;
            text-decoration: underline;
            cursor: pointer;
        }}
        .btn-link:hover {{
            color: #1E1647;
        }}
        .btn-del {{
            color: #B91C1C;
        }}
        .btn-save {{
            color: #047857;
        }}
        .btn-cancel {{
            color: #4B5563;
        }}
        .cell-input {{
            width: 95%;
            padding: 4px 6px;
            border: 1px solid #8B80BD;
            border-radius: 3px;
            font-size: 13px;
            box-sizing: border-box;
        }}
        .cell-sm {{ width: 78px; }}
        .cell-md {{ width: 130px; }}
        .pager-row td {{
            background: #B5C7DE !important;
            color: #4A3C8C !important;
            text-align: right;
            padding: 8px 12px;
            font-size: 13px;
        }}
        .page-link, .page-current {{
            display: inline-block;
            padding: 2px 8px;
            margin-left: 4px;
            border-radius: 3px;
            text-decoration: none;
            font-weight: 700;
        }}
        .page-link {{
            background: #FFFFFF;
            color: #4A3C8C;
            border: 1px solid #4A3C8C;
        }}
        .page-link:hover {{
            background: #4A3C8C;
            color: #FFFFFF;
        }}
        .page-current {{
            background: #4A3C8C;
            color: #FFFFFF;
            border: 1px solid #4A3C8C;
        }}
        .selected-card {{
            margin-top: 14px;
            padding: 12px 16px;
            background: #F4F6FA;
            border-left: 4px solid #4A3C8C;
            border-radius: 3px;
            font-size: 13px;
        }}
        .selected-title {{
            font-weight: 700;
            color: #4A3C8C;
            margin-bottom: 6px;
        }}
        .selected-grid {{
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
        }}
        .add-panel {{
            margin-top: 18px;
            padding: 14px 16px;
            background: #F9F8FD;
            border: 1px solid #D8D4EB;
            border-radius: 4px;
        }}
        .add-panel h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
            color: #4A3C8C;
        }}
        .add-form {{
            display: grid;
            grid-template-columns: 95px 1fr 1.3fr 140px 95px 120px;
            gap: 8px;
            align-items: center;
        }}
        .add-form input {{
            padding: 6px 8px;
            border: 1px solid #BDB7D9;
            border-radius: 3px;
            font-size: 13px;
            width: 100%;
            box-sizing: border-box;
        }}
        .btn-primary {{
            background: #4A3C8C;
            color: #FFFFFF;
            border: 1px solid #35296B;
            border-radius: 3px;
            padding: 7px 12px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
        }}
        .btn-primary:hover {{
            background: #382C6E;
        }}
        .alert {{
            padding: 9px 14px;
            margin-bottom: 12px;
            border-radius: 4px;
            font-size: 13px;
            font-weight: 600;
        }}
        .alert-ok {{
            background: #ECFDF5;
            border: 1px solid #6EE7B7;
            color: #065F46;
        }}
        .alert-err {{
            background: #FEF2F2;
            border: 1px solid #FCA5A5;
            color: #991B1B;
        }}
        .empty-msg {{
            text-align: center;
            padding: 18px !important;
            color: #6B7280 !important;
        }}
        .footer-note {{
            margin-top: 14px;
            font-size: 12px;
            color: #6B7280;
            text-align: right;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="page-header">
            <h1>Информационная система «Библиотека» (Web-приложение)</h1>
            <div class="page-subtitle">Лабораторная работа №7 • Вариант 17 (Манцевич Р.С.) • Табличное представление данных (GridView)</div>
        </div>
        <div class="content">
            {alert_html}
            <div class="table-caption-bar">
                <h2 class="table-caption">Таблица «Книги» (BOOKS)</h2>
                <div class="table-meta">Всего записей: <b>{total_rows}</b> | Страница <b>{page}</b> из <b>{total_pages}</b> | Сортировка: <b>{esc(ALLOWED_SORT[sort_col])}</b> ({'по убыванию' if sort_dir == 'desc' else 'по возрастанию'})</div>
            </div>

            <table class="gridview">
                <thead>
                    <tr>{"".join(header_cells)}</tr>
                </thead>
                <tbody>
                    {"".join(body_rows)}
                </tbody>
                <tfoot>
                    <tr class="pager-row">
                        <td colspan="6">Страницы: {"".join(pager_links)}</td>
                    </tr>
                </tfoot>
            </table>

            {selected_panel}

            <div class="add-panel">
                <h3>Добавить новую книгу в каталог</h3>
                <form method="POST" action="/add" class="add-form">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <input type="text" name="shifr" placeholder="Шифр (B013)" required>
                    <input type="text" name="author" placeholder="Автор (Фамилия И.О.)" required>
                    <input type="text" name="title" placeholder="Название книги" required>
                    <input type="text" name="publisher" placeholder="Издательство" required>
                    <input type="number" name="year" placeholder="Год" min="1" max="2100" required>
                    <button type="submit" class="btn-primary">Добавить</button>
                </form>
            </div>

            <div class="footer-note">SQLite + Python HTTP Server • Поддержка сортировки, пагинации, выбора, редактирования, удаления и добавления записей</div>
        </div>
    </div>
</body>
</html>
"""

class LibraryWebHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_html(self, content, status=200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, url):
        self.send_response(303)
        self.send_header("Location", url)
        self.end_headers()

    def _read_post(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        parsed = parse_qs(raw)
        return {k: v[0].strip() for k, v in parsed.items()}

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        sort_col = qs.get("sort", ["shifr"])[0]
        sort_dir = qs.get("dir", ["asc"])[0]
        try:
            page = int(qs.get("page", ["1"])[0])
        except ValueError:
            page = 1
        edit_id = qs.get("edit", [None])[0]
        select_id = qs.get("select", [None])[0]
        msg = qs.get("msg", [""])[0]
        err = qs.get("err", [""])[0]

        page_html = render_page(sort_col, sort_dir, page, edit_id, select_id, msg, err)
        self._send_html(page_html)

    def do_POST(self):
        parsed = urlparse(self.path)
        form = self._read_post()
        sort_col = form.get("sort", "shifr")
        sort_dir = form.get("dir", "asc")
        page = form.get("page", "1")

        if parsed.path == "/add":
            shifr = form.get("shifr", "")
            author = form.get("author", "")
            title = form.get("title", "")
            publisher = form.get("publisher", "")
            year_raw = form.get("year", "")
            try:
                year = int(year_raw)
                conn = get_connection()
                conn.execute(
                    "INSERT INTO books (shifr, author, title, publisher, year) VALUES (?, ?, ?, ?, ?)",
                    (shifr, author, title, publisher, year)
                )
                conn.commit()
                conn.close()
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "msg": f"Книга {shifr} успешно добавлена."}))
            except (ValueError, sqlite3.Error) as e:
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "err": f"Ошибка добавления: {e}"}))

        elif parsed.path == "/update":
            orig_shifr = form.get("orig_shifr", "")
            author = form.get("author", "")
            title = form.get("title", "")
            publisher = form.get("publisher", "")
            year_raw = form.get("year", "")
            try:
                year = int(year_raw)
                conn = get_connection()
                conn.execute(
                    "UPDATE books SET author = ?, title = ?, publisher = ?, year = ? WHERE shifr = ?",
                    (author, title, publisher, year, orig_shifr)
                )
                conn.commit()
                conn.close()
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "msg": f"Запись {orig_shifr} обновлена."}))
            except (ValueError, sqlite3.Error) as e:
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "err": f"Ошибка обновления: {e}"}))

        elif parsed.path == "/delete":
            shifr = form.get("shifr", "")
            conn = get_connection()
            conn.execute("DELETE FROM books WHERE shifr = ?", (shifr,))
            conn.commit()
            conn.close()
            self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "msg": f"Запись {shifr} удалена."}))

        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

def run_server(open_browser=True):
    init_db()
    server = HTTPServer((HOST, PORT), LibraryWebHandler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Web-приложение запущено: {url}")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
    finally:
        server.server_close()

if __name__ == "__main__":
    run_server(open_browser=True)
