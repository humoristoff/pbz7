import importlib.util
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import HTTPServer
from PIL import Image

EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(EDGE_PATH):
    EDGE_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

def load_module(mod_name, file_path):
    spec = importlib.util.spec_from_file_location(mod_name, file_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod

def take_screenshot(url, out_path, width=1200, height=740):
    cmd = [
        EDGE_PATH,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--window-size={width},{height}",
        f"--screenshot={out_path}",
        url,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Аккуратно подрезаем лишние пустые поля снизу, сохраняя небольшой отступ
    img = Image.open(out_path).convert("RGB")
    bg = img.getpixel((5, img.height - 5))
    pixels = img.load()
    last_y = img.height - 1
    for y in range(img.height - 1, 0, -1):
        row_diff = False
        for x in range(0, img.width, 4):
            if pixels[x, y] != bg:
                row_diff = True
                break
        if row_diff:
            last_y = min(img.height, y + 24)
            break
    if last_y < img.height - 10:
        img = img.crop((0, 0, img.width, last_y))
        img.save(out_path)
    return img.size

def post_form(url, data):
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    with urllib.request.urlopen(req) as resp:
        return resp.geturl()

def capture_variant(name, base_dir, port, handler_cls_name, shots, add_payload, delete_payload):
    print(f"=== Захват скриншотов: {name} ===")
    if base_dir not in sys.path:
        sys.path.insert(0, base_dir)
    # Сбрасываем кэш database/app между вариантами
    for k in ("database", "app"):
        sys.modules.pop(k, None)

    db_mod = load_module("database", os.path.join(base_dir, "database.py"))
    app_mod = load_module("app", os.path.join(base_dir, "app.py"))
    db_mod.init_db()

    handler_cls = getattr(app_mod, handler_cls_name)
    server = HTTPServer(("127.0.0.1", port), handler_cls)
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    time.sleep(0.3)

    img_dir = os.path.join(base_dir, "report_images")
    os.makedirs(img_dir, exist_ok=True)
    base_url = f"http://127.0.0.1:{port}"

    try:
        for fname, query in shots:
            out_path = os.path.join(img_dir, fname)
            size = take_screenshot(base_url + query, out_path)
            print(f"  {fname}: {size}")

        # 5-й скриншот: реальное добавление новой записи через POST /add
        final_url = post_form(base_url + "/add", add_payload)
        out_added = os.path.join(img_dir, "web_added.png")
        size = take_screenshot(final_url, out_added)
        print(f"  web_added.png: {size}")

        # Удаляем тестовую запись, чтобы база осталась в исходном состоянии
        post_form(base_url + "/delete", delete_payload)
    finally:
        server.shutdown()
        server.server_close()
        if base_dir in sys.path:
            sys.path.remove(base_dir)

def main():
    # Вариант 17
    capture_variant(
        name="Вариант 17 (Библиотека — Книги)",
        base_dir=r"D:\study\projects\third\pbz\pbz7",
        port=8117,
        handler_cls_name="LibraryWebHandler",
        shots=[
            ("web_main.png", "/"),
            ("web_sorted.png", "/?sort=year&dir=desc&page=1"),
            ("web_paging_select.png", "/?sort=shifr&dir=asc&page=2&select=B007"),
            ("web_edit.png", "/?sort=shifr&dir=asc&page=1&edit=B002"),
        ],
        add_payload={
            "shifr": "B013",
            "author": "Пастернак Б.Л.",
            "title": "Доктор Живаго",
            "publisher": "АСТ",
            "year": "2023",
            "sort": "shifr",
            "dir": "desc",
        },
        delete_payload={"shifr": "B013", "sort": "shifr", "dir": "asc", "page": "1"},
    )

    # Вариант 15
    capture_variant(
        name="Вариант 15 (Склад товаров — Товары)",
        base_dir=r"D:\study\projects\third\pbz\pbz7\pbz7_15",
        port=8115,
        handler_cls_name="WarehouseWebHandler",
        shots=[
            ("web_main.png", "/"),
            ("web_sorted.png", "/?sort=kol&dir=desc&page=1"),
            ("web_paging_select.png", "/?sort=kod_tovara&dir=asc&page=2&select=7"),
            ("web_edit.png", "/?sort=kod_tovara&dir=asc&page=1&edit=2"),
        ],
        add_payload={
            "name_t": "Компрессор воздушный",
            "sklad": 'ООО "Склад-Сервис"',
            "proizvoditel": "Makita Corp.",
            "edizmer": "шт",
            "kol": "14",
            "sort": "kod_tovara",
            "dir": "desc",
        },
        delete_payload={"kod_tovara": "13", "sort": "kod_tovara", "dir": "asc", "page": "1"},
    )

    # Вариант 16
    capture_variant(
        name="Вариант 16 (Читатели и абонемент — Читатели)",
        base_dir=r"D:\study\projects\third\pbz\pbz7\pbz7_16",
        port=8116,
        handler_cls_name="ReadersWebHandler",
        shots=[
            ("web_main.png", "/"),
            ("web_sorted.png", "/?sort=full_name&dir=asc&page=1"),
            ("web_paging_select.png", "/?sort=reader_id&dir=asc&page=2&select=507"),
            ("web_edit.png", "/?sort=reader_id&dir=asc&page=1&edit=502"),
        ],
        add_payload={
            "reader_id": "513",
            "full_name": "Кравченко Павел Олегович",
            "address": "ул. Брестских Дивизий, д. 14",
            "phone": "+375-29-777-11-22",
            "education": "Высшее",
            "sort": "reader_id",
            "dir": "desc",
        },
        delete_payload={"reader_id": "513", "sort": "reader_id", "dir": "asc", "page": "1"},
    )

    print("Все 15 браузерных скриншотов успешно сняты!")

if __name__ == "__main__":
    main()
