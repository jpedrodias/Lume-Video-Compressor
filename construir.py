"""Cria e testa um Lume.exe autónomo. Executar pelo Construir_EXE.bat."""

import os
import shutil
import subprocess as sp
import sys
import tempfile
import traceback
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import preparar
from aplicacao.ambiente import VERSAO


def ambiente(work):
    env = os.environ.copy()
    for name in tuple(env):
        if name.upper().startswith(
            ("PYTHON", "PIP_", "PYINSTALLER_", "_PYI_", "QT_", "QML")
        ):
            env.pop(name)
    env.pop("VIRTUAL_ENV", None)
    env.update(
        PIP_CONFIG_FILE=os.devnull,
        PIP_NO_INDEX="1",
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        PYINSTALLER_CONFIG_DIR=str(work / "cache"),
    )
    return env


def run(cmd, env):
    sp.run([str(s) for s in cmd], cwd=BASE, env=env, check=True)


def testar(exe, work, env):
    # Simula a cópia do .exe para um local sem o código nem as ferramentas do projeto.
    clean = work / "ensaio"
    clean.mkdir()
    settings = env.copy()
    settings["LOCALAPPDATA"] = str(clean)
    for name in ("TMP", "TEMP"):
        settings[name] = str(clean)
    # Importação local verificada, sem rede e sem tocar no perfil real.
    from aplicacao.componentes import Pacote
    from aplicacao.motor import Runner

    tools = clean / "Lume" / "ferramentas"
    Pacote("ffmpeg", tools).instalar(BASE / "ferramentas", Runner(), lambda *_: None)
    if os.name == "nt":
        win = Path(os.environ["SystemRoot"])
        settings["PATH"] = os.pathsep.join(map(str, (win / "System32", win)))
    try:
        sp.run(
            [str(exe), "--verificar-exe"],
            cwd=clean,
            env=settings,
            timeout=300,
            check=True,
        )
    except (sp.SubprocessError, OSError):
        report = clean / "Lume" / "dados" / "arranque.log"
        if report.is_file():
            print(report.read_text(encoding="utf-8", errors="replace")[-3000:])
        raise


def publicar(work, dist, env):
    target = dist / "Lume.exe"
    candidate = work / "saida" / "Lume.exe"
    if not candidate.is_file() or list(candidate.parent.iterdir()) != [candidate]:
        raise RuntimeError("A construção não produziu um único Lume.exe.")
    testar(candidate, work, env)
    dist.mkdir(exist_ok=True)
    try:
        os.replace(candidate, target)
    except PermissionError as exc:
        raise RuntimeError(
            "Feche o Lume.exe e confirme a permissão de escrita em dist."
        ) from exc


def construir():
    if os.name != "nt" or sys.maxsize < 2**32:
        raise RuntimeError("Execute Construir_EXE.bat num PC com Windows x64.")
    print(f"Lume {VERSAO}   |   Construir um único executável para Windows x64\n")
    print("[1/5] A verificar a integridade dos componentes locais...")
    preparar.check_files()
    dist = BASE / "dist"
    if dist.is_symlink() or dist.is_junction():
        raise RuntimeError("A pasta dist tem de ser uma pasta local da aplicação.")
    if shutil.disk_usage(BASE).free < 2_000_000_000:
        print(
            "Espaço reduzido. Recomendam-se cerca de 2 GB livres para construir o executável."
        )
    target = dist / "Lume.exe"
    if target.exists():
        print(
            "A cópia anterior em dist será substituída apenas se o novo executável passar o teste."
        )
    with tempfile.TemporaryDirectory(
        prefix=".lume-build-", dir=BASE, ignore_cleanup_errors=True
    ) as folder:
        work = Path(folder)
        env = ambiente(work)
        py = work / "venv" / "Scripts" / "python.exe"
        print("[2/5] A criar um ambiente temporário independente...")
        run([sys.executable, "-I", "-B", "-m", "venv", work / "venv"], env)
        print("[3/5] A instalar Qt e PyInstaller a partir do ZIP, sem Internet...")
        run(
            [
                py,
                "-I",
                "-B",
                "-m",
                "pip",
                "--isolated",
                "--disable-pip-version-check",
                "install",
                "--no-cache-dir",
                "--no-compile",
                "--no-index",
                "--only-binary=:all:",
                "--require-hashes",
                "-r",
                BASE / "requirements.txt",
                "-r",
                BASE / "requirements-exe.txt",
            ],
            env,
        )
        print(
            "[4/5] A reunir o Lume, o Python, o Qt e os manifestos de vídeo. Pode demorar alguns minutos."
        )
        run(
            [
                py,
                "-I",
                "-B",
                "-m",
                "PyInstaller",
                "--noconfirm",
                "--clean",
                "--log-level",
                "INFO",
                "--distpath",
                work / "saida",
                "--workpath",
                work / "objetos",
                BASE / "Lume.spec",
            ],
            env,
        )
        print(
            "[5/5] A abrir a aplicação sem mostrar a janela e a testar vídeo e áudio..."
        )
        publicar(work, dist, env)
    print(
        f"\nConcluído. Aplicação verificada e guardada em\n{target}\n{target.stat().st_size / 1_000_000:.1f} MB"
    )


if __name__ == "__main__":
    try:
        construir()
    except Exception:
        traceback.print_exc()
        print(
            "\nSe o caminho for demasiado longo, extraia o pacote para uma pasta local curta."
        )
        sys.exit(1)
