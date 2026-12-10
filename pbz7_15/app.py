import html
import math
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from database import get_connection, init_db

HOST = "127.0.0.1"
PORT = 8015
PAGE_SIZE = 5

ALLOWED_SORT = {
    "kod_tovara": "Код",
    "name_t": "Наименование товара",
    "sklad": "Склад / Организация",
    "proizvoditel": "Производитель",
    "edizmer": "Ед. изм.",
    "kol": "Количество",
}

def esc(val):
    return html.escape("" if val is None else str(val), quote=True)

def build_query(params):
    clean = {k: v for k, v in params.items() if v not in (None, "")}
    return "?" + urlencode(clean) if clean else "/"

def render_page(sort_col="kod_tovara", sort_dir="asc", page=1, edit_id=None, select_id=None, message="", error=""):
    if sort_col not in ALLOWED_SORT:
        sort_col = "kod_tovara"
    sort_dir = "desc" if sort_dir == "desc" else "asc"

    conn = get_connection()
    total_rows = conn.execute("SELECT COUNT(*) FROM tovary").fetchone()[0]
    total_pages = max(1, math.ceil(total_rows / PAGE_SIZE))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * PAGE_SIZE

    rows = conn.execute(
        f"SELECT kod_tovara, name_t, sklad, proizvoditel, edizmer, kol FROM tovary "
        f"ORDER BY {sort_col} {'DESC' if sort_dir == 'desc' else 'ASC'} LIMIT ? OFFSET ?",
        (PAGE_SIZE, offset)
    ).fetchall()

    selected_row = None
    if select_id is not None:
        selected_row = conn.execute(
            "SELECT kod_tovara, name_t, sklad, proizvoditel, edizmer, kol FROM tovary WHERE kod_tovara = ?",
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
        pk = str(r["kod_tovara"])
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
                    <input type="hidden" name="kod_tovara" value="{esc(pk)}">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <input type="hidden" name="page" value="{page}">
                    <td class="col-actions">
                        <button type="submit" class="btn-link btn-save">Сохранить</button>
                        <a class="btn-link btn-cancel" href="{esc(cancel_href)}">Отмена</a>
                    </td>
                    <td class="num-col">{esc(pk)}</td>
                    <td><input type="text" name="name_t" value="{esc(r['name_t'])}" class="cell-input" required></td>
                    <td><input type="text" name="sklad" value="{esc(r['sklad'])}" class="cell-input" required></td>
                    <td><input type="text" name="proizvoditel" value="{esc(r['proizvoditel'])}" class="cell-input" required></td>
                    <td><input type="text" name="edizmer" value="{esc(r['edizmer'])}" class="cell-input cell-sm" required></td>
                    <td><input type="number" name="kol" value="{esc(r['kol'])}" class="cell-input cell-sm" min="0" required></td>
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
                    <form method="POST" action="/delete" class="inline-form" onsubmit="return confirm('Удалить товар №{esc(pk)}?');">
                        <input type="hidden" name="kod_tovara" value="{esc(pk)}">
                        <input type="hidden" name="sort" value="{esc(sort_col)}">
                        <input type="hidden" name="dir" value="{esc(sort_dir)}">
                        <input type="hidden" name="page" value="{page}">
                        <button type="submit" class="btn-link btn-del">Удалить</button>
                    </form>
                    <a class="btn-link" href="{esc(sel_href)}">Выбрать</a>
                </td>
                <td class="num-col">{esc(pk)}</td>
                <td>{esc(r['name_t'])}</td>
                <td>{esc(r['sklad'])}</td>
                <td>{esc(r['proizvoditel'])}</td>
                <td class="num-col">{esc(r['edizmer'])}</td>
                <td class="num-col">{esc(r['kol'])}</td>
            </tr>
            """)

    if not body_rows:
        body_rows.append('<tr><td colspan="7" class="empty-msg">Нет данных для отображения</td></tr>')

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
            <div class="selected-title">Выбранная позиция номенклатуры (Enable Selection):</div>
            <div class="selected-grid">
                <span><b>Код:</b> {esc(selected_row['kod_tovara'])}</span>
                <span><b>Товар:</b> {esc(selected_row['name_t'])}</span>
                <span><b>Склад:</b> {esc(selected_row['sklad'])}</span>
                <span><b>Производитель:</b> {esc(selected_row['proizvoditel'])}</span>
                <span><b>Остаток:</b> {esc(selected_row['kol'])} {esc(selected_row['edizmer'])}</span>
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
    <title>Web-приложение АСУ «Склад товаров» — Таблица «Товары»</title>
    <style>
        body {{
            margin: 0;
            padding: 24px;
            background: #F0FDF4;
            font-family: "Segoe UI", Tahoma, Arial, sans-serif;
            color: #0F172A;
        }}
        .container {{
            max-width: 1120px;
            margin: 0 auto;
            background: #FFFFFF;
            border: 1px solid #BBF7D0;
            border-radius: 6px;
            box-shadow: 0 2px 10px rgba(15, 118, 110, 0.08);
            overflow: hidden;
        }}
        .page-header {{
            background: #0F766E;
            color: #FFFFFF;
            padding: 18px 24px;
            border-bottom: 3px solid #115E59;
        }}
        .page-header h1 {{
            margin: 0;
            font-size: 22px;
            font-weight: 700;
        }}
        .page-subtitle {{
            margin-top: 4px;
            font-size: 13px;
            color: #CCFBF1;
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
            color: #0F766E;
            margin: 0;
        }}
        .table-meta {{
            font-size: 13px;
            color: #475569;
        }}
        /* Стиль GridView AutoFormat (Emerald / Ocean) */
        table.gridview {{
            width: 100%;
            border-collapse: collapse;
            border: 1px solid #99F6E4;
            font-size: 14px;
        }}
        table.gridview th {{
            background: #0F766E;
            color: #FFFFFF;
            font-weight: 700;
            text-align: left;
            padding: 10px 10px;
            border: 1px solid #0D645D;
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
            border: 1px solid #CCFBF1;
            background: #ECFEFF;
            color: #0F172A;
        }}
        table.gridview tr.alt-row td {{
            background: #FFFFFF;
        }}
        table.gridview tr.selected-row td {{
            background: #047857 !important;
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
        .inline-form {{
            display: inline;
            margin: 0;
        }}
        .btn-link {{
            background: none;
            border: none;
            padding: 2px 4px;
            color: #0F766E;
            font-family: inherit;
            font-size: 13px;
            font-weight: 600;
            text-decoration: underline;
            cursor: pointer;
        }}
        .btn-link:hover {{
            color: #134E4A;
        }}
        .btn-del {{ color: #DC2626; }}
        .btn-save {{ color: #047857; }}
        .btn-cancel {{ color: #475569; }}
        .cell-input {{
            width: 96%;
            padding: 4px 6px;
            border: 1px solid #14B8A6;
            border-radius: 3px;
            font-size: 13px;
            box-sizing: border-box;
        }}
        .cell-sm {{ width: 68px; }}
        .pager-row td {{
            background: #CCFBF1 !important;
            color: #0F766E !important;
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
            color: #0F766E;
            border: 1px solid #0F766E;
        }}
        .page-link:hover {{
            background: #0F766E;
            color: #FFFFFF;
        }}
        .page-current {{
            background: #0F766E;
            color: #FFFFFF;
            border: 1px solid #0F766E;
        }}
        .selected-card {{
            margin-top: 14px;
            padding: 12px 16px;
            background: #F0FDF4;
            border-left: 4px solid #0F766E;
            border-radius: 3px;
            font-size: 13px;
        }}
        .selected-title {{
            font-weight: 700;
            color: #0F766E;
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
            border: 1px solid #A7F3D0;
            border-radius: 4px;
        }}
        .add-panel h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
            color: #0F766E;
        }}
        .add-form {{
            display: grid;
            grid-template-columns: 1.3fr 1.1fr 1.1fr 85px 95px 115px;
            gap: 8px;
            align-items: center;
        }}
        .add-form input {{
            padding: 6px 8px;
            border: 1px solid #99F6E4;
            border-radius: 3px;
            font-size: 13px;
            width: 100%;
            box-sizing: border-box;
        }}
        .btn-primary {{
            background: #047857;
            color: #FFFFFF;
            border: 1px solid #065F46;
            border-radius: 3px;
            padding: 7px 12px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
        }}
        .btn-primary:hover {{
            background: #065F46;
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
            <h1>АСУ «Склад товаров» (Web-приложение)</h1>
            <div class="page-subtitle">Лабораторная работа №7 • Вариант 15 (Маковей Е.В.) • Табличное представление данных (GridView)</div>
        </div>
        <div class="content">
            {alert_html}
            <div class="table-caption-bar">
                <h2 class="table-caption">Таблица «Товары» (TOVARY)</h2>
                <div class="table-meta">Всего позиций: <b>{total_rows}</b> | Страница <b>{page}</b> из <b>{total_pages}</b> | Сортировка: <b>{esc(ALLOWED_SORT[sort_col])}</b> ({'по убыванию' if sort_dir == 'desc' else 'по возрастанию'})</div>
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
                        <td colspan="7">Страницы: {"".join(pager_links)}</td>
                    </tr>
                </tfoot>
            </table>

            {selected_panel}

            <div class="add-panel">
                <h3>Добавить новую товарную позицию на склад</h3>
                <form method="POST" action="/add" class="add-form">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <input type="text" name="name_t" placeholder="Наименование товара" required>
                    <input type="text" name="sklad" placeholder="Склад / Организация" required>
                    <input type="text" name="proizvoditel" placeholder="Производитель" required>
                    <input type="text" name="edizmer" placeholder="Ед. изм." required>
                    <input type="number" name="kol" placeholder="Кол-во" min="0" required>
                    <button type="submit" class="btn-primary">Добавить</button>
                </form>
            </div>

            <div class="footer-note">SQLite + Python HTTP Server • Поддержка сортировки, пагинации, выбора, редактирования, удаления и добавления записей</div>
        </div>
    </div>
</body>
</html>
"""

class WarehouseWebHandler(BaseHTTPRequestHandler):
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
        sort_col = qs.get("sort", ["kod_tovara"])[0]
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
        sort_col = form.get("sort", "kod_tovara")
        sort_dir = form.get("dir", "asc")
        page = form.get("page", "1")

        if parsed.path == "/add":
            try:
                kol = int(form.get("kol", "0"))
                conn = get_connection()
                conn.execute(
                    "INSERT INTO tovary (name_t, sklad, proizvoditel, edizmer, kol) VALUES (?, ?, ?, ?, ?)",
                    (form.get("name_t", ""), form.get("sklad", ""), form.get("proizvoditel", ""), form.get("edizmer", ""), kol)
                )
                conn.commit()
                conn.close()
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "msg": "Товарная позиция успешно добавлена."}))
            except (ValueError, sqlite3.Error) as e:
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "err": f"Ошибка добавления: {e}"}))

        elif parsed.path == "/update":
            try:
                kod = int(form.get("kod_tovara", "0"))
                kol = int(form.get("kol", "0"))
                conn = get_connection()
                conn.execute(
                    "UPDATE tovary SET name_t = ?, sklad = ?, proizvoditel = ?, edizmer = ?, kol = ? WHERE kod_tovara = ?",
                    (form.get("name_t", ""), form.get("sklad", ""), form.get("proizvoditel", ""), form.get("edizmer", ""), kol, kod)
                )
                conn.commit()
                conn.close()
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "msg": f"Товар №{kod} обновлен."}))
            except (ValueError, sqlite3.Error) as e:
                self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "err": f"Ошибка обновления: {e}"}))

        elif parsed.path == "/delete":
            kod = form.get("kod_tovara", "")
            conn = get_connection()
            conn.execute("DELETE FROM tovary WHERE kod_tovara = ?", (kod,))
            conn.commit()
            conn.close()
            self._redirect(build_query({"sort": sort_col, "dir": sort_dir, "page": page, "msg": f"Товар №{kod} удален."}))

        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

def run_server(open_browser=True):
    init_db()
    server = HTTPServer((HOST, PORT), WarehouseWebHandler)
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
