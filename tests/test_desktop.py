import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
from launch import json_default
from workspace import Workspace


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.ws = Workspace(self.home / "db", ROOT / "templates", self.home / "output")
        self.message = (ROOT / "data/mensagem_zap.example.txt").read_text(encoding="utf8")
        self.fields = self.ws.analyze({"message": self.message})["extraction"]["fields"]
        self.body = dict(fields=self.fields, activities="Triagem\nEstoque\nConferência", stage="complete",
                         plan=dict(course="Farmácia", area="Drogaria", kind="Regular", start="2026-07-01",
                                   weekdays=list(range(5)), start_time="08:00", end_time="14:00"))
        self.order = dict(aluno="Aluno Exemplo", curso="Farmácia", servico="Plano",
                          data_inicio="2026-01-01", data_entrega_prevista="2026-03-01")

    def test_wrong_student(self):
        number = self.ws.upsert_order(self.order)["id"]
        with self.assertRaisesRegex(ValueError, "aluno"):
            self.ws.analyze(dict(order_id=number, message="Nome aluno: Outro Aluno"))
        self.fields["NOME_ALUNO"] = "Outra Pessoa"
        for action in (self.ws.save_draft, self.ws.plan, self.ws.generate):
            with self.assertRaisesRegex(ValueError, "aluno"):
                action(dict(self.body, confirmed=True, order_id=number))
        self.assertFalse(self.ws.drafts.list())

    def test_dp_and_state(self):
        self.fields.update(ESTADO_EMPRESA="São Paulo", DEPENDENCIA="Sim")
        with self.assertRaisesRegex(ValueError, "dependência"):
            self.ws.plan(self.body)
        self.body["plan"].update(kind="DP", module="Módulo I")
        preview = self.ws.plan(self.body)
        self.assertEqual("130 horas", preview["fields"]["CARGA_HORARIA"])
        self.assertEqual("SP", preview["fields"]["ESTADO_EMPRESA"])
        self.assertIn("2026-07-09", json.dumps(preview, default=json_default))
        self.fields["ESTADO_EMPRESA"] = "XX"
        with self.assertRaisesRegex(ValueError, "UF"):
            self.ws.plan(self.body)
