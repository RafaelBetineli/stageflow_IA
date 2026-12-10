from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from stageflow.cli import main


class CliPlanningTests(unittest.TestCase):
    def test_cli_prepares_a_valid_calendar_and_activities_before_generation(self):
        example = Path(__file__).resolve().parents[1] / "data/mensagem_zap.example.txt"
        with tempfile.TemporaryDirectory() as temporary:
            activities = Path(temporary) / "activities.txt"
            activities.write_text("Conferência de receitas\nControle de estoque\nOrientação supervisionada", encoding="utf-8")
            with patch("stageflow.workflow.StageFlow.generate", return_value=(Path(temporary) / "documento.docx",)) as generate:
                with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    result = main(["--input", str(example), "--activities", str(activities), "--sem-ia", "--output", temporary])
            self.assertEqual(0, result)
            self.assertEqual("Módulo VI", generate.call_args.args[0]["MODULO_ESTAGIO"])
            self.assertEqual("160 horas", generate.call_args.args[0]["CARGA_HORARIA"])
            self.assertEqual(160, generate.call_args.kwargs["schedule"].total_hours)

    def test_cli_missing_activities_does_not_generate(self):
        example = Path(__file__).resolve().parents[1] / "data/mensagem_zap.example.txt"
        with patch("stageflow.workflow.StageFlow.generate") as generate, redirect_stdout(StringIO()), redirect_stderr(StringIO()) as errors:
            result = main(["--input", str(example), "--sem-ia"])
        self.assertEqual(1, result)
        generate.assert_not_called()
        self.assertIn("--activities", errors.getvalue())
