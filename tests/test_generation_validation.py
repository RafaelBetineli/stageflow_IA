from dataclasses import replace
from datetime import date, time
from pathlib import Path
import unittest

from stageflow.activities import ActivityAllocator, activity_document_fields
from stageflow.extraction import RuleBasedExtractor
from stageflow.scheduling import ScheduleCalculator, schedule_fields
from stageflow.validation import FieldValidator, GenerationValidator, InputValidationError


class GenerationValidationTests(unittest.TestCase):
    def setUp(self):
        example = Path(__file__).resolve().parents[1] / "data/mensagem_zap.example.txt"
        self.data = RuleBasedExtractor().extract(example.read_text(encoding="utf-8")).fields
        self.schedule = ScheduleCalculator().calculate(requested_start=date(2026, 2, 2), total_hours=160)
        allocations = ActivityAllocator().allocate(160, (("Atividade um", 5), ("Atividade dois", 5), ("Atividade três", 5)))
        self.data.update({"MODULO_ESTAGIO": "Módulo VI", **schedule_fields(self.schedule, (0, 1, 2, 3, 4)),
                          **activity_document_fields(allocations)})

    def test_accepts_consistent_plan(self):
        GenerationValidator().validate(self.data, self.schedule)

    def test_accepts_rounded_weekly_hours_for_minute_precision_shift(self):
        schedule = ScheduleCalculator().calculate(
            requested_start=date(2026, 2, 2), total_hours=160, end_time=time(13, 52),
        )
        data = {**self.data, **schedule_fields(schedule, (0, 1, 2, 3, 4))}
        self.assertEqual("29.33 horas", data["CARGA_SEMANAL"])
        GenerationValidator().validate(data, schedule)

    def test_rejects_invalid_hour_formats(self):
        for value in ("-160 horas", "abc160xyz", "0", "NaN", "1.5.0", "0.001 horas"):
            with self.subTest(value=value), self.assertRaises(InputValidationError):
                FieldValidator().validate({**self.data, "CARGA_HORARIA": value})

    def test_rejects_missing_schedule_or_different_dates(self):
        for schedule in (None, replace(self.schedule, days=()), replace(self.schedule, days=self.schedule.days[1:])):
            with self.subTest(schedule=schedule), self.assertRaises(InputValidationError):
                GenerationValidator().validate(self.data, schedule)
        with self.assertRaisesRegex(InputValidationError, "data declarada"):
            GenerationValidator().validate({**self.data, "DATA_FIM_ESTAGIO": "30/06/2026"}, self.schedule)

    def test_rejects_inconsistent_activities_and_academics(self):
        mutations = (
            {"TITULO_ATV3": "", "CARGA_ATV3": ""},
            {"TITULO_ATV2": "ATIVIDADE UM"},
            {"CARGA_ATV1": "0 horas"},
            {"CARGA_ATV1": "10 horas"},
            {"TITULO_ATV11": "Atividade excedente", "CARGA_ATV11": "1 hora"},
            {"MODULO_ESTAGIO": "Módulo I"},
            {"CARGA_HORARIA": "150 horas"},
            {"CURSO": "Biomedicina"},
            {"SEMESTRE": "3"},
            {"CARGA_SEMANAL": "20 horas"},
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation), self.assertRaises(InputValidationError):
                GenerationValidator().validate({**self.data, **mutation}, self.schedule)

    def test_dp_does_not_require_module_to_match_current_semester(self):
        GenerationValidator().validate({**self.data, "DEPENDENCIA": "Sim", "SEMESTRE": "3"}, self.schedule)

    def test_rejects_duplicate_dates_or_incorrect_duration(self):
        for bad_day in (
            replace(self.schedule.days[1], day=self.schedule.days[0].day),
            replace(self.schedule.days[1], minutes=420),
        ):
            schedule = replace(self.schedule, days=(self.schedule.days[0], bad_day, *self.schedule.days[2:]))
            with self.assertRaises(InputValidationError):
                GenerationValidator().validate(self.data, schedule)
