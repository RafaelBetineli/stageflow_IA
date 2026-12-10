"""Interface de linha de comando para automações e uso sem navegador."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import sys

from .documents import DEFAULT_OUTPUT
from .academics import AcademicRules
from .activities import ActivityAllocator, activity_document_fields
from .scheduling import HolidayProvider, ScheduleCalculator, schedule_fields
from .validation import InputValidationError
from .workflow import StageFlow


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "mensagem_zap.txt"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Identifica dados e preenche os documentos de estágio."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument("--sem-ia", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--activities", type=Path, help="Arquivo UTF-8 com 3 a 10 títulos revisados, um por linha.")
    parser.add_argument("--start-time", default="08:00", help="Entrada no formato HH:MM.")
    parser.add_argument("--end-time", default="14:00", help="Saída no formato HH:MM.")
    parser.add_argument("--weekdays", type=int, nargs="+", default=[0, 1, 2, 3, 4], help="Dias de 0 (segunda) a 6 (domingo).")
    parser.add_argument("--exclude", action="append", default=[], help="Data sem expediente DD/MM/AAAA; pode repetir.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if not args.input.is_file():
            raise FileNotFoundError(f"Arquivo de entrada não encontrado: {args.input}")
        message = args.input.read_text(encoding="utf-8")
        workflow = StageFlow.ollama(args.model)
        analysis = workflow.analyze(message, use_ai=not args.sem_ia)
        if analysis.extraction.ai_error:
            print(f"Aviso: {analysis.extraction.ai_error}", file=sys.stderr)
        if args.activities is None:
            raise ValueError("Informe --activities com um arquivo de 3 a 10 títulos revisados, um por linha.")
        titles = tuple(line.strip() for line in args.activities.read_text(encoding="utf-8").splitlines() if line.strip())
        data = dict(analysis.extraction.fields)
        course = data.get("CURSO", "")
        if data.get("DEPENDENCIA", "").strip().casefold() in {"sim", "dp"}:
            module = AcademicRules().for_module(course, data.get("MODULO_ESTAGIO", ""))
        else:
            module = AcademicRules().regular(course, data.get("SEMESTRE", ""))
        start = datetime.strptime(data.get("DATA_INICIO_ESTAGIO", ""), "%d/%m/%Y").date()
        exclusions = HolidayProvider().for_years(range(start.year, start.year + 6), data.get("ESTADO_EMPRESA", ""))
        exclusions.update({datetime.strptime(value, "%d/%m/%Y").date(): "Exclusão manual" for value in args.exclude})
        weekdays = tuple(sorted(set(args.weekdays)))
        schedule = ScheduleCalculator().calculate(
            requested_start=start, total_hours=module.hours,
            start_time=datetime.strptime(args.start_time, "%H:%M").time(),
            end_time=datetime.strptime(args.end_time, "%H:%M").time(),
            working_weekdays=weekdays, excluded_dates=exclusions,
        )
        allocations = ActivityAllocator().allocate(module.hours, tuple((title, 5) for title in titles))
        if not 3 <= len(allocations) <= 10:
            raise ValueError("Informe de 3 a 10 atividades distintas.")
        data.update({"MODULO_ESTAGIO": module.module, **schedule_fields(schedule, weekdays), **activity_document_fields(allocations)})
        issues = workflow.validate_generation(data, schedule)
        errors = tuple(issue for issue in issues if issue.severity == "erro")
        if errors:
            raise InputValidationError(errors)
        for issue in issues:
            if issue.severity == "atencao":
                print(f"Aviso: {issue.message}", file=sys.stderr)
        print(f"Calendário calculado: {schedule.start_date:%d/%m/%Y} a {schedule.end_date:%d/%m/%Y}; {module.hours}h.")
        paths = workflow.generate(
            data,
            args.output,
            overwrite=args.overwrite,
            schedule=schedule,
        )
    except Exception as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1

    print("Documentos gerados:")
    for path in paths:
        print(f"- {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
