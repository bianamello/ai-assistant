"""Utilidades para leitura e escrita de arquivos do projeto."""

import json
from pathlib import Path
from typing import Any


def project_root() -> Path:
    """Retorna a raiz do projeto."""
    return Path(__file__).resolve().parents[2]


def resolve_project_path(*parts: str) -> Path:
    """Resolve um caminho relativo à raiz do projeto."""
    return project_root().joinpath(*parts)


def read_json_file(path: Path, default: Any) -> Any:
    """Lê um arquivo JSON e retorna um valor padrão se ele não existir."""
    file_path = Path(path)
    if not file_path.exists():
        return default
    with file_path.open("r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def write_json_file(path: Path, data: Any) -> None:
    """Escreve um arquivo JSON garantindo a criação da pasta pai."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as file_obj:
        json.dump(data, file_obj, ensure_ascii=False, indent=2)
        file_obj.write("\n")
