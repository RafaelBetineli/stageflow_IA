from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from stageflow.runs import reserve_run


class RunVersionTests(unittest.TestCase):
    def test_preserves_versions_and_separates_students_and_modules(self):
        data = {"NOME_ALUNO": "Aluno Exemplo", "RA_ALUNO": "123", "CURSO": "Farmácia", "MODULO_ESTAGIO": "Módulo I"}
        with tempfile.TemporaryDirectory() as temporary:
            first = reserve_run(temporary, data)
            (first / "manual.docx").write_bytes(b"edicao manual")
            second = reserve_run(temporary, data)
            self.assertEqual("v0001", first.name)
            self.assertEqual("v0002", second.name)
            self.assertEqual(b"edicao manual", (first / "manual.docx").read_bytes())
            self.assertEqual(second, reserve_run(temporary, data, overwrite=True))
            other = reserve_run(temporary, {**data, "RA_ALUNO": "456"})
            self.assertNotEqual(first.parent, other.parent)
            next_module = reserve_run(temporary, {**data, "MODULO_ESTAGIO": "Módulo II"})
            self.assertNotEqual(first.parent, next_module.parent)

    def test_concurrent_reservations_never_share_a_directory(self):
        data = {"NOME_ALUNO": "Aluno", "RA_ALUNO": "123", "CURSO": "Farmácia", "MODULO_ESTAGIO": "Módulo I"}
        with tempfile.TemporaryDirectory() as temporary, ThreadPoolExecutor(max_workers=4) as executor:
            paths = tuple(executor.map(lambda _: reserve_run(temporary, data), range(8)))
            self.assertEqual(8, len(set(paths)))
            self.assertTrue(all(path.is_relative_to(Path(temporary)) for path in paths))
