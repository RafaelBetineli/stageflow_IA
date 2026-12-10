"""Rascunhos locais com serialização explícita, sem pickle ou execução de código."""
from contextlib import closing
from dataclasses import fields, is_dataclass, dataclass
from datetime import date, time, datetime
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from .activities import ActivityAllocation
from .models import AnalysisResult, ExtractionResult, FieldEvidence, ValidationIssue
from .repository import DEFAULT_DATABASE


STATE_KEYS = {
    "sf_stage", "sf_message", "sf_analysis", "sf_data", "sf_manual_fields",
    "sf_course", "sf_kind", "sf_dp_module", "sf_area", "sf_start_date",
    "sf_manual_exclusions", "sf_activity_text", "sf_manual_activity_hours",
    "sf_start_time_v2", "sf_end_time_v2", "sf_working_days_v2",
    "sf_selected_model", "sf_generated", "sf_pending_history", "sf_history_error",
    "sf_order_id", "sf_order_context",
}
STATE_PREFIXES = ("sf_activity_weight_", "sf_activity_hours_", "sf_dp_module_")
TYPES = {kind.__name__: kind for kind in (ActivityAllocation, AnalysisResult, ExtractionResult, FieldEvidence, ValidationIssue)}


def _encode(value):
    if is_dataclass(value):
        if type(value).__name__ not in TYPES:
            raise ValueError("Tipo de rascunho não suportado.")
        return {"type": type(value).__name__, "value": {field.name: _encode(getattr(value, field.name)) for field in fields(value)}}
    if isinstance(value, (date, time)):
        return {"type": "date" if isinstance(value, date) else "time", "value": value.isoformat()}
    if isinstance(value, (tuple, set)):
        return {"type": "tuple" if isinstance(value, tuple) else "set", "value": [_encode(item) for item in value]}
    if isinstance(value, list):
        return [_encode(item) for item in value]
    if isinstance(value, dict):
        return {"type": "dict", "value": {key: _encode(item) for key, item in value.items()}}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise ValueError("Valor de rascunho não suportado.")


def _decode(value):
    if isinstance(value, list):
        return [_decode(item) for item in value]
    if not isinstance(value, dict):
        return value
    kind, payload = value.get("type"), value.get("value")
    if kind == "dict":
        return {key: _decode(item) for key, item in payload.items()}
    if kind == "date":
        return date.fromisoformat(payload)
    if kind == "time":
        return time.fromisoformat(payload)
    if kind in {"tuple", "set"}:
        decoded = [_decode(item) for item in payload]
        return tuple(decoded) if kind == "tuple" else set(decoded)
    if kind in TYPES:
        return TYPES[kind](**{key: _decode(item) for key, item in payload.items()})
    raise ValueError("Tipo de rascunho não reconhecido.")


@dataclass(frozen=True)
class DraftSummary:
    id: str
    title: str
    updated_at: str
    order_id: int | None


class DraftRepository:
    def __init__(self, database: str | Path = DEFAULT_DATABASE):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS drafts (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, payload TEXT NOT NULL,
                updated_at TEXT NOT NULL, order_id INTEGER UNIQUE)""")

    def save(self, state, draft_id: str | None = None, order_id: int | None = None) -> str:
        selected = {key: _encode(state[key]) for key in state
                    if key in STATE_KEYS or key.startswith(STATE_PREFIXES)}
        payload = json.dumps({"version": 1, "state": selected}, ensure_ascii=False)
        data = state.get("sf_data", {})
        title = " · ".join(str(data.get(key, "")).strip() for key in ("NOME_ALUNO", "RA_ALUNO", "MODULO_ESTAGIO") if data.get(key)) or "Nova demanda"
        with closing(sqlite3.connect(self.database)) as connection, connection:
            existing = connection.execute("SELECT id FROM drafts WHERE order_id = ?", (order_id,)).fetchone() if order_id is not None else None
            identifier = existing[0] if existing else (draft_id or uuid4().hex)
            connection.execute("""INSERT INTO drafts (id, title, payload, updated_at, order_id) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET title=excluded.title, payload=excluded.payload,
                updated_at=excluded.updated_at, order_id=excluded.order_id""",
                (identifier, title, payload, datetime.now().isoformat(timespec="seconds"), order_id))
        return identifier

    def load(self, draft_id: str) -> dict:
        with closing(sqlite3.connect(self.database)) as connection:
            row = connection.execute("SELECT payload, order_id FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        if row is None:
            raise ValueError("Rascunho não encontrado.")
        try:
            payload = json.loads(row[0])
            if payload["version"] != 1:
                raise ValueError("Versão de rascunho não suportada.")
            state = {key: _decode(value) for key, value in payload["state"].items()
                     if key in STATE_KEYS or key.startswith(STATE_PREFIXES)}
            if state.get("sf_stage") not in {"input", "review", "complete", "done"}:
                raise ValueError("Etapa do rascunho inválida.")
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
            raise ValueError("O rascunho não está em um formato válido.") from error
        state.update(sf_draft_id=draft_id, sf_order_id=row[1], sf_confirmed=False,
                     sf_review_snapshot=None, sf_schedule=None, sf_allocations=())
        return state

    def list(self) -> tuple[DraftSummary, ...]:
        with closing(sqlite3.connect(self.database)) as connection:
            rows = connection.execute("SELECT id, title, updated_at, order_id FROM drafts ORDER BY updated_at DESC, id").fetchall()
        return tuple(DraftSummary(*row) for row in rows)

    def for_order(self, order_id: int) -> str | None:
        with closing(sqlite3.connect(self.database)) as connection:
            row = connection.execute("SELECT id FROM drafts WHERE order_id = ?", (order_id,)).fetchone()
        return row[0] if row else None
