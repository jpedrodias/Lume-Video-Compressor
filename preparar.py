"""Instalação local e repetível do programa. Requer apenas o Python incluído."""

import hashlib
import os
import subprocess as sp
import sys
import traceback
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = BASE / ".venv"
PY = ENV / "Scripts" / "python.exe"
MARK = ENV / "lume.instalado"
REQ = BASE / "requirements.txt"


def execute(*args):
    sp.run([str(s) for s in args], cwd=BASE, check=True)


def check_files():
    print("A verificar os componentes do pacote...", flush=True)
    for line in (BASE / "ferramentas" / "SHA256.txt").read_text(encoding="utf-8").splitlines():
        expected, file = line.split("  ", 1)
        with (BASE / file).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise RuntimeError(f"Ficheiro danificado ou modificado: {file}. Volte a extrair o ZIP.")


def main():
    if os.name != "nt" or sys.maxsize < 2**32:
        raise RuntimeError("Utilize o Iniciar.bat em Windows de 64 bits.")
    os.chdir(BASE)
    for name in (
        "PYTHONHOME",
        "PYTHONPATH",
        "PYTHONUSERBASE",
        "VIRTUAL_ENV",
        "QT_PLUGIN_PATH",
        "QT_QPA_PLATFORM_PLUGIN_PATH",
        "QT_QPA_PLATFORM",
        "QML2_IMPORT_PATH",
    ):
        os.environ.pop(name, None)
    os.environ["PIP_CONFIG_FILE"] = os.devnull
    os.environ["PIP_NO_INDEX"] = "1"
    os.environ["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    (BASE / "dados").mkdir(exist_ok=True)
    version = hashlib.sha256(
        REQ.read_bytes() + str(BASE).encode("utf-8") + sys.version.encode("utf-8")
    ).hexdigest()
    diagnostic = "--testar" in sys.argv
    fresh = not (PY.is_file() and MARK.is_file() and MARK.read_text(encoding="utf-8").strip() == version)
    if fresh or diagnostic:
        check_files()
    if fresh:
        print("A preparar o ambiente local. Na primeira abertura pode demorar um pouco.", flush=True)
        for name in ("Lib", "Scripts"):
            folder = ENV / name
            if folder.is_symlink() or folder.is_junction():
                raise RuntimeError("Escolha uma pasta local para o ambiente virtual.")
        if ENV.is_symlink() or ENV.is_junction():
            raise RuntimeError("O ambiente virtual tem de estar numa pasta local.")
        execute(sys.executable, "-I", "-B", "-m", "venv", ENV)
        execute(
            PY,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "install",
            "--no-cache-dir",
            "--no-compile",
            "--no-index",
            "--only-binary=:all:",
            "--force-reinstall",
            "-r",
            REQ,
        )
        execute(
            PY,
            "-I",
            "-B",
            "-c",
            "import sqlite3, shiboken6; from PySide6 import QtCore,QtGui,QtWidgets,QtSvg; print('Qt',QtCore.qVersion())",
        )
        MARK.write_text(version, encoding="utf-8")
    if diagnostic:
        execute(PY, "-I", "-B", BASE / "testes" / "testar.py")
    elif "--preparar" not in sys.argv:
        # Não depende de ativação, do PATH ou da associação de ficheiros .py.
        sp.Popen(
            [str(PY.with_name("pythonw.exe")), "-I", "-B", str(BASE / "lume.py")],
            cwd=BASE,
            stdin=sp.DEVNULL,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print(
            "\nNão foi possível iniciar. Extraia o ZIP completo para uma pasta curta com permissão de escrita."
        )
        sys.exit(1)
