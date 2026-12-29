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

# Os programas de vídeo são instalados pelo utilizador, fora do executável.
items = [
    "ferramentas/SHA256.txt", "scripts/dependencias.json",
    "LICENSE", "THIRD_PARTY.md", "ferramentas/python/LICENSE.txt",
    "licencas/COMPONENTES.txt", "licencas/GPL-3", "licencas/LGPL-3", "licencas/PyInstaller.txt",
]
for name in items:
    src = base / name
    if not src.is_file():
        raise FileNotFoundError(src)
    analysis.datas.append((name, str(src), "DATA"))

proibidos = {
    Path(line.split("  ", 1)[1]).name.lower()
    for line in (tools / "SHA256.txt").read_text(encoding="utf-8").splitlines()
    if "  ferramentas/ffmpeg/" in line and line.lower().endswith((".exe", ".dll"))
}
for name, src, kind in analysis.binaries + analysis.datas:
    if Path(name).name.lower() in proibidos | {"7zr.exe"}:
        raise RuntimeError(f"Ferramenta de vídeo indevida no executável: {name}")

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
