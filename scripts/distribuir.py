"""Cria os pacotes do Lume sem copiar a pasta de trabalho por inteiro."""

import argparse
import os
import re
import sys
import tempfile
from hashlib import file_digest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from aplicacao.ambiente import VERSAO
from dependencias import manifesto, sha

OUTPUT = ROOT / "dist"
SOURCE = f"Lume-{VERSAO}-GitHub.zip"
WINDOWS = f"Lume-{VERSAO}-Windows-x64.zip"
NOTICES = f"Lume-{VERSAO}-Notices.zip"
FILES = """
.gitattributes .gitignore .github/dependabot.yml .github/workflows/windows.yml
.github/ISSUE_TEMPLATE/bug.yml .github/ISSUE_TEMPLATE/feature.yml .github/PULL_REQUEST_TEMPLATE.md
AGENTS.md CHANGELOG.md CONTRIBUTING.md LICENSE README.md README.pt-PT.md SECURITY.md THIRD_PARTY.md
LEIA-ME.txt Construir_EXE.bat Iniciar.bat Obter_ferramentas.bat Testar.bat
Lume.ico Lume.spec construir.py lume.py preparar.py versao.txt requirements.txt requirements-exe.txt
aplicacao/__init__.py aplicacao/aceleracao.py aplicacao/ambiente.py aplicacao/autoteste.py
aplicacao/componentes.py aplicacao/preparacao.py
aplicacao/dialogos.py aplicacao/janela.py aplicacao/media.py aplicacao/motor.py
aplicacao/painel.py aplicacao/registo.py aplicacao/tarefas.py aplicacao/visual.py
docs/PUBLICAR.md docs/images/lume.svg docs/images/start.png docs/images/queue.png
docs/images/preview.png docs/images/result.png ferramentas/SHA256.txt
licencas/COMPONENTES.txt licencas/GPL-3 licencas/LGPL-3 licencas/PyInstaller.txt
scripts/dependencias.json scripts/dependencias.py scripts/distribuir.py
testes/testar.py testes/repositorio.py
""".split()


def version_check():
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", VERSAO):
        raise ValueError("A versão deve ter três componentes numéricos.")
    if (
        os.getenv("GITHUB_REF_TYPE") == "tag"
        and os.getenv("GITHUB_REF_NAME") != f"v{VERSAO}"
    ):
        raise ValueError(f"A etiqueta da versão deve ser v{VERSAO}.")
    info = (ROOT / "versao.txt").read_text(encoding="utf-8")
    fields = tuple(int(i) for i in VERSAO.split(".")) + (0,)
    if info.count(str(fields)) != 2 or info.count(f'"{VERSAO}.0"') != 2:
        raise ValueError("Atualize versao.txt e aplicacao/ambiente.py em conjunto.")


def paths(names):
    seen = set()
    for name in sorted(names):
        p = ROOT / name
        if (
            not p.is_file()
            or p.is_symlink()
            or p.resolve() != p
            or not p.is_relative_to(ROOT)
            or name.casefold() in seen
        ):
            raise ValueError(
                f"Ficheiro em falta, duplicado ou redirecionado. Verifique {name}."
            )
        seen.add(name.casefold())
        yield name, p


def pack(out, names, prefix="", expected=None):
    """Verifica inclusões e bytes descomprimidos antes de publicar o ZIP."""
    entries = list(paths(names))
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".lume-zip-", dir=out.parent) as temp:
        target = Path(temp) / out.name
        with ZipFile(target, "x", ZIP_DEFLATED, compresslevel=6) as z:
            for name, file in entries:
                mode = ZIP_STORED if file.suffix in {".whl", ".png"} else ZIP_DEFLATED
                z.write(file, prefix + name, compress_type=mode)
        with ZipFile(target) as z:
            if z.namelist() != [prefix + n for n, _ in entries]:
                raise ValueError("Nomes inesperados no ZIP.")
            for name, file in entries:
                digest = (expected or {}).get(name) or sha(file)
                with z.open(prefix + name) as f:
                    if file_digest(f, "sha256").hexdigest() != digest:
                        raise ValueError(f"A verificação falhou para {name}.")
        os.replace(target, out)
    print(f"{out.name}   {len(entries)} ficheiros   {out.stat().st_size:,} bytes")


def offline_package(output):
    tools = {"ferramentas/" + name: digest for name, digest in manifesto().items()}
    pack(output / WINDOWS, [*FILES, *tools], f"Lume-{VERSAO}/", tools)


def release(output):
    exe = output / "Lume.exe"
    if not exe.is_file() or exe.is_symlink():
        raise FileNotFoundError(
            "Execute Construir_EXE.bat antes de criar a distribuição."
        )
    with exe.open("rb") as f:
        if f.read(2) != b"MZ":
            raise ValueError("O executável do Windows é inválido.")
    pack(output / SOURCE, FILES)
    names = [s for s in FILES if s.startswith("licencas/")]
    names += [
        "LICENSE",
        "THIRD_PARTY.md",
        "ferramentas/python/LICENSE.txt",
        "ferramentas/ffmpeg/README.txt",
        "ferramentas/ffmpeg/LICENSE",
        "ferramentas/nvenc13/README.txt",
        "ferramentas/nvenc13/LICENSE",
        "scripts/dependencias.json",
        "requirements.txt",
        "requirements-exe.txt",
    ]
    pack(output / NOTICES, names)
    assets = [exe, output / SOURCE, output / NOTICES]
    lines = [f"{sha(asset)}  {asset.name}\n" for asset in assets]
    (output / "SHA256SUMS.txt").write_text(
        "".join(lines), encoding="ascii", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--fonte",
        action="store_true",
        help="ZIP para o repositório, sem binários externos.",
    )
    mode.add_argument(
        "--offline", action="store_true", help="ZIP autónomo para Windows."
    )
    mode.add_argument(
        "--release",
        action="store_true",
        help="ZIP de origem, avisos e somas do EXE e dos ZIP.",
    )
    args = parser.parse_args()
    version_check()
    if OUTPUT.resolve() != OUTPUT:
        raise ValueError("Utilize uma pasta dist local.")
    if args.fonte:
        pack(OUTPUT / SOURCE, FILES)
    elif args.offline:
        offline_package(OUTPUT)
    else:
        release(OUTPUT)


if __name__ == "__main__":
    main()
