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

    def test_company_validation_only_returns_editable_fields(self):
        self.fields.update(ESTADO_EMPRESA="XX", CNPJ="12", EMPRESA="")
        keys = {i["key"] for i in self.ws.validate_fields(self.body)}
        self.assertTrue({"CNPJ", "EMPRESA", "ESTADO_EMPRESA"} <= keys)
        self.assertFalse({"DATA_INICIO_ESTAGIO", "CARGA_HORARIA"} & keys)
        self.fields["ESTADO_EMPRESA"] = "São Paulo"
        self.assertNotIn("ESTADO_EMPRESA", {i["key"] for i in self.ws.validate_fields(self.body)})

    def test_draft_shows_computed_module_even_before_generation(self):
        self.fields.update(MODULO_ESTAGIO="Texto da mensagem", SEMESTRE="8º semestre")
        saved = self.ws.save_draft(self.body)
        self.assertEqual("Módulo VI", self.ws.overview()["drafts"][0]["module"])
        self.body["plan"].update(kind="DP")
        saved = self.ws.save_draft(dict(self.body, id=saved["id"]))
        self.assertFalse(saved["plan"]["module"])
        self.assertIsNone(self.ws.overview()["drafts"][0]["module"])
        self.body["plan"].update(module="Módulo II")
        self.ws.save_draft(dict(self.body, id=saved["id"]))
        self.assertEqual("Módulo II", self.ws.overview()["drafts"][0]["module"])

    def test_backup_restore_preserves_current_state(self):
        original = self.ws.ops.backup()
        self.ws.upsert_order(dict(self.order, pago=True))
        self.ws.catalog(dict(type="student", fields=self.fields))
        self.ws.catalog(dict(type="company", fields=self.fields))
        self.ws.catalog(dict(type="activity", area="Drogaria", title="Controle"))
        with self.assertRaises(ValueError):
            self.ws.ops.restore({"key": original["backup"]})
        safety = self.ws.ops.restore(dict(key=original["backup"], confirmed=True))
        self.assertFalse(self.ws.overview()["orders"])
        self.ws.ops.restore(dict(key=safety["backup"], confirmed=True))
        meta = self.ws.overview()
        for name in ("students", "companies", "payments", "orders"):
            self.assertEqual(1, len(meta[name]))
        self.assertIn("Controle", meta["activities"]["Drogaria"])

    def test_unrelated_folders_do_not_block_startup(self):
        folder = self.ws.output / "aluno" / "farmacia" / "versoes antigas"
        folder.mkdir(parents=True)
        (folder / "extra.docx").touch()
        self.assertEqual([], self.ws.overview()["versions"])
        with self.assertRaises(ValueError):
            self.ws.ops.files("aluno/farmacia/versoes antigas")

    def test_draft_and_versions(self):
        saved = self.ws.save_draft(self.body)
        self.ws.ops.change_draft(dict(id=saved["id"], action="archive"))
        self.assertTrue(self.ws.overview()["drafts"][0]["archived"])
        self.ws.ops.change_draft(dict(id=saved["id"], action="restore"))
        for i in (1, 2):
            result = self.ws.generate(dict(self.body, id=saved["id"], confirmed=True))
            self.assertEqual(3, len(result["generated"]))
            self.assertEqual(i, len(self.ws.ops.versions()))
        with self.assertRaises(ValueError):
            self.ws.ops.files("../outside")
        with self.assertRaises(ValueError):
            self.ws.ops.change_draft(dict(id=saved["id"], action="delete"))

    def test_input_autosave_and_order_reassignment(self):
        number = self.ws.upsert_order(self.order)["id"]
        with self.assertRaisesRegex(ValueError, "aluno"):
            self.ws.save_draft(dict(stage="input", order_id=number, message="Nome aluno: Outro Aluno"))
        saved = self.ws.save_draft(dict(self.body, order_id=number))
        with self.assertRaisesRegex(ValueError, "outro aluno"):
            self.ws.upsert_order(dict(self.order, aluno="Outro"), number)
        other = self.ws.upsert_order(self.order)["id"]
        with self.assertRaisesRegex(ValueError, "outro pedido"):
            self.ws.save_draft(dict(self.body, id=saved["id"], order_id=other))

    def test_legacy_payment_has_no_invented_date(self):
        from workspace import parse_order
        info = dict(self.order, pago=True)
        number = self.ws.orders.create(parse_order(info))
        self.ws.upsert_order(dict(info, observacoes="Revisado"), number)
        self.assertNotIn(number, self.ws.overview()["payments"])
        self.ws.upsert_order(self.order, number)
        self.ws.upsert_order(info, number)
        self.assertIn(number, self.ws.overview()["payments"])

    def test_quick_changes_and_payment_correction(self):
        number = self.ws.upsert_order(dict(self.order, valor=125))["id"]
        self.ws.change_order(dict(id=number, status="em_revisao"))
        paid = self.ws.change_order(dict(id=number, pago=True))
        self.assertEqual(("em_revisao", 125, True), (paid["status"], paid["valor"], paid["pago"]))
        self.assertIn(number, self.ws.overview()["payments"])
        self.ws.change_order(dict(id=number, pago=False))
        self.assertNotIn(number, self.ws.overview()["payments"])
        for change in (dict(status="invalido"), dict(pago="true"), dict(pago=True, aluno="Outro")):
            with self.assertRaises(ValueError):
                self.ws.change_order(dict(change, id=number))
        for invalid in ("9999-01-01", "data inválida"):
            with self.assertRaises(ValueError):
                self.ws.upsert_order(dict(self.order, pago=True, paid_at=invalid), number)
        self.assertFalse(self.ws.require_order(number).pago)
        self.ws.upsert_order(dict(self.order, pago=True, paid_at="2025-10-10"), number)
        self.ws.upsert_order(dict(self.order, pago=True, paid_at="2025-11-01"), number)
        self.ws.change_order(dict(id=number, status="concluido"))
        self.assertEqual("2025-11-01", self.ws.overview()["payments"][number])

    def test_payment_rollback_on_order_write_failure(self):
        import sqlite3
        number = self.ws.upsert_order(self.order)["id"]
        with self.ws.ops.connection() as conn:
            conn.execute("""CREATE TRIGGER reject_change BEFORE UPDATE ON orders
                         BEGIN SELECT RAISE(ABORT, 'erro simulado'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.ws.change_order(dict(id=number, pago=True))
        self.assertNotIn(number, self.ws.overview()["payments"])
        self.assertFalse(self.ws.require_order(number).pago)
