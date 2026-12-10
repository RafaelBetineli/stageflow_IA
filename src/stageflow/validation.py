"""Validações determinísticas dos dados revisados."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
import re
from typing import TYPE_CHECKING

from .academics import AcademicRules, min_activities, max_activities
from .fields import REQUIRED_FIELDS, normalize_label
from .formatting import digits_only
from .models import ValidationIssue

if TYPE_CHECKING:
    from .scheduling import ScheduleResult


def parse_hours(value: object, *, exact_minutes: bool = True) -> Decimal:
    """Lê a carga completa, sem extrair números de textos inválidos."""
    match = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(?:h|horas?)?\s*", str(value), re.IGNORECASE)
    if match is None:
        raise ValueError("Informe uma carga numérica positiva, por exemplo: 160 horas.")
    hours = Decimal(match.group(1).replace(",", "."))
    if hours <= 0 or (exact_minutes and hours * 60 != (hours * 60).to_integral_value()):
        raise ValueError("A carga deve ser positiva e corresponder a minutos inteiros.")
    return hours


class InputValidationError(ValueError):
    def __init__(self, issues: tuple[ValidationIssue, ...]) -> None:
        self.validation_issues = issues
        self.issues = tuple(issue.message for issue in issues)
        super().__init__("Entrada inválida:\n- " + "\n- ".join(self.issues))


class FieldValidator:
    """Retorna erros bloqueantes e avisos que exigem revisão humana."""

    DATE_FIELDS = (
        "DATA_INICIO_VIGENCIA",
        "DATA_FIM_VIGENCIA",
        "DATA_INICIO_ESTAGIO",
        "DATA_FIM_ESTAGIO",
    )

    def check(self, data: dict[str, str]) -> tuple[ValidationIssue, ...]:
        issues: list[ValidationIssue] = []
        for key, label in REQUIRED_FIELDS.items():
            if not str(data.get(key, "")).strip():
                issues.append(ValidationIssue(key, f"Campo obrigatório: {label}."))

        dates: dict[str, datetime] = {}
        for key in self.DATE_FIELDS:
            value = str(data.get(key, "")).strip()
            if not value:
                continue
            try:
                dates[key] = datetime.strptime(value, "%d/%m/%Y")
            except ValueError:
                issues.append(ValidationIssue(key, f"{REQUIRED_FIELDS[key]} deve usar DD/MM/AAAA."))

        self._date_order(dates, "DATA_INICIO_ESTAGIO", "DATA_FIM_ESTAGIO", "A data final do estágio deve ser igual ou posterior à inicial.", issues)
        self._date_order(dates, "DATA_INICIO_VIGENCIA", "DATA_FIM_VIGENCIA", "A data final da vigência deve ser igual ou posterior à inicial.", issues)

        if dates.get("DATA_INICIO_VIGENCIA") and dates.get("DATA_INICIO_ESTAGIO"):
            if dates["DATA_INICIO_VIGENCIA"] > dates["DATA_INICIO_ESTAGIO"]:
                issues.append(ValidationIssue("DATA_INICIO_VIGENCIA", "A vigência do seguro começa depois do estágio.", "atencao"))
        if dates.get("DATA_FIM_VIGENCIA") and dates.get("DATA_FIM_ESTAGIO"):
            if dates["DATA_FIM_VIGENCIA"] < dates["DATA_FIM_ESTAGIO"]:
                issues.append(ValidationIssue("DATA_FIM_VIGENCIA", "A vigência do seguro termina antes do estágio.", "atencao"))

        for key, label in (("EMAIL_ALUNO", "E-mail do aluno"), ("EMAIL_RT", "E-mail do responsável técnico")):
            value = str(data.get(key, "")).strip()
            if value and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
                issues.append(ValidationIssue(key, f"{label} possui formato inválido."))

        cpf = str(data.get("CPF", "")).strip()
        if cpf and len(digits_only(cpf)) != 11:
            issues.append(ValidationIssue("CPF", "CPF deve conter 11 dígitos."))
        cnpj = str(data.get("CNPJ", "")).strip()
        if cnpj and len(digits_only(cnpj)) != 14:
            issues.append(ValidationIssue("CNPJ", "CNPJ deve conter 14 dígitos."))

        workload = str(data.get("CARGA_HORARIA", "")).strip()
        if workload:
            try:
                parse_hours(workload)
            except ValueError as error:
                issues.append(ValidationIssue("CARGA_HORARIA", f"Carga horária inválida. {error}"))

        weekly_load = str(data.get("CARGA_SEMANAL", "")).strip()
        if weekly_load:
            try:
                if parse_hours(weekly_load, exact_minutes=False) > 30:
                    raise ValueError("Limite semanal excedido.")
            except ValueError:
                issues.append(
                    ValidationIssue(
                        "CARGA_SEMANAL",
                        "Carga semanal deve ser positiva e não pode ultrapassar 30 horas.",
                    )
                )

        self._professional_context(data, issues)
        area = normalize_label(str(data.get("AREA_ESTAGIO", "")))
        valid_areas = {
            "estetica", "biomedicina estetica", "drogaria", "farmacia drogaria",
            "hospitalar", "farmacia hospitalar", "manipulacao", "farmacia manipulacao",
            "controle de qualidade", "farmacia controle de qualidade",
        }
        if area and area not in valid_areas:
            issues.append(ValidationIssue("AREA_ESTAGIO", "Área de estágio não reconhecida."))

        return tuple(issues)

    def validate(self, data: dict[str, str]) -> None:
        errors = tuple(issue for issue in self.check(data) if issue.severity == "erro")
        if errors:
            raise InputValidationError(errors)

    @staticmethod
    def _date_order(dates: dict[str, datetime], start: str, end: str, message: str, issues: list[ValidationIssue]) -> None:
        if start in dates and end in dates and dates[end] < dates[start]:
            issues.append(ValidationIssue(end, message))

    @staticmethod
    def _professional_context(data: dict[str, str], issues: list[ValidationIssue]) -> None:
        area = normalize_label(str(data.get("AREA_ESTAGIO", "")))
        council = normalize_label(str(data.get("CONSELHO_RT", "")))
        role = normalize_label(str(data.get("CARGO_REPRESENTANTE", "")))
        if area in {"estetica", "biomedicina estetica"}:
            expected_council, expected_role, context = "crbm", "biomed", "Biomedicina Estética"
        elif area in {"drogaria", "farmacia drogaria", "hospitalar", "farmacia hospitalar", "manipulacao", "farmacia manipulacao", "controle de qualidade", "farmacia controle de qualidade"}:
            expected_council, expected_role, context = "crf", "farmac", "Farmácia"
        else:
            return
        if council and not re.match(rf"^{expected_council}(?:\b|[- ])", council):
            issues.append(ValidationIssue("CONSELHO_RT", f"Conselho incompatível com {context}; esperado {expected_council.upper()}."))
        if role and expected_role not in role:
            label = "biomédico" if expected_role == "biomed" else "farmacêutico"
            issues.append(ValidationIssue("CARGO_REPRESENTANTE", f"Cargo incompatível com {context}; esperado cargo de {label}."))


class GenerationValidator:
    """Contrato único de geração para interface, CLI e chamadas diretas."""

    def check(self, data: dict[str, str], schedule: ScheduleResult | None) -> tuple[ValidationIssue, ...]:
        issues = list(FieldValidator().check(data))
        course = str(data.get("CURSO", ""))
        module = None
        try:
            module = AcademicRules().for_module(course, str(data.get("MODULO_ESTAGIO", "")))
            dependency = normalize_label(str(data.get("DEPENDENCIA", "Não")))
            if dependency not in {"sim", "nao", "", "dp"}:
                raise ValueError("Dependência deve ser Sim ou Não.")
            if dependency not in {"sim", "dp"}:
                regular = AcademicRules().regular(course, data.get("SEMESTRE", ""))
                if regular != module:
                    raise ValueError("O módulo regular não corresponde ao semestre informado.")
        except ValueError as error:
            issues.append(ValidationIssue("MODULO_ESTAGIO", str(error)))
        area = normalize_label(str(data.get("AREA_ESTAGIO", "")))
        biomedical = area in {"estetica", "biomedicina estetica"}
        if module and (biomedical != (module.course == "Biomedicina")):
            issues.append(ValidationIssue("AREA_ESTAGIO", "A área não corresponde ao curso informado."))
        try:
            total = parse_hours(data.get("CARGA_HORARIA", ""))
        except ValueError:
            total = None
        if module and total is not None and total != module.hours:
            issues.append(ValidationIssue("CARGA_HORARIA", f"O {module.module} exige {module.hours} horas."))

        titles = []
        allocated = Decimal(0)
        for position in range(1, max_activities(course) + 1):
            title = str(data.get(f"TITULO_ATV{position}", "")).strip()
            hours = str(data.get(f"CARGA_ATV{position}", "")).strip()
            if not title and not hours:
                continue
            if not title:
                issues.append(ValidationIssue(None, f"Informe o título da atividade {position}."))
            else:
                titles.append(" ".join(re.sub(r"[^a-z0-9]+", " ", normalize_label(title)).split()))
            try:
                allocated += parse_hours(hours)
            except ValueError:
                issues.append(ValidationIssue(None, f"Informe horas positivas válidas para a atividade {position}."))
        if not min_activities(course) <= len(titles) <= max_activities(course):
            issues.append(ValidationIssue(None, "Informe de 3 a 10 atividades com título e carga horária."))
        if not all(titles) or len(titles) != len(set(titles)):
            issues.append(ValidationIssue(None, "As atividades devem ter títulos válidos e distintos."))
        if any(re.fullmatch(r"(?:TITULO|CARGA)_ATV\d+", key) and
               int(re.search(r"\d+$", key).group()) not in range(1, 11) and str(value).strip()
               for key, value in data.items()):
            issues.append(ValidationIssue(None, "Os documentos suportam no máximo 10 atividades."))
        if total is not None and allocated != total:
            issues.append(ValidationIssue(None, "A soma das atividades deve ser igual à carga horária do estágio."))

        if schedule is None or not schedule.days:
            issues.append(ValidationIssue(None, "Calcule um calendário válido antes de gerar os documentos."))
            return tuple(issues)
        if total is not None and schedule.total_hours != total:
            issues.append(ValidationIssue("CARGA_HORARIA", "A carga declarada difere do calendário."))
        for key, expected in (("DATA_INICIO_ESTAGIO", schedule.start_date), ("DATA_FIM_ESTAGIO", schedule.end_date)):
            if data.get(key) != expected.strftime("%d/%m/%Y"):
                issues.append(ValidationIssue(key, "A data declarada difere do calendário."))
        if data.get("QTD_DIAS") and str(data["QTD_DIAS"]) != str(len(schedule.days)):
            issues.append(ValidationIssue("QTD_DIAS", "A quantidade de dias difere do calendário."))
        try:
            weekly_load = parse_hours(data.get("CARGA_SEMANAL", ""), exact_minutes=False)
            if weekly_load != schedule.weekly_hours.quantize(Decimal("0.01")):
                issues.append(ValidationIssue("CARGA_SEMANAL", "A carga semanal declarada difere do calendário."))
        except ValueError:
            pass  # O validador de campos já informa o erro de formato.
        days = [item.day for item in schedule.days]
        if days != sorted(set(days)):
            issues.append(ValidationIssue(None, "O calendário deve ter datas únicas em ordem crescente."))
        if schedule.weekly_hours > 30 or not 0 < schedule.standard_daily_minutes <= 360:
            issues.append(ValidationIssue(None, "Calendário excede os limites de 6h diárias ou 30h semanais."))
        excluded = {day for day, _ in schedule.excluded_holidays}
        for index, item in enumerate(schedule.days):
            duration = (datetime.combine(item.day, item.end) - datetime.combine(item.day, item.start)).total_seconds()
            if (item.minutes <= 0 or item.minutes > schedule.standard_daily_minutes
                    or duration != item.minutes * 60 or item.day in excluded
                    or item.start != schedule.days[0].start
                    or (index < len(schedule.days) - 1 and item.minutes != schedule.standard_daily_minutes)):
                issues.append(ValidationIssue(None, f"Jornada inválida no dia {item.day:%d/%m/%Y}."))
        return tuple(issues)

    def validate(self, data: dict[str, str], schedule: ScheduleResult | None) -> None:
        errors = tuple(issue for issue in self.check(data, schedule) if issue.severity == "erro")
        if errors:
            raise InputValidationError(errors)
