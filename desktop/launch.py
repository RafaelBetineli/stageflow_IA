"""StageFlow local executable. The HTTP interface binds only to loopback."""

from __future__ import annotations

import argparse
from datetime import date, time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import logging
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread, RLock
from zipfile import ZIP_DEFLATED, ZipFile

from workspace import Workspace, draft_view


def json_default(value):
    if isinstance(value, (date, time)):
        return value.isoformat()
    raise TypeError(f"Unsupported value: {type(value).__name__}")


class LocalServer(ThreadingHTTPServer):
    def __init__(self, port: int, workspace: Workspace, ui: Path):
        super().__init__(("127.0.0.1", port), Handler)
        self.lock = RLock()
        self.workspace = workspace
        self.ui = ui
        self.origin = f"http://127.0.0.1:{self.server_port}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def dispatch(self, method: str):
        try:
            if self.headers.get("Host") != self.server.origin.removeprefix("http://"):
                self.respond_json({"error": "Origem inválida."}, HTTPStatus.FORBIDDEN)
                return
            if method == "POST" and (
                self.headers.get("Origin") != self.server.origin
                or self.headers.get_content_type() != "application/json"
            ):
                self.respond_json({"error": "Origem inválida."}, HTTPStatus.FORBIDDEN)
                return
            route = self.path.partition("?")[0]
            if route.startswith("/api/"):
                if method == "POST":
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 1024 * 1024:
                        raise ValueError("A solicitação excede o tamanho aceito.")
                    body = json.loads(self.rfile.read(length))
                    if not isinstance(body, dict):
                        raise ValueError("Dados inválidos.")
                else:
                    body = {}
                with self.server.lock:
                    self.api(method, route, body)
                return
            assets = {"/": "index.html", "/app.js": "app.js", "/app.css": "app.css"}
            if method == "GET" and route in assets:
                asset = self.server.ui / assets[route]
                self.respond(asset.read_bytes(), mimetypes.guess_type(asset.name)[0] or "text/plain")
            else:
                self.respond_json({"error": "Página não encontrada."}, HTTPStatus.NOT_FOUND)
        except BrokenPipeError:
            return
        except (ValueError, TypeError, KeyError) as error:
            self.respond_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        except Exception:
            logging.exception("Erro no StageFlow desktop")
            self.respond_json({"error": "O StageFlow encontrou um erro. Verifique o log local."},
                              HTTPStatus.INTERNAL_SERVER_ERROR)

    def api(self, method: str, route: str, body: dict):
        ws = self.server.workspace
        draft_match = re.fullmatch(r"/api/drafts/([a-f0-9]{32})(/download)?", route)
        order_match = re.fullmatch(r"/api/orders/(\d+)(/delete)?", route)
        if method == "GET":
            if route == "/api/workspace":
                return self.respond_json(ws.overview())
            version = re.fullmatch(r"/api/versions/([a-z0-9_/]+)", route)
            if version:
                return self.download(ws.ops.files(version[1]))
            if draft_match:
                draft_id, download = draft_match.groups()
                if not download:
                    return self.respond_json(draft_view(ws.drafts.load(draft_id)))
                paths = ws.download_paths(draft_id)
                return self.download(paths)
        if method == "POST":
            actions = {
                "/api/catalog": ws.catalog,
                "/api/validate": ws.validate_fields,
                "/api/draft-action": ws.ops.change_draft,
                "/api/backup": lambda _: ws.ops.backup(),
                "/api/restore": ws.ops.restore,
                "/api/open-folder": ws.ops.open_folder,
                "/api/orders": ws.upsert_order,
                "/api/order-action": ws.change_order,
                "/api/analyze": ws.analyze,
                "/api/drafts": ws.save_draft,
                "/api/plan": ws.plan,
                "/api/generate": ws.generate,
                "/api/company": lambda params: ws.local.company(params.get("cnpj", "")),
            }
            if route in actions:
                return self.respond_json(actions[route](body))
            if order_match:
                order_id = int(order_match[1])
                if order_match[2]:
                    ws.require_order(order_id)
                    with ws.ops.connection() as conn, conn:
                        conn.execute("UPDATE drafts SET order_id=NULL WHERE order_id=?", (order_id,))
                        conn.execute("DELETE FROM payments WHERE order_id=?", (order_id,))
                        conn.execute("DELETE FROM orders WHERE id=?", (order_id,))
                    return self.respond_json({"deleted": True})
                return self.respond_json(ws.upsert_order(body, order_id))
        return self.respond_json({"error": "Ação não encontrada."}, HTTPStatus.NOT_FOUND)

    def download(self, paths):
        if not paths:
            raise ValueError("Arquivos não encontrados na pasta de saída.")
        buffer = BytesIO()
        with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
            for path in paths:
                archive.write(path, arcname=path.name)
        return self.respond(buffer.getvalue(), "application/zip", filename="documentos-estagio.zip")

    def respond_json(self, value, status=HTTPStatus.OK):
        body = json.dumps(value, ensure_ascii=False, default=json_default).encode("utf-8")
        self.respond(body, "application/json; charset=utf-8", status)

    def respond(self, body: bytes, content_type: str, status=HTTPStatus.OK, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; style-src 'self'; "
                         "connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)


def project_home(executable: Path) -> Path | None:
    return next((parent for parent in executable.parents
                 if (parent / "src/stageflow/workflow.py").is_file() and (parent / "templates").is_dir()), None)


def initialize_templates(bundle: Path, target: Path) -> None:
    for model in (bundle / "templates").glob("*/*.docx"):
        destination = target / model.parent.name / model.name
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            with model.open("rb") as source:
                try:
                    with destination.open("xb") as file:
                        shutil.copyfileobj(source, file)
                except FileExistsError:
                    continue


def show_window(origin: str) -> None:
    try:
        import webview
    except ImportError:
        webview = None
    if webview is not None:
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.create_window("StageFlow", origin, width=1400, height=900, min_size=(760, 580))
        webview.start(gui="edgechromium")
        return

    for directory in (os.getenv("ProgramFiles"), os.getenv("ProgramFiles(x86)"), os.getenv("LOCALAPPDATA")):
        if not directory:
            continue
        for relative in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            executable = Path(directory) / relative
            if executable.is_file():
                with TemporaryDirectory(prefix="StageFlow-window-", ignore_cleanup_errors=True) as profile:
                    subprocess.run([str(executable), f"--app={origin}", f"--user-data-dir={profile}",
                                    "--no-first-run", "--disable-default-apps"], check=True)
                return
    raise RuntimeError("Instale o Microsoft Edge ou o Google Chrome para abrir a janela do StageFlow.")


def main() -> None:
    parser = argparse.ArgumentParser(description="StageFlow para Windows")
    parser.add_argument("--workspace", type=Path, help="Pasta com dados e modelos do StageFlow")
    parser.add_argument("--serve", action="store_true", help="Inicia apenas o servidor local")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()

    frozen = getattr(sys, "frozen", False)
    current = Path(sys.executable if frozen else __file__).resolve()
    bundle = Path(sys._MEIPASS) if frozen else current.parent.parent
    ui = bundle / ("ui" if frozen else "desktop/ui/dist")
    home = args.workspace or project_home(current) or Path(os.environ["LOCALAPPDATA"]) / "StageFlow"
    home.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=home / "stageflow-desktop.log", encoding="utf-8", level=logging.ERROR)
    if not (ui / "index.html").is_file():
        raise RuntimeError("A interface precisa ser compilada antes de iniciar o StageFlow.")
    initialize_templates(bundle, home / "templates")
    database = Path(os.getenv("STAGEFLOW_DATABASE", home / "data/stageflow.db"))
    workspace = Workspace(database, home / "templates", home / "output/docx")
    with LocalServer(args.port, workspace, ui) as server:
        if args.serve:
            print(server.origin, flush=True)
            server.serve_forever()
            return
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            show_window(server.origin)
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if not getattr(sys, "frozen", False):
            raise
        logging.exception("Não foi possível iniciar o StageFlow")
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, str(error), "StageFlow", 0x10)
        raise SystemExit(1)
