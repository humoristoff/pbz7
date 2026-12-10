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
    "kol": "Кол-во",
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
    total_qty = conn.execute("SELECT COALESCE(SUM(kol), 0) FROM tovary").fetchone()[0]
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

    header_cells = ['<th class="col-actions">Управление</th>']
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
                        <button type="submit" class="pill pill-save">Сохр.</button>
                        <a class="pill pill-cancel" href="{esc(cancel_href)}">Отмена</a>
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
                    <a class="pill pill-edit" href="{esc(edit_href)}">Изм.</a>
                    <form method="POST" action="/delete" class="inline-form" onsubmit="return confirm('Удалить товар №{esc(pk)}?');">
                        <input type="hidden" name="kod_tovara" value="{esc(pk)}">
                        <input type="hidden" name="sort" value="{esc(sort_col)}">
                        <input type="hidden" name="dir" value="{esc(sort_dir)}">
                        <input type="hidden" name="page" value="{page}">
                        <button type="submit" class="pill pill-del">Удал.</button>
                    </form>
                    <a class="pill pill-sel" href="{esc(sel_href)}">Выбр.</a>
                </td>
                <td class="num-col">{esc(pk)}</td>
                <td><b>{esc(r['name_t'])}</b></td>
                <td>{esc(r['sklad'])}</td>
                <td>{esc(r['proizvoditel'])}</td>
                <td class="num-col">{esc(r['edizmer'])}</td>
                <td class="num-col"><b>{esc(r['kol'])}</b></td>
            </tr>
            """)

    if not body_rows:
        body_rows.append('<tr><td colspan="7" class="empty-msg">Нет данных для отображения</td></tr>')

    pager_items = []
    if page > 1:
        prev_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page - 1, "select": select_id})
        pager_items.append(f'<a class="pg-btn" href="{esc(prev_href)}">« Пред.</a>')
    for p in range(1, total_pages + 1):
        if p == page:
            pager_items.append(f'<span class="pg-btn pg-active">{p}</span>')
        else:
            href = build_query({"sort": sort_col, "dir": sort_dir, "page": p, "select": select_id})
            pager_items.append(f'<a class="pg-btn" href="{esc(href)}">{p}</a>')
    if page < total_pages:
        next_href = build_query({"sort": sort_col, "dir": sort_dir, "page": page + 1, "select": select_id})
        pager_items.append(f'<a class="pg-btn" href="{esc(next_href)}">След. »</a>')

    selected_panel = ""
    if selected_row:
        selected_panel = f"""
        <div class="side-card selected-box">
            <div class="side-card-title">Выбранная позиция</div>
            <div class="kv-row"><span>Код товара:</span><b>#{esc(selected_row['kod_tovara'])}</b></div>
            <div class="kv-row"><span>Товар:</span><b>{esc(selected_row['name_t'])}</b></div>
            <div class="kv-row"><span>Склад:</span><b>{esc(selected_row['sklad'])}</b></div>
            <div class="kv-row"><span>Производитель:</span><b>{esc(selected_row['proizvoditel'])}</b></div>
            <div class="kv-row"><span>Остаток:</span><b>{esc(selected_row['kol'])} {esc(selected_row['edizmer'])}</b></div>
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
    <title>АСУ «Склад товаров» — Web-приложение (Таблица «Товары»)</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            padding: 18px;
            background: #ECFDF5;
            font-family: "Segoe UI", Tahoma, Arial, sans-serif;
            color: #0F172A;
        }}
        .layout {{
            max-width: 1160px;
            margin: 0 auto;
            display: grid;
            grid-template-columns: 275px 1fr;
            gap: 16px;
            align-items: start;
        }}
        /* Боковая панель слева */
        .sidebar {{
            display: flex;
            flex-direction: column;
            gap: 14px;
        }}
        .brand-card {{
            background: #0F766E;
            color: #FFFFFF;
            padding: 16px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(15, 118, 110, 0.18);
        }}
        .brand-card h1 {{
            margin: 0;
            font-size: 18px;
            font-weight: 700;
        }}
        .brand-card p {{
            margin: 5px 0 0;
            font-size: 12px;
            color: #CCFBF1;
        }}
        .side-card {{
            background: #FFFFFF;
            border: 1px solid #A7F3D0;
            border-radius: 10px;
            padding: 14px;
            box-shadow: 0 1px 4px rgba(15, 118, 110, 0.06);
        }}
        .side-card-title {{
            font-size: 13px;
            font-weight: 700;
            color: #0F766E;
            text-transform: uppercase;
            letter-spacing: 0.4px;
            margin-bottom: 10px;
            padding-bottom: 6px;
            border-bottom: 1px solid #D1FAE5;
        }}
        .form-field {{
            margin-bottom: 8px;
        }}
        .form-field label {{
            display: block;
            font-size: 11px;
            font-weight: 600;
            color: #334155;
            margin-bottom: 3px;
        }}
        .form-field input {{
            width: 100%;
            padding: 6px 8px;
            border: 1px solid #99F6E4;
            border-radius: 6px;
            font-size: 13px;
            background: #F8FAFC;
        }}
        .form-row-2 {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
        }}
        .btn-add {{
            width: 100%;
            margin-top: 6px;
            padding: 8px 12px;
            background: #047857;
            color: #FFFFFF;
            border: none;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
        }}
        .btn-add:hover {{ background: #065F46; }}
        .selected-box {{
            background: #F0FDF4;
            border-color: #10B981;
        }}
        .kv-row {{
            display: flex;
            justify-content: space-between;
            gap: 8px;
            font-size: 12px;
            padding: 3px 0;
            border-bottom: 1px dashed #D1FAE5;
        }}
        .kv-row:last-child {{ border-bottom: none; }}
        .kv-row span {{ color: #475569; }}
        .kv-row b {{ text-align: right; color: #064E3B; }}

        /* Правая основная рабочая область */
        .main-card {{
            background: #FFFFFF;
            border: 1px solid #A7F3D0;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(15, 118, 110, 0.08);
        }}
        .main-topbar {{
            padding: 14px 18px;
            background: #F0FDF4;
            border-bottom: 1px solid #A7F3D0;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
        }}
        .main-topbar h2 {{
            margin: 0;
            font-size: 17px;
            color: #0F766E;
        }}
        .stats-chips {{
            display: flex;
            gap: 8px;
            font-size: 12px;
        }}
        .chip {{
            background: #FFFFFF;
            border: 1px solid #99F6E4;
            color: #0F766E;
            padding: 3px 9px;
            border-radius: 999px;
            font-weight: 600;
        }}
        .table-wrap {{
            padding: 14px 18px 16px;
        }}
        table.gridview {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        table.gridview th {{
            background: #115E59;
            color: #FFFFFF;
            text-align: left;
            padding: 9px 8px;
            border-bottom: 2px solid #0D9488;
            white-space: nowrap;
        }}
        table.gridview th a {{
            color: #FFFFFF;
            text-decoration: none;
            display: block;
        }}
        table.gridview th a:hover {{ color: #99F6E4; }}
        table.gridview td {{
            padding: 9px 8px;
            border-bottom: 1px solid #D1FAE5;
            background: #FFFFFF;
        }}
        table.gridview tr.alt-row td {{
            background: #F4FDF9;
        }}
        table.gridview tr.selected-row td {{
            background: #0F766E !important;
            color: #FFFFFF !important;
        }}
        table.gridview tr.selected-row b {{ color: #FFFFFF !important; }}
        table.gridview tr.edit-row td {{
            background: #FEFCE8 !important;
        }}
        .col-actions {{ white-space: nowrap; width: 165px; }}
        .num-col {{ text-align: center; }}
        .inline-form {{ display: inline; margin: 0; }}
        .pill {{
            display: inline-block;
            padding: 3px 7px;
            border-radius: 5px;
            font-size: 11px;
            font-weight: 700;
            text-decoration: none;
            border: 1px solid transparent;
            cursor: pointer;
            font-family: inherit;
        }}
        .pill-edit {{ background: #ECFDF5; color: #047857; border-color: #6EE7B7; }}
        .pill-del {{ background: #FEF2F2; color: #DC2626; border-color: #FECACA; }}
        .pill-sel {{ background: #EFF6FF; color: #1D4ED8; border-color: #BFDBFE; }}
        .pill-save {{ background: #047857; color: #FFFFFF; }}
        .pill-cancel {{ background: #E2E8F0; color: #334155; }}
        .cell-input {{
            width: 100%;
            padding: 4px 6px;
            border: 1px solid #0D9488;
            border-radius: 4px;
            font-size: 12px;
        }}
        .cell-sm {{ width: 58px; }}
        .pager-bar {{
            margin-top: 12px;
            padding-top: 10px;
            border-top: 1px solid #D1FAE5;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 12px;
            color: #475569;
        }}
        .pager-controls {{ display: flex; gap: 5px; }}
        .pg-btn {{
            padding: 4px 10px;
            border-radius: 6px;
            border: 1px solid #99F6E4;
            background: #F0FDF4;
            color: #0F766E;
            text-decoration: none;
            font-weight: 700;
        }}
        .pg-btn:hover {{ background: #CCFBF1; }}
        .pg-active {{
            background: #0F766E;
            color: #FFFFFF;
            border-color: #0F766E;
        }}
        .alert {{
            margin: 12px 18px 0;
            padding: 8px 12px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
        }}
        .alert-ok {{ background: #D1FAE5; color: #065F46; border: 1px solid #6EE7B7; }}
        .alert-err {{ background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }}
        .empty-msg {{ text-align: center; padding: 18px; color: #64748B; }}
    </style>
</head>
<body>
    <div class="layout">
        <aside class="sidebar">
            <div class="brand-card">
                <h1>АСУ «Склад товаров»</h1>
                <p>ЛР №7 • Вариант 15 • Маковей Е.В.</p>
            </div>

            <div class="side-card">
                <div class="side-card-title">Новый товар на склад</div>
                <form method="POST" action="/add">
                    <input type="hidden" name="sort" value="{esc(sort_col)}">
                    <input type="hidden" name="dir" value="{esc(sort_dir)}">
                    <div class="form-field">
                        <label>Наименование товара</label>
                        <input type="text" name="name_t" placeholder="Напр. Компрессор" required>
                    </div>
                    <div class="form-field">
                        <label>Склад / Организация</label>
                        <input type="text" name="sklad" placeholder='ООО "Склад-Сервис"' required>
                    </div>
                    <div class="form-field">
                        <label>Производитель</label>
                        <input type="text" name="proizvoditel" placeholder="Makita Corp." required>
                    </div>
                    <div class="form-row-2">
                        <div class="form-field">
                            <label>Ед. изм.</label>
                            <input type="text" name="edizmer" placeholder="шт" required>
                        </div>
                        <div class="form-field">
                            <label>Количество</label>
                            <input type="number" name="kol" placeholder="10" min="0" required>
                        </div>
                    </div>
                    <button type="submit" class="btn-add">Добавить позицию</button>
                </form>
            </div>

            {selected_panel}
        </aside>

        <main class="main-card">
            <div class="main-topbar">
                <h2>Таблица «Товары» (TOVARY)</h2>
                <div class="stats-chips">
                    <span class="chip">Позиций: {total_rows}</span>
                    <span class="chip">Суммарный остаток: {total_qty}</span>
                    <span class="chip">Сортировка: {esc(ALLOWED_SORT[sort_col])} {'▼' if sort_dir == 'desc' else '▲'}</span>
                </div>
            </div>

            {alert_html}

            <div class="table-wrap">
                <table class="gridview">
                    <thead>
                        <tr>{"".join(header_cells)}</tr>
                    </thead>
                    <tbody>
                        {"".join(body_rows)}
                    </tbody>
                </table>

                <div class="pager-bar">
                    <span>Страница <b>{page}</b> из <b>{total_pages}</b> (по {PAGE_SIZE} записей на странице)</span>
                    <div class="pager-controls">{"".join(pager_items)}</div>
                </div>
            </div>
        </main>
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
