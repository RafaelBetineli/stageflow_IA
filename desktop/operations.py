"""Cadastros, versões de documentos e cópias locais da base."""
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

from stageflow.academics import AcademicRules
from stageflow.fields import FIELD_DEFINITIONS
from stageflow.repository import normalize_activity

STUDENT_KEYS = {field.key for field in FIELD_DEFINITIONS if field.group in ("aluno", "academico")
                and field.key not in {"MODULO_ESTAGIO", "DEPENDENCIA", "HISTORICO_MODULOS"}}


def draft_module(state):
    course = state.get("sf_course", "")
    rules = AcademicRules()
    try:
        if state.get("sf_kind") == "DP":
            selected = state.get(f"sf_dp_module_{course.casefold()}", state.get("sf_dp_module", ""))
            return rules.for_module(course, selected).module
        return rules.regular(course, state.get("sf_data", {}).get("SEMESTRE", "")).module
    except ValueError:
        return None


class Operations:
    def __init__(self, database, output):
        self.database = Path(database)
        self.output = output
        self.copies = self.database.parent / "backups"
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS students (ra TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS library (area TEXT, label TEXT, title TEXT NOT NULL,
                    PRIMARY KEY (area, label));
                CREATE TABLE IF NOT EXISTS archived (id TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS payments (order_id INTEGER PRIMARY KEY, paid_at TEXT NOT NULL);
            """)

    def connection(self):
        return closing(sqlite3.connect(self.database))

    def payment(self, order):
        with self.connection() as conn, conn:
            if order.pago:
                conn.execute("INSERT OR IGNORE INTO payments VALUES (?, ?)",
                             (order.id, datetime.now().date().isoformat()))
            else:
                conn.execute("DELETE FROM payments WHERE order_id=?", (order.id,))

    def save_student(self, fields):
        data = {k: str(v).strip() for k, v in fields.items() if k in STUDENT_KEYS}
        if not data.get("NOME_ALUNO") or not data.get("RA_ALUNO"):
            raise ValueError("Informe o nome e o RA.")
        with self.connection() as conn, conn:
            conn.execute("INSERT OR REPLACE INTO students VALUES (?, ?)", (data["RA_ALUNO"], json.dumps(data)))
        return data

    def activity(self, area, title):
        label = normalize_activity(title)
        if not label:
            raise ValueError("Informe o título da atividade.")
        with self.connection() as conn, conn:
            conn.execute("INSERT OR REPLACE INTO library VALUES (?, ?, ?)", (area, label, title.strip()))
        return {"saved": True}

    def change_draft(self, body):
        key = body["id"]
        with self.connection() as conn, conn:
            row = conn.execute("SELECT payload FROM drafts WHERE id=?", (key,)).fetchone()
            if not row:
                raise ValueError("Rascunho não encontrado.")
            action = body["action"]
            if action == "archive":
                conn.execute("INSERT OR IGNORE INTO archived VALUES (?)", (key,))
            elif action in ("restore", "delete"):
                if action == "delete":
                    if json.loads(row[0])["state"]["sf_stage"] == "done":
                        raise ValueError("Preserve o registro dos arquivos gerados.")
                    conn.execute("DELETE FROM drafts WHERE id=?", (key,))
                conn.execute("DELETE FROM archived WHERE id=?", (key,))
            else:
                raise ValueError("Ação inválida.")
        return {"saved": True}

    def info(self, ws):
        with self.connection() as conn:
            archived = {row[0] for row in conn.execute("SELECT id FROM archived")}
            students = [json.loads(row[0]) for row in conn.execute("SELECT payload FROM students")]
            companies = [ws.local.company(row[0]) for row in conn.execute("SELECT cnpj FROM companies ORDER BY empresa")]
            activities = {}
            for names in ws.areas.values():
                for area in names:
                    saved = [r[0] for r in conn.execute("SELECT title FROM library WHERE area=? ORDER BY title", (area,))]
                    activities[area] = list(dict.fromkeys(saved + list(ws.local.activity_titles(area))))
            payments = dict(conn.execute("SELECT order_id, paid_at FROM payments"))
        drafts = []
        for summary in ws.drafts.list():
            try:
                state = ws.drafts.load(summary.id)
            except ValueError:
                state = {}
            fields = state.get("sf_data", {})
            required = [f.key for f in FIELD_DEFINITIONS if f.required and f.origin != "calculado"]
            values = dict(fields, CURSO=state.get("sf_course"), AREA_ESTAGIO=state.get("sf_area"))
            title = " · ".join(fields[k] for k in ("NOME_ALUNO", "RA_ALUNO") if fields.get(k))
            drafts.append(dict(asdict(summary), title=title or "Nova demanda", stage=state.get("sf_stage"), archived=summary.id in archived,
                               course=state.get("sf_course"), ra=fields.get("RA_ALUNO"),
                               module=draft_module(state), semester=fields.get("SEMESTRE"),
                               progress=round(100 * sum(bool(values.get(k)) for k in required) / len(required))))
        return dict(students=students, companies=companies, activities=activities, drafts=drafts, payments=payments,
                    backups=self.backups(), versions=self.versions(),
                    templates=[{"name": model.name, "available": model.is_file()} for area in ("Drogaria", "Estética")
                               for _, model in ws.documents._resolve_templates(area)])

    def versions(self):
        items = []
        for folder in self.output.glob("*/*/v*"):
            if not folder.is_dir() or not folder.resolve().is_relative_to(self.output):
                continue
            files = self.files(folder.relative_to(self.output).as_posix())
            if files:
                items.append(dict(key=folder.relative_to(self.output).as_posix(),
                                  names=[f.name for f in files],
                                  updated=datetime.fromtimestamp(max(f.stat().st_mtime for f in files)).isoformat()))
        return sorted(items, key=lambda x: x["updated"], reverse=True)

    def files(self, key):
        if not re.fullmatch(r"[a-z0-9_]+/[a-z0-9_]+/v[0-9]{4,}", key):
            raise ValueError("Versão inválida.")
        folder = (self.output / key).resolve()
        if not folder.is_relative_to(self.output):
            raise ValueError("Pasta inválida.")
        return sorted(f for f in folder.glob("*.docx") if f.is_file() and not f.name.startswith("~$")
                      and f.resolve().parent == folder)

    def open_folder(self, body):
        files = self.files(body["key"])
        if not files or os.name != "nt":
            raise ValueError("Não foi possível abrir a pasta local no Windows.")
        os.startfile(files[0].parent)
        return {"opened": True}

    def backups(self):
        return sorted((p.stem for p in self.copies.glob("*.sqlite") if p.is_file() and not p.is_symlink()
                       and re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{6}", p.stem)), reverse=True)

    def backup(self):
        self.copies.mkdir(parents=True, exist_ok=True)
        key = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:6]
        path = self.copies / (key + ".tmp")
        with self.connection() as source, closing(sqlite3.connect(path)) as target:
            source.backup(target)
        path.rename(path.with_suffix(".sqlite"))
        return {"backup": key}

    def restore(self, body):
        if body.get("confirmed") is not True or body.get("key") not in self.backups():
            raise ValueError("Confirme a restauração de uma cópia local válida.")
        with closing(sqlite3.connect(self.copies / (body["key"] + ".sqlite"))) as source:
            tables = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"orders", "drafts", "students", "companies", "payments", "library", "archived", "activity_history"} <= tables or source.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("Cópia inválida.")
            safety = self.backup()
            with self.connection() as target:
                source.backup(target)
        return safety
