"""Diretórios de versões separados por aluno, RA, curso e módulo."""
from pathlib import Path
import re
import unicodedata


def _component(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", ascii_value.casefold()).strip("_")[:80]


def reserve_run(root: str | Path, data: dict[str, str], *, overwrite: bool = False) -> Path:
    student = _component(data["NOME_ALUNO"])
    reference = _component(data["RA_ALUNO"])
    module = _component(data["CURSO"] + " " + data["MODULO_ESTAGIO"])
    if not student or not reference or not module:
        raise ValueError("Nome, RA, curso e módulo precisam identificar a versão dos documentos.")
    parent = Path(root) / f"{student}_ra_{reference}" / module
    parent.mkdir(parents=True, exist_ok=True)
    versions = sorted((int(path.name[1:]), path) for path in parent.iterdir()
                      if path.is_dir() and re.fullmatch(r"v\d{4,}", path.name))
    if overwrite and versions:
        return versions[-1][1]
    version = versions[-1][0] + 1 if versions else 1
    while True:
        candidate = parent / f"v{version:04d}"
        try:
            candidate.mkdir()
        except FileExistsError:
            version += 1
        else:
            return candidate
