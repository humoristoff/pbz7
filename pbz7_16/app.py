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

def edu_badge_class(edu_text):
    low = (edu_text or "").lower()
    if "незаконч" in low:
        return "edu-amber"
    if "высш" in low:
        return "edu-blue"
    return "edu-slate"

def render_page(sort_col="reader_id", sort_dir="asc", page=1, edit_id=None, select_id=None, message="", error=""):
    if sort_col not in ALLOWED_SORT:
        sort_col = "reader_id"
    sort_dir = "desc" if sort_dir == "desc" else "asc"

    conn = get_connection()
    total_rows = conn.execute("SELECT COUNT(*) FROM readers").fetchone()[0]
    higher_edu = conn.execute("SELECT COUNT(*) FROM readers WHERE lower(education) LIKE '%высш%'").fetchone()[0]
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

    # Заголовки колонок (колонка действий справа!)
    header_cells = []
    for col_key, col_title in ALLOWED_SORT.items():
        next_dir = "desc" if (sort_col == col_key and sort_dir == "asc") else "asc"
        arrow = ""
        if sort_col == col_key:
            arrow = " ▲" if sort_dir == "asc" else " ▼"
        href = build_query({"sort": col_key, "dir": next_dir, "page": 1, "select": select_id})
        header_cells.append(f'<th><a href="{esc(href)}">{esc(col_title)}{arrow}</a></th>')
    header_cells.append('<th class="col-actions-th">Действия</th>')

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
                    <td><span class="id-badge">#{esc(pk)}</span></td>
                    <td><input type="text" name="full_name" value="{esc(r['full_name'])}" class="cell-input" required></td>
                    <td><input type="text" name="address" value="{esc(r['address'])}" class="cell-input" required></td>
                    <td><input type="text" name="phone" value="{esc(r['phone'])}" class="cell-input" required></td>
                    <td><input type="text" name="education" value="{esc(r['education'])}" class="cell-input" required></td>
                    <td class="col-actions">
                        <button type="submit" class="act-btn act-save">Сохранить</button>
                        <a class="act-btn act-cancel" href="{esc(cancel_href)}">Отмена</a>
                    </td>
                </form>
            </tr>
            """)
        else:
            edit_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page, "edit": pk, "select": select_id})
            sel_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page, "select": pk})
            eb_cls = edu_badge_class(r["education"])
            body_rows.append(f"""
            <tr{cls_attr}>
                <td><span class="id-badge">#{esc(pk)}</span></td>
                <td><b>{esc(r['full_name'])}</b></td>
                <td>{esc(r['address'])}</td>
                <td class="nowrap-col">{esc(r['phone'])}</td>
                <td><span class="edu-badge {eb_cls}">{esc(r['education'])}</span></td>
                <td class="col-actions">
                    <a class="act-btn act-sel" href="{esc(sel_href)}">Выбрать</a>
                    <a class="act-btn act-edit" href="{esc(edit_href)}">Изм.</a>
                    <form method="POST" action="/delete" class="inline-form" onsubmit="return confirm('Удалить читателя №{esc(pk)}?');">
                        <input type="hidden" name="reader_id" value="{esc(pk)}">
                        <input type="hidden" name="sort" value="{esc(sort_col)}">
                        <input type="hidden" name="dir" value="{esc(sort_dir)}">
                        <input type="hidden" name="page" value="{page}">
                        <button type="submit" class="act-btn act-del">Удал.</button>
                    </form>
                </td>
            </tr>
            """)

    if not body_rows:
        body_rows.append('<tr><td colspan="6" class="empty-msg">Нет данных для отображения</td></tr>')

    pager_links = []
    for p in range(1, total_pages + 1):
        if p == page:
            pager_links.append(f'<span class="pg-dot pg-dot-active">{p}</span>')
        else:
            href = build_query({"sort": sort_col, "dir": sort_dir, "page": p, "select": select_id})
            pager_links.append(f'<a class="pg-dot" href="{esc(href)}">{p}</a>')

    selected_panel = ""
    if selected_row:
        selected_panel = f"""
        <div class="selected-banner">
            <div class="sel-head">Выбранный абонент — билет №{esc(selected_row['reader_id'])}</div>
            <div class="sel-body">
                <div><b>ФИО:</b> {esc(selected_row['full_name'])}</div>
                <div><b>Адрес:</b> {esc(selected_row['address'])}</div>
                <div><b>Телефон:</b> {esc(selected_row['phone'])}</div>
                <div><b>Образование:</b> {esc(selected_row['education'])}</div>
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
    <title>Портал «Читатели и абонемент» — Таблица «Читатели»</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            background: #F1F5F9;
            font-family: "Segoe UI", Tahoma, Arial, sans-serif;
            color: #0F172A;
        }}
        .navbar {{
            background: #0F172A;
            color: #FFFFFF;
            padding: 13px 28px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 3px solid #2563EB;
        }}
        .nav-brand {{
            font-size: 17px;
            font-weight: 700;
            letter-spacing: 0.2px;
        }}
        .nav-tag {{
            font-size: 12px;
            background: #1E3A8A;
            color: #DBEAFE;
            padding: 4px 12px;
            border-radius: 999px;
            font-weight: 600;
        }}
        .wrapper {{
            max-width: 1140px;
            margin: 18px auto 24px;
            padding: 0 20px;
        }}
        /* KPI-карточки */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 14px;
            margin-bottom: 14px;
        }}
        .kpi-card {{
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-top: 3px solid #2563EB;
            border-radius: 8px;
            padding: 12px 16px;
        }}
        .kpi-label {{
            font-size: 11px;
            text-transform: uppercase;
            color: #64748B;
            font-weight: 700;
            letter-spacing: 0.5px;
        }}
        .kpi-value {{
            margin-top: 4px;
            font-size: 19px;
            font-weight: 700;
            color: #1E3A8A;
        }}
        .kpi-sub {{
            font-size: 11px;
            color: #64748B;
            margin-top: 2px;
        }}
        /* Панель добавления НАД таблицей */
        .add-bar {{
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 8px;
            padding: 12px 16px;
            margin-bottom: 14px;
        }}
        .add-bar-title {{
            font-size: 13px;
            font-weight: 700;
            color: #1E3A8A;
            margin-bottom: 8px;
        }}
        .add-grid {{
            display: grid;
            grid-template-columns: 95px 1.3fr 1.4fr 150px 140px 120px;
            gap: 8px;
            align-items: center;
        }}
        .add-grid input {{
            padding: 6px 9px;
            border: 1px solid #CBD5E1;
            border-radius: 5px;
            font-size: 13px;
            background: #F8FAFC;
            width: 100%;
        }}
        .btn-add {{
            background: #2563EB;
            color: #FFFFFF;
            border: none;
            border-radius: 5px;
            padding: 7px 12px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
        }}
        .btn-add:hover {{ background: #1D4ED8; }}

        /* Карточка таблицы */
        .table-card {{
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
        }}
        .table-head-bar {{
            padding: 12px 16px;
            background: #EFF6FF;
            border-bottom: 1px solid #BFDBFE;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .table-head-bar h2 {{
            margin: 0;
            font-size: 16px;
            color: #1E3A8A;
        }}
        .pager-inline {{
            display: flex;
            align-items: center;
            gap: 5px;
            font-size: 12px;
            color: #475569;
        }}
        .pg-dot {{
            display: inline-block;
            min-width: 26px;
            text-align: center;
            padding: 3px 7px;
            border-radius: 999px;
            background: #FFFFFF;
            border: 1px solid #93C5FD;
            color: #1E3A8A;
            text-decoration: none;
            font-weight: 700;
        }}
        .pg-dot:hover {{ background: #DBEAFE; }}
        .pg-dot-active {{
            background: #1E3A8A;
            color: #FFFFFF;
            border-color: #1E3A8A;
        }}
        table.gridview {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        table.gridview th {{
            background: #F8FAFC;
            color: #1E3A8A;
            font-weight: 700;
            text-align: left;
            padding: 10px 12px;
            border-bottom: 2px solid #CBD5E1;
            white-space: nowrap;
        }}
        table.gridview th a {{
            color: #1E3A8A;
            text-decoration: none;
        }}
        table.gridview th a:hover {{ color: #2563EB; text-decoration: underline; }}
        .col-actions-th {{ text-align: right !important; }}
        table.gridview td {{
            padding: 10px 12px;
            border-bottom: 1px solid #E2E8F0;
            background: #FFFFFF;
        }}
        table.gridview tr.alt-row td {{ background: #F8FAFC; }}
        table.gridview tr.selected-row td {{
            background: #DBEAFE !important;
            color: #1E3A8A !important;
        }}
        table.gridview tr.edit-row td {{ background: #FEFCE8 !important; }}
        .id-badge {{
            display: inline-block;
            background: #EFF6FF;
            color: #1E3A8A;
            border: 1px solid #BFDBFE;
            padding: 2px 7px;
            border-radius: 999px;
            font-weight: 700;
            font-size: 12px;
        }}
        .edu-badge {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 700;
            white-space: nowrap;
        }}
        .edu-blue {{ background: #DBEAFE; color: #1E40AF; }}
        .edu-amber {{ background: #FEF3C7; color: #92400E; }}
        .edu-slate {{ background: #E2E8F0; color: #334155; }}
        .nowrap-col {{ white-space: nowrap; }}
        .col-actions {{
            white-space: nowrap;
            text-align: right;
            width: 195px;
        }}
        .inline-form {{ display: inline; margin: 0; }}
        .act-btn {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 700;
            text-decoration: none;
            border: 1px solid #CBD5E1;
            background: #FFFFFF;
            color: #1E3A8A;
            cursor: pointer;
            font-family: inherit;
        }}
        .act-sel {{ border-color: #93C5FD; color: #1D4ED8; }}
        .act-edit {{ border-color: #CBD5E1; color: #334155; }}
        .act-del {{ border-color: #FECACA; color: #DC2626; background: #FEF2F2; }}
        .act-save {{ background: #1E3A8A; color: #FFFFFF; border-color: #1E3A8A; }}
        .act-cancel {{ background: #F1F5F9; color: #475569; }}
        .cell-input {{
            width: 100%;
            padding: 4px 6px;
            border: 1px solid #3B82F6;
            border-radius: 4px;
            font-size: 12px;
        }}
        .selected-banner {{
            margin-top: 14px;
            background: #1E3A8A;
            color: #FFFFFF;
            border-radius: 8px;
            padding: 12px 16px;
            font-size: 13px;
        }}
        .sel-head {{
            font-weight: 700;
            font-size: 14px;
            margin-bottom: 6px;
            color: #DBEAFE;
        }}
        .sel-body {{
            display: flex;
            flex-wrap: wrap;
            gap: 18px;
        }}
        .alert {{
            padding: 9px 14px;
            margin-bottom: 12px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
        }}
        .alert-ok {{ background: #ECFDF5; border: 1px solid #6EE7B7; color: #065F46; }}
        .alert-err {{ background: #FEF2F2; border: 1px solid #FCA5A5; color: #991B1B; }}
        .empty-msg {{ text-align: center; padding: 18px; color: #64748B; }}
    </style>
</head>
<body>
    <header class="navbar">
        <div class="nav-brand">Абонемент библиотеки — Картотека читателей</div>
        <div class="nav-tag">ЛР №7 • Вариант 16 • Малич А.В.</div>
    </header>

    <div class="wrapper">
        {alert_html}

        <section class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Всего читателей в базе</div>
                <div class="kpi-value">{total_rows} чел.</div>
                <div class="kpi-sub">С высшим / нез. высшим: {higher_edu} чел.</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Постраничный вывод</div>
                <div class="kpi-value">Страница {page} / {total_pages}</div>
                <div class="kpi-sub">По {PAGE_SIZE} записей на страницу</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Активная сортировка</div>
                <div class="kpi-value">{esc(ALLOWED_SORT[sort_col])} {'▼' if sort_dir == 'desc' else '▲'}</div>
                <div class="kpi-sub">{'По убыванию' if sort_dir == 'desc' else 'По возрастанию'}</div>
            </div>
        </section>

        <section class="add-bar">
            <div class="add-bar-title">Регистрация нового читателя</div>
            <form method="POST" action="/add" class="add-grid">
                <input type="hidden" name="sort" value="{esc(sort_col)}">
                <input type="hidden" name="dir" value="{esc(sort_dir)}">
                <input type="number" name="reader_id" placeholder="Билет №" min="1" required>
                <input type="text" name="full_name" placeholder="ФИО читателя" required>
                <input type="text" name="address" placeholder="Адрес проживания" required>
                <input type="text" name="phone" placeholder="Телефон" required>
                <input type="text" name="education" placeholder="Образование" required>
                <button type="submit" class="btn-add">Добавить</button>
            </form>
        </section>

        <section class="table-card">
            <div class="table-head-bar">
                <h2>Таблица «Читатели» (READERS)</h2>
                <div class="pager-inline">
                    <span>Страницы:</span>
                    {"".join(pager_links)}
                </div>
            </div>
            <table class="gridview">
                <thead>
                    <tr>{"".join(header_cells)}</tr>
                </thead>
                <tbody>
                    {"".join(body_rows)}
                </tbody>
            </table>
        </section>

        {selected_panel}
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
