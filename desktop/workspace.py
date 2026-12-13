"""Domain operations used by the local desktop interface."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, time
from importlib.util import find_spec
from math import isfinite
from pathlib import Path

from operations import Operations
from stageflow.academics import AcademicRules, max_activities, min_activities
from stageflow.activities import ActivityAllocation, ActivityAllocator, activity_document_fields
from stageflow.documents import DocumentService
from stageflow.drafts import DraftRepository
from stageflow.extraction import HybridExtractor, RuleBasedExtractor
from stageflow.fields import FIELD_BY_KEY, FIELD_DEFINITIONS, GROUPS, normalize_label
from stageflow.models import AnalysisResult, ExtractionResult, FieldEvidence, ValidationIssue
from stageflow.orders import STATUSES, STATUS_LABELS, Order, OrdersRepository
from stageflow.repository import LocalRepository
from stageflow.validation import FieldValidator, GenerationValidator

AREAS = {
    "Farmácia": ("Drogaria", "Hospitalar", "Manipulação", "Controle de qualidade"),
    "Biomedicina": ("Estética",),
}
WEEKDAYS = ("Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
            "Sexta-feira", "Sábado", "Domingo")
ACADEMICS = AcademicRules()


STATES = dict(zip(
    "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(),
    "Acre|Alagoas|Amapá|Amazonas|Bahia|Ceará|Distrito Federal|Espírito Santo|Goiás|Maranhão|Mato Grosso|Mato Grosso do Sul|Minas Gerais|Pará|Paraíba|Paraná|Pernambuco|Piauí|Rio de Janeiro|Rio Grande do Norte|Rio Grande do Sul|Rondônia|Roraima|Santa Catarina|São Paulo|Sergipe|Tocantins".split("|"),
    strict=True,
))


def state_code(value):
    if not value.strip():
        return ""
    for code, name in STATES.items():
        if normalize_label(value) in (code.lower(), normalize_label(name)):
            return code
    raise ValueError("Estado da empresa inválido. Informe a UF, por exemplo SP.")


def serialize_order(order: Order) -> dict:
    return {
        **asdict(order), "dias_restantes": order.dias_restantes,
        "atrasado": order.atrasado, "status_label": order.status_label,
    }


def parse_order(body: dict) -> Order:
    aluno, curso, servico = (str(body.get(key, "")).strip() for key in ("aluno", "curso", "servico"))
    if not all((aluno, curso, servico)):
        raise ValueError("Informe o aluno, o curso e o serviço.")
    try:
        start = date.fromisoformat(body.get("data_inicio", ""))
        due = date.fromisoformat(body.get("data_entrega_prevista", ""))
    except (ValueError, TypeError) as error:
        raise ValueError("Informe datas válidas para o início e a entrega.") from error
    if due < start:
        raise ValueError("A entrega prevista deve ser igual ou posterior ao início.")
    status = body.get("status", STATUSES[0])
    if status not in STATUSES:
        raise ValueError("Selecione um status válido.")
    amount = body.get("valor")
    if amount not in ("", None):
        amount = float(amount)
        if not isfinite(amount) or amount < 0:
            raise ValueError("Informe um valor maior ou igual a zero.")
    else:
        amount = None
    return Order(None, aluno, curso, servico, start, due, status,
                 body.get("pago") is True, amount, str(body.get("observacoes", "")).strip())


def fields_from(body: dict) -> dict[str, str]:
    return {key: value.strip() for key, value in body.get("fields", {}).items()
            if key in FIELD_BY_KEY and isinstance(value, str)}


def analysis_from(payload: dict | None) -> AnalysisResult | None:
    if not payload:
        return None
    extraction = dict(payload["extraction"])
    extraction["evidence"] = {key: FieldEvidence(**item) for key, item in extraction["evidence"].items()}
    return AnalysisResult(ExtractionResult(**extraction), tuple(ValidationIssue(**i) for i in payload["issues"]))


def read_date(value: str) -> date:
    if "/" in value:
        day, month, year = value.split("/")
        return date(int(year), int(month), int(day))
    return date.fromisoformat(value)


def draft_view(state: dict) -> dict:
    course = state.get("sf_course", "Farmácia")
    return {
        "id": state["sf_draft_id"], "stage": state["sf_stage"],
        "order_id": state["sf_order_id"], "message": state.get("sf_message", ""),
        "fields": state.get("sf_data", {}),
        "analysis": asdict(state["sf_analysis"]) if state.get("sf_analysis") else None,
        "plan": {
            "course": course, "kind": state.get("sf_kind", "Regular"),
            "area": state.get("sf_area", AREAS.get(course, AREAS["Farmácia"])[0]),
            "module": state.get(f"sf_dp_module_{course.casefold()}", state.get("sf_dp_module", "")),
            "start": state.get("sf_start_date", date.today()),
            "start_time": state.get("sf_start_time_v2", time(8)),
            "end_time": state.get("sf_end_time_v2", time(14)),
            "weekdays": [WEEKDAYS.index(name) for name in state.get("sf_working_days_v2", WEEKDAYS[:5]) if name in WEEKDAYS],
            "exclusions": state.get("sf_manual_exclusions", ""),
        },
        "activities": state.get("sf_activity_text", ""),
        "manual_hours": state.get("sf_manual_activity_hours", False),
        "hours": {key.removeprefix("sf_activity_hours_"): val for key, val in state.items()
                  if key.startswith("sf_activity_hours_")},
        "generated": [Path(item).name for item in state.get("sf_generated", ()) if Path(item).is_file()],
    }


class Workspace:
    def __init__(self, database: Path, templates: Path, output: Path):
        self.orders = OrdersRepository(database)
        self.drafts = DraftRepository(database)
        self.local = LocalRepository(database)
        self.templates = templates
        self.output = output.resolve()
        self.areas = AREAS
        self.documents = DocumentService(templates)
        self.ops = Operations(database, self.output)

    def overview(self) -> dict:
        return {
            "orders": [serialize_order(order) for order in self.orders.list()],
            **self.ops.info(self),
            "states": STATES, "statuses": STATUS_LABELS, "groups": GROUPS,
            "fields": [asdict(field) for field in FIELD_DEFINITIONS],
            "courses": {
                course: {"areas": areas, "modules": [asdict(m) for m in ACADEMICS.modules_for_course(course)]}
                for course, areas in AREAS.items()
            },
            "calendar_ready": find_spec("holidays") is not None,
            "documents_ready": find_spec("docx") is not None and find_spec("lxml") is not None,
            "today": date.today(),
        }

    def upsert_order(self, body: dict, order_id: int | None = None) -> dict:
        incoming = parse_order(body)
        paid_at = None
        if incoming.pago and body.get("paid_at"):
            try:
                paid_at = date.fromisoformat(body["paid_at"])
            except (ValueError, TypeError) as error:
                raise ValueError("Informe uma data de recebimento válida.") from error
            if paid_at > date.today():
                raise ValueError("A data de recebimento não pode estar no futuro.")
        if order_id is None:
            order_id = self.orders.create(incoming, paid_at=paid_at or date.today())
        else:
            before = self.require_order(order_id)
            linked = self.drafts.for_order(order_id)
            if linked:
                fields = self.drafts.load(linked).get("sf_data", {})
                for key, value, old in (("NOME_ALUNO", incoming.aluno, before.aluno), ("CURSO", incoming.curso, before.curso)):
                    if fields.get(key) and normalize_label(value) not in {normalize_label(old), normalize_label(fields[key])}:
                        raise ValueError("Este pedido já possui documentos de outro aluno ou curso. Crie um novo pedido.")
            values = asdict(incoming)
            values.pop("id")
            self.orders.update(order_id, paid_at=paid_at, **values)
        return serialize_order(self.require_order(order_id))

    def change_order(self, body: dict) -> dict:
        order_id = int(body["id"])
        self.require_order(order_id)
        if set(body) == {"id", "status"}:
            self.orders.set_status(order_id, body["status"])
        elif set(body) == {"id", "pago"} and isinstance(body["pago"], bool):
            self.orders.set_paid(order_id, body["pago"])
        else:
            raise ValueError("Altere apenas o status ou o pagamento do pedido.")
        return serialize_order(self.require_order(order_id))

    def catalog(self, body):
        data = fields_from(body)
        if body["type"] == "student":
            return self.ops.save_student(data)
        if body["type"] == "company":
            data["ESTADO_EMPRESA"] = state_code(data.get("ESTADO_EMPRESA", ""))
            self.local.save_company(data)
            return data
        if body["type"] == "activity" and body["area"] in sum(AREAS.values(), ()):
            return self.ops.activity(body["area"], body["title"])
        raise ValueError("Cadastro inválido.")

    def validate_fields(self, body):
        data = fields_from(body)
        editable = {f.key for f in FIELD_DEFINITIONS if f.origin == "aluno" or f.group == "empresa"}
        issues = [issue for issue in FieldValidator().check(data) if issue.key in editable]
        try:
            state_code(data.get("ESTADO_EMPRESA", ""))
        except ValueError as error:
            issues.append(ValidationIssue("ESTADO_EMPRESA", str(error)))
        return [asdict(issue) for issue in issues]

    def require_order(self, order_id: int) -> Order:
        order = self.orders.get(order_id)
        if order is None:
            raise ValueError("Pedido não encontrado.")
        return order

    def check_link(self, body, fields):
        order_id = body.get("order_id")
        if order_id is None:
            return
        order = self.require_order(int(order_id))
        for key, expected, label in (("NOME_ALUNO", order.aluno, "aluno"), ("CURSO", order.curso, "curso")):
            if fields.get(key) and normalize_label(fields[key]) != normalize_label(expected):
                raise ValueError(f"O {label} informado difere do pedido #{order.id} ({expected}). Confira o pedido e a mensagem.")
        previous = self.drafts.for_order(order.id)
        if previous and fields.get("RA_ALUNO"):
            ra = self.drafts.load(previous).get("sf_data", {}).get("RA_ALUNO")
            if ra and ra != fields["RA_ALUNO"] and body.get("id") != previous:
                raise ValueError("O RA difere do rascunho vinculado ao pedido.")

    def analyze(self, body: dict) -> dict:
        message = str(body.get("message", "")).strip()
        if not message:
            raise ValueError("Cole a mensagem do aluno antes de extrair os dados.")
        extraction = HybridExtractor().extract(message, use_ai=body.get("use_ai") is True)
        if body.get("order_id") is not None:
            order = self.require_order(int(body["order_id"]))
            for key, value in {"NOME_ALUNO": order.aluno, "CURSO": order.curso}.items():
                if not extraction.fields.get(key):
                    extraction.fields[key] = value
                    extraction.evidence[key] = FieldEvidence(key, value, "Cadastro do pedido", "manual")
        self.check_link(body, extraction.fields)
        return asdict(AnalysisResult(extraction, FieldValidator().check(extraction.fields)))

    def save_draft(self, body: dict, paths: tuple[Path, ...] = ()) -> dict:
        plan = body.get("plan", {})
        course = plan.get("course", "Farmácia")
        order_id = body.get("order_id")
        existing = body.get("id") or (self.drafts.for_order(order_id) if order_id is not None else None)
        previous = self.drafts.load(existing) if existing else {}
        if existing and previous["sf_order_id"] != order_id:
            raise ValueError("Este rascunho pertence a outro pedido.")
        if order_id is not None and self.drafts.for_order(order_id) not in (None, body.get("id")):
            raise ValueError("Este pedido já tem um rascunho. Reabra o pedido.")
        if order_id and body.get("stage") == "input" and body.get("message"):
            self.check_link({"order_id": order_id}, RuleBasedExtractor().extract(body["message"]).fields)
        self.check_link(body, fields_from(body))
        weekdays = plan.get("weekdays", list(range(5)))
        state = {
            **previous,
            "sf_stage": "done" if paths else body.get("stage", "input"),
            "sf_message": body.get("message", ""), "sf_data": fields_from(body),
            "sf_analysis": analysis_from(body.get("analysis")),
            "sf_course": course, "sf_kind": plan.get("kind", "Regular"),
            "sf_area": plan.get("area", "Drogaria"),
            f"sf_dp_module_{course.casefold()}": plan.get("module", ""),
            "sf_start_date": date.fromisoformat(plan.get("start") or date.today().isoformat()),
            "sf_start_time_v2": time.fromisoformat(plan.get("start_time") or "08:00"),
            "sf_end_time_v2": time.fromisoformat(plan.get("end_time") or "14:00"),
            "sf_working_days_v2": [WEEKDAYS[index] for index in weekdays if index in range(7)],
            "sf_manual_exclusions": plan.get("exclusions", ""),
            "sf_activity_text": body.get("activities", ""),
            "sf_manual_activity_hours": bool(body.get("manual_hours")),
            "sf_order_id": order_id,
        }
        state = {k: v for k, v in state.items() if not k.startswith("sf_activity_hours_")}
        for index, value in body.get("hours", {}).items():
            if value == "":
                continue
            if str(index).isdigit() and 1 <= int(index) <= 10:
                state[f"sf_activity_hours_{index}"] = int(value)
        if paths:
            state["sf_generated"] = tuple(str(path) for path in paths)
        identifier = self.drafts.save(state, existing, order_id)
        return draft_view(self.drafts.load(identifier))

    def calculate(self, body: dict):
        try:
            from stageflow.scheduling import HolidayProvider, ScheduleCalculator, schedule_fields
        except ModuleNotFoundError as error:
            if error.name != "holidays":
                raise
            raise ValueError("Este executável precisa do pacote de feriados para calcular o calendário.") from error
        data = fields_from(body)
        plan = body["plan"]
        course, area = plan["course"], plan["area"]
        if course not in AREAS or area not in AREAS[course]:
            raise ValueError("Selecione um curso e uma área compatíveis.")
        self.check_link(body, {**data, "CURSO": course})
        is_dp = plan["kind"] == "DP"
        dependency = normalize_label(data.get("DEPENDENCIA", ""))
        if dependency and dependency not in ({"sim", "dp", "dependencia"} if is_dp else {"nao", "regular"}):
            raise ValueError("Confirme a situação de dependência e o módulo no planejamento.")
        if is_dp and not plan.get("module"):
            raise ValueError("Escolha o módulo da dependência.")
        if not all(plan.get(k) for k in ("start", "start_time", "end_time")):
            raise ValueError("Preencha a data inicial e os dois horários.")
        module = (ACADEMICS.for_module(course, plan["module"]) if is_dp
                  else ACADEMICS.regular(course, data.get("SEMESTRE", "")))
        start = date.fromisoformat(plan["start"])
        weekdays = tuple(sorted(set(plan["weekdays"])))
        provider = HolidayProvider()
        data["ESTADO_EMPRESA"] = state_code(data.get("ESTADO_EMPRESA", ""))
        exclusions = provider.for_years(range(start.year, start.year + 6), data["ESTADO_EMPRESA"])
        for line in plan.get("exclusions", "").splitlines():
            value, _, label = line.partition(" - ")
            if value.strip():
                try:
                    exclusions[read_date(value.strip())] = label.strip() or "Sem expediente"
                except ValueError as error:
                    raise ValueError(f"Data sem expediente inválida: {value}. Use DD/MM/AAAA.") from error
        schedule = ScheduleCalculator().calculate(
            requested_start=start, total_hours=module.hours,
            start_time=time.fromisoformat(plan["start_time"]),
            end_time=time.fromisoformat(plan["end_time"]),
            working_weekdays=weekdays, excluded_dates=exclusions,
        )
        role = "Biomédico" if course == "Biomedicina" else "Farmacêutico"
        data.update(schedule_fields(schedule, weekdays), CURSO=course, AREA_ESTAGIO=area,
                    MODULO_ESTAGIO=module.module, DEPENDENCIA="Sim" if is_dp else "Não",
                    CARGO_REPRESENTANTE=f"{role} responsável técnico")
        titles = tuple(dict.fromkeys(line.strip() for line in body.get("activities", "").splitlines() if line.strip()))
        minimum, maximum = min_activities(course), max_activities(course)
        activity_error = ""
        allocations = ()
        if minimum <= len(titles) <= maximum:
            allocations = ActivityAllocator().allocate(module.hours, tuple((title, 5) for title in titles))
            if body.get("manual_hours"):
                hours = body.get("hours", {})
                if any(not str(value).isdigit() for value in hours.values()):
                    raise ValueError("Informe horas inteiras para todas as atividades.")
                allocations = tuple(
                    ActivityAllocation(item.title, item.weight, int(hours.get(str(index), item.hours)))
                    for index, item in enumerate(allocations, 1)
                )
                if any(item.hours < 0 for item in allocations) or sum(item.hours for item in allocations) != module.hours:
                    activity_error = f"Distribua exatamente {module.hours} horas entre as atividades."
        else:
            activity_error = f"Informe entre {minimum} e {maximum} atividades distintas."
        data.update(activity_document_fields(allocations))
        return data, schedule, allocations, activity_error

    def plan(self, body: dict) -> dict:
        data, schedule, allocations, activity_error = self.calculate(body)
        from stageflow.scheduling import attendance_rows
        return {
            "fields": data, "schedule": attendance_rows(schedule),
            "excluded": schedule.excluded_holidays, "allocations": [asdict(a) for a in allocations],
            "issues": [asdict(issue) for issue in GenerationValidator().check(data, schedule)],
            "activity_error": activity_error,
        }

    def generate(self, body: dict) -> dict:
        if body.get("confirmed") is not True:
            raise ValueError("Confirme a revisão antes de gerar.")
        if body.get("id") and self.drafts.load(body["id"])["sf_order_id"] != body.get("order_id"):
            raise ValueError("O pedido do rascunho mudou. Abra-o novamente.")
        if body.get("order_id") and self.drafts.for_order(body["order_id"]) not in (None, body.get("id")):
            raise ValueError("Abra o rascunho deste pedido antes de gerar.")
        data, schedule, allocations, activity_error = self.calculate(body)
        if activity_error:
            raise ValueError(activity_error)
        try:
            paths = self.documents.generate(
                data, self.output, schedule=schedule, overwrite=body.get("overwrite") is True,
            )
        except ModuleNotFoundError as error:
            if error.name not in {"docx", "lxml", "lxml.etree"}:
                raise
            raise ValueError("A geração DOCX precisa da versão completa do executável.") from error
        saved = self.save_draft({**body, "fields": data}, paths)
        try:
            self.local.save_generation(data, allocations)
        except Exception as error:
            saved["notice"] = f"Arquivos gerados. O histórico não foi atualizado: {error}"
        return saved

    def download_paths(self, draft_id: str) -> tuple[Path, ...]:
        paths = (Path(path).resolve() for path in self.drafts.load(draft_id).get("sf_generated", ()))
        return tuple(path for path in paths
                     if path.is_relative_to(self.output) and path.suffix.lower() == ".docx" and path.is_file())
