"""Caminhos dos recursos e dos dados persistentes do Lume."""

import os
import sys
from pathlib import Path

VERSAO = "1.3.0"
EMPACOTADO = bool(getattr(sys, "frozen", False))
# A pasta dos recursos de uma aplicação empacotada desaparece ao sair.
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))


def pasta_dados(raiz, empacotado, local):
    if not empacotado:
        return raiz / "dados"
    base = (
        Path(local)
        if local and Path(local).is_absolute()
        else Path.home() / "AppData" / "Local"
    )
    return base / "Lume" / "dados"


DATA = pasta_dados(ROOT, EMPACOTADO, os.environ.get("LOCALAPPDATA"))
FERRAMENTAS = DATA.parent / "ferramentas"
