from datetime import date, time
from pathlib import Path
import tempfile
import unittest

from stageflow.activities import ActivityAllocation
from stageflow.drafts import DraftRepository
from stageflow.models import AnalysisResult, ExtractionResult, FieldEvidence


class DraftTests(unittest.TestCase):
    def test_round_trip_restores_review_and_pending_history_without_confirmation(self):
        data = {"NOME_ALUNO": "Aluno Exemplo", "RA_ALUNO": "123"}
        state = {"sf_stage": "complete", "sf_data": data, "sf_message": "mensagem de exemplo",
                 "sf_start_date": date(2026, 9, 8), "sf_start_time_v2": time(8),
                 "sf_analysis": AnalysisResult(ExtractionResult(fields=data, evidence={
                     "NOME_ALUNO": FieldEvidence("NOME_ALUNO", "Aluno Exemplo", "mensagem", "regra")}), ()),
                 "sf_manual_fields": {"NOME_ALUNO"}, "sf_activity_weight_1": 7,
                 "sf_confirmed": True, "sf_ollama_busy": True,
                 "sf_pending_history": (data, (ActivityAllocation("Atividade", 5, 160),))}
        with tempfile.TemporaryDirectory() as temporary:
            repo = DraftRepository(Path(temporary) / "drafts.db")
            identifier = repo.save(state)
            loaded = DraftRepository(repo.database).load(identifier)
            for key in state.keys() - {"sf_confirmed", "sf_ollama_busy"}:
                self.assertEqual(state[key], loaded[key], key)
            self.assertFalse(loaded["sf_confirmed"])
            self.assertNotIn("sf_ollama_busy", loaded)
            self.assertIsNone(loaded["sf_schedule"])
            repo.save({**state, "sf_activity_weight_1": 9}, identifier)
            self.assertEqual(1, len(repo.list()))
            self.assertEqual(9, repo.load(identifier)["sf_activity_weight_1"])

    def test_order_has_a_single_resumable_draft(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = DraftRepository(Path(temporary) / "drafts.db")
            first = repo.save({"sf_stage": "input"}, order_id=12)
            self.assertEqual(first, repo.save({"sf_stage": "input", "sf_message": "atualizado"}, order_id=12))
            self.assertEqual(first, repo.for_order(12))
            self.assertEqual(12, repo.load(first)["sf_order_id"])

    def test_missing_draft_has_actionable_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "não encontrado"):
                DraftRepository(Path(temporary) / "drafts.db").load("missing")
