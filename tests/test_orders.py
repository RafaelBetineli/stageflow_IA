from datetime import date
from pathlib import Path
import tempfile
import unittest

from stageflow.drafts import DraftRepository
from stageflow.orders import Order, OrdersRepository


class OrdersTests(unittest.TestCase):
    def test_order_can_resume_its_data_and_documents_from_shared_database(self):
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "shared.db"
            orders, drafts = OrdersRepository(database), DraftRepository(database)
            order = Order(None, "Aluno Exemplo", "Farmácia", "Relatório", date(2026, 9, 1), date(2026, 9, 10))
            identifier = orders.create(order)
            draft_id = drafts.save({"sf_stage": "done", "sf_data": {"NOME_ALUNO": order.aluno},
                                   "sf_generated": ("output/relatorio.docx",)}, order_id=identifier)
            reopened = drafts.load(drafts.for_order(identifier))
            self.assertEqual(draft_id, reopened["sf_draft_id"])
            self.assertEqual(identifier, reopened["sf_order_id"])
            self.assertEqual(("output/relatorio.docx",), reopened["sf_generated"])
            self.assertEqual("aguardando_pagamento", orders.get(identifier).status)

    def test_rejects_untrusted_ordering(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "Ordenação"):
                OrdersRepository(Path(temporary) / "orders.db").list(order_by="(SELECT 1)")
