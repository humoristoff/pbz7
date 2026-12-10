import html
import math
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from database import get_connection, init_db

HOST = "127.0.0.1"
PORT = 8016
PAGE_SIZE = 5

ALLOWED_SORT = {
    "reader_id": "Номер билета",
    "full_name": "ФИО читателя",
    "address": "Адрес проживания",
    "phone": "Телефон",
    "education": "Образование",
}

def esc(val):
    return html.escape("" if val is None else str(val), quote=True)

def build_query(params):
    clean = {k: v for k, v in params.items() if v not in (None, "")}
    return "?" + urlencode(clean) if clean else "/"

def render_page(sort_col="reader_id", sort_dir="asc", page=1, edit_id=None, select_id=None, message="", error=""):
    if sort_col not in ALLOWED_SORT:
        sort_col = "reader_id"
    sort_dir = "desc" if sort_dir == "desc" else "asc"

    conn = get_connection()
    total_rows = conn.execute("SELECT COUNT(*) FROM readers").fetchone()[0]
    total_pages = max(1, math.ceil(total_rows / PAGE_SIZE))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * PAGE_SIZE

    rows = conn.execute(
        f"SELECT reader_id, full_name, address, phone, education FROM readers "
        f"ORDER BY {sort_col} {'DESC' if sort_dir == 'desc' else 'ASC'} LIMIT ? OFFSET ?",
        (PAGE_SIZE, offset)
    ).fetchall()

    selected_row = None
    if select_id is not None:
        selected_row = conn.execute(
            "SELECT reader_id, full_name, address, phone, education FROM readers WHERE reader_id = ?",
            (select_id,)
        ).fetchone()
    conn.close()

    header_cells = ['<th class="col-actions">Действия</th>']
    for col_key, col_title in ALLOWED_SORT.items():
        next_dir = "desc" if (sort_col == col_key and sort_dir == "asc") else "asc"
        arrow = ""
        if sort_col == col_key:
            arrow = " ▲" if sort_dir == "asc" else " ▼"
        href = build_query({"sort": col_key, "dir": next_dir, "page": 1, "select": select_id})
        header_cells.append(f'<th><a href="{esc(href)}">{esc(col_title)}{arrow}</a></th>')

    body_rows = []
    for idx, r in enumerate(rows):
        pk = str(r["reader_id"])
        row_classes = []
        if idx % 2 == 1:
            row_classes.append("alt-row")
        if select_id is not None and str(select_id) == pk:
            row_classes.append("selected-row")
        cls_attr = f' class="{" ".join(row_classes)}"' if row_classes else ""

        if edit_id is not None and str(edit_id) == pk:
            cancel_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page, "select": select_id})
            body_rows.append(f"""
            <tr class="edit-row">
                <form method="POST" action="/update">
                    <input type="hidden" name="reader_id" value="{esc(pk)}">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <input type="hidden" name="page" value="{page}">
                    <td class="col-actions">
                        <button type="submit" class="btn-link btn-save">Сохранить</button>
                        <a class="btn-link btn-cancel" href="{esc(cancel_href)}">Отмена</a>
                    </td>
                    <td class="num-col">{esc(pk)}</td>
                    <td><input type="text" name="full_name" value="{esc(r['full_name'])}" class="cell-input" required></td>
                    <td><input type="text" name="address" value="{esc(r['address'])}" class="cell-input" required></td>
                    <td><input type="text" name="phone" value="{esc(r['phone'])}" class="cell-input" required></td>
                    <td><input type="text" name="education" value="{esc(r['education'])}" class="cell-input" required></td>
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
                    <form method="POST" action="/delete" class="inline-form" onsubmit="return confirm('Удалить читателя №{esc(pk)}?');">
                        <input type="hidden" name="reader_id" value="{esc(pk)}">
                        <input type="hidden" name="sort" value="{esc(sort_col)}">
                        <input type="hidden" name="dir" value="{esc(sort_dir)}">
                        <input type="hidden" name="page" value="{page}">
                        <button type="submit" class="btn-link btn-del">Удалить</button>
                    </form>
                    <a class="btn-link" href="{esc(sel_href)}">Выбрать</a>
                </td>
                <td class="num-col">{esc(pk)}</td>
                <td>{esc(r['full_name'])}</td>
                <td>{esc(r['address'])}</td>
                <td class="nowrap-col">{esc(r['phone'])}</td>
                <td>{esc(r['education'])}</td>
            </tr>
            """)

    if not body_rows:
        body_rows.append('<tr><td colspan="6" class="empty-msg">Нет данных для отображения</td></tr>')

    pager_links = []
    for p in range(1, total_pages + 1):
        if p == page:
            pager_links.append(f'<span class="page-current">{p}</span>')
        else:
            href = build_query({"sort": sort_col, "dir": sort_dir, "page": p, "select": select_id})
            pager_links.append(f'<a class="page-link" href="{esc(href)}">{p}</a>')

    selected_panel = ""
    if selected_row:
        selected_panel = f"""
        <div class="selected-card">
            <div class="selected-title">Выбранная карточка читателя (Enable Selection):</div>
            <div class="selected-grid">
                <span><b>Билет №:</b> {esc(selected_row['reader_id'])}</span>
                <span><b>ФИО:</b> {esc(selected_row['full_name'])}</span>
                <span><b>Адрес:</b> {esc(selected_row['address'])}</span>
                <span><b>Телефон:</b> {esc(selected_row['phone'])}</span>
                <span><b>Образование:</b> {esc(selected_row['education'])}</span>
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
    <title>Web-приложение «Библиотека и абонемент» — Таблица «Читатели»</title>
    <style>
        body {{
            margin: 0;
            padding: 24px;
            background: #EFF6FF;
            font-family: "Segoe UI", Tahoma, Arial, sans-serif;
            color: #0F172A;
        }}
        .container {{
            max-width: 1120px;
            margin: 0 auto;
            background: #FFFFFF;
            border: 1px solid #BFDBFE;
            border-radius: 6px;
            box-shadow: 0 2px 10px rgba(30, 58, 138, 0.08);
            overflow: hidden;
        }}
        .page-header {{
            background: #1E3A8A;
            color: #FFFFFF;
            padding: 18px 24px;
            border-bottom: 3px solid #172554;
        }}
        .page-header h1 {{
            margin: 0;
            font-size: 22px;
            font-weight: 700;
        }}
        .page-subtitle {{
            margin-top: 4px;
            font-size: 13px;
            color: #DBEAFE;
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
            color: #1E3A8A;
            margin: 0;
        }}
        .table-meta {{
            font-size: 13px;
            color: #475569;
        }}
        /* Стиль GridView AutoFormat (Royal Navy / Professional) */
        table.gridview {{
            width: 100%;
            border-collapse: collapse;
            border: 1px solid #BFDBFE;
            font-size: 14px;
        }}
        table.gridview th {{
            background: #1E3A8A;
            color: #FFFFFF;
            font-weight: 700;
            text-align: left;
            padding: 10px 10px;
            border: 1px solid #1E40AF;
            white-space: nowrap;
        }}
        table.gridview th a {{
            color: #FFFFFF;
            text-decoration: none;
            display: block;
        }}
        table.gridview th a:hover {{
            text-decoration: underline;
        }}
        table.gridview td {{
            padding: 9px 10px;
            border: 1px solid #DBEAFE;
            background: #EFF6FF;
            color: #0F172A;
        }}
        table.gridview tr.alt-row td {{
            background: #FFFFFF;
        }}
        table.gridview tr.selected-row td {{
            background: #2563EB !important;
            color: #FFFFFF !important;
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
            width: 195px;
        }}
        .num-col {{
            text-align: center;
        }}
        .nowrap-col {{
            white-space: nowrap;
        }}
        .inline-form {{
            display: inline;
            margin: 0;
        }}
        .btn-link {{
            background: none;
            border: none;
            padding: 2px 4px;
            color: #1D4ED8;
            font-family: inherit;
            font-size: 13px;
            font-weight: 600;
            text-decoration: underline;
            cursor: pointer;
        }}
        .btn-link:hover {{
            color: #1E3A8A;
        }}
        .btn-del {{ color: #DC2626; }}
        .btn-save {{ color: #047857; }}
        .btn-cancel {{ color: #475569; }}
        .cell-input {{
            width: 96%;
            padding: 4px 6px;
            border: 1px solid #3B82F6;
            border-radius: 3px;
            font-size: 13px;
            box-sizing: border-box;
        }}
        .pager-row td {{
            background: #DBEAFE !important;
            color: #1E3A8A !important;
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
            color: #1E3A8A;
            border: 1px solid #1E3A8A;
        }}
        .page-link:hover {{
            background: #1E3A8A;
            color: #FFFFFF;
        }}
        .page-current {{
            background: #1E3A8A;
            color: #FFFFFF;
            border: 1px solid #1E3A8A;
        }}
        .selected-card {{
            margin-top: 14px;
            padding: 12px 16px;
            background: #EFF6FF;
            border-left: 4px solid #1E3A8A;
            border-radius: 3px;
            font-size: 13px;
        }}
        .selected-title {{
            font-weight: 700;
            color: #1E3A8A;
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
            background: #F8FAFC;
            border: 1px solid #BFDBFE;
            border-radius: 4px;
        }}
        .add-panel h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
            color: #1E3A8A;
        }}
        .add-form {{
            display: grid;
            grid-template-columns: 95px 1.3fr 1.4fr 150px 140px 115px;
            gap: 8px;
            align-items: center;
        }}
        .add-form input {{
            padding: 6px 8px;
            border: 1px solid #93C5FD;
            border-radius: 3px;
            font-size: 13px;
            width: 100%;
            box-sizing: border-box;
        }}
        .btn-primary {{
            background: #2563EB;
            color: #FFFFFF;
            border: 1px solid #1D4ED8;
            border-radius: 3px;
            padding: 7px 12px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
        }}
        .btn-primary:hover {{
            background: #1D4ED8;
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
            color: #64748B !important;
        }}
        .footer-note {{
            margin-top: 14px;
            font-size: 12px;
            color: #64748B;
            text-align: right;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="page-header">
            <h1>Информационная система «Читатели и абонемент» (Web-приложение)</h1>
            <div class="page-subtitle">Лабораторная работа №7 • Вариант 16 (Малич А.В.) • Табличное представление данных (GridView)</div>
        </div>
        <div class="content">
            {alert_html}
            <div class="table-caption-bar">
                <h2 class="table-caption">Таблица «Читатели» (READERS)</h2>
                <div class="table-meta">Всего читателей: <b>{total_rows}</b> | Страница <b>{page}</b> из <b>{total_pages}</b> | Сортировка: <b>{esc(ALLOWED_SORT[sort_col])}</b> ({'по убыванию' if sort_dir == 'desc' else 'по возрастанию'})</div>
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
                <h3>Зарегистрировать нового читателя</h3>
                <form method="POST" action="/add" class="add-form">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <input type="number" name="reader_id" placeholder="Билет №" min="1" required>
                    <input type="text" name="full_name" placeholder="ФИО читателя" required>
                    <input type="text" name="address" placeholder="Адрес проживания" required>
                    <input type="text" name="phone" placeholder="Телефон" required>
                    <input type="text" name="education" placeholder="Образование" required>
                    <button type="submit" class="btn-primary">Добавить</button>
                </form>
            </div>

            <div class="footer-note">SQLite + Python HTTP Server • Поддержка сортировки, пагинации, выбора, редактирования, удаления и добавления записей</div>
        </div>
    </div>
</body>
</html>
"""

class ReadersWebHandler(BaseHTTPRequestHandler):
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
        sort_col = qs.get("sort", ["reader_id"])[0]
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
        sort_col = form.get("sort", "reader_id")
        sort_dir = form.get("dir", "asc")
        page = form.get("page", "1")

        if parsed.path == "/add":
            try:
                rid = int(form.get("reader_id", "0"))
                conn = get_connection()
                conn.execute(
                    "INSERT INTO readers (reader_id, full_name, address, phone, education) VALUES (?, ?, ?, ?, ?)",
                    (rid, form.get("full_name", ""), form.get("address", ""), form.get("phone", ""), form.get("education", ""))
                )
                conn.commit()
                conn.close()
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "msg": f"Читатель №{rid} успешно зарегистрирован."}))
            except (ValueError, sqlite3.Error) as e:
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "err": f"Ошибка добавления: {e}"}))

        elif parsed.path == "/update":
            try:
                rid = int(form.get("reader_id", "0"))
                conn = get_connection()
                conn.execute(
                    "UPDATE readers SET full_name = ?, address = ?, phone = ?, education = ? WHERE reader_id = ?",
                    (form.get("full_name", ""), form.get("address", ""), form.get("phone", ""), form.get("education", ""), rid)
                )
                conn.commit()
                conn.close()
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "msg": f"Данные читателя №{rid} обновлены."}))
            except (ValueError, sqlite3.Error) as e:
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "err": f"Ошибка обновления: {e}"}))

        elif parsed.path == "/delete":
            rid = form.get("reader_id", "")
            conn = get_connection()
            conn.execute("DELETE FROM readers WHERE reader_id = ?", (rid,))
            conn.commit()
            conn.close()
            self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "msg": f"Читатель №{rid} удален."}))

        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

def run_server(open_browser=True):
    init_db()
    server = HTTPServer((HOST, PORT), ReadersWebHandler)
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
