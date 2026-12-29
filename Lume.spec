# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller. Executável gráfico único, sem partilhar a .venv do utilizador."""

import sys
from pathlib import Path

base = Path(SPECPATH).resolve()
tools = base / "ferramentas"
analysis = Analysis(
    [str(base / "lume.py")],
    pathex=[str(base)],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "unittest"],
    noarchive=False,
)

# Mantém as DLL junto do FFmpeg. As ferramentas são processos independentes.
# Adiciona apenas recursos já verificados, sem recolher a pasta do projeto.
items = []
lines = (tools / "SHA256.txt").read_text(encoding="utf-8").splitlines()
for line in lines:
    _, name = line.split("  ", 1)
    if name.startswith(("ferramentas/ffmpeg/", "ferramentas/nvenc13/")):
        items.append(name)
items += [
    "LICENSE", "THIRD_PARTY.md", "ferramentas/python/LICENSE.txt",
    "licencas/COMPONENTES.txt", "licencas/GPL-3", "licencas/LGPL-3", "licencas/PyInstaller.txt",
]
for name in items:
    src = base / name
    if not src.is_file():
        raise FileNotFoundError(src)
    if src.suffix.lower() in {".dll", ".exe"}:
        analysis.binaries.append((name, str(src), "BINARY"))
    else:
        analysis.datas.append((name, str(src), "DATA"))

# Sem COLLECT e com os binários e dados no EXE, o resultado é um único ficheiro.
pyz = PYZ(analysis.pure)
options = {}
if sys.platform == "win32":
    options["icon"] = str(base / "Lume.ico")
    options["version"] = str(base / "versao.txt")
exe = EXE(
    pyz, analysis.scripts, analysis.binaries, analysis.datas, [],
    name="Lume", console=False, exclude_binaries=False,
    debug=False, strip=False, upx=False, runtime_tmpdir=None,
    **options,
)
