"""Teste curto do programa empacotado, sem carregar dados pessoais nem usar a GPU."""

import tempfile
from pathlib import Path

from .aceleracao import Hardware, NV13
from .ambiente import EMPACOTADO, ROOT
from .media import Options, tool
from .motor import Processor, Runner, probe


def verificar():
    from PySide6.QtWidgets import QApplication

    from .janela import MainWindow
    from .visual import configure

    app = QApplication.instance() or QApplication(["Lume"])
    configure(app)
    with tempfile.TemporaryDirectory(prefix="teste-lume-") as folder:
        root = Path(folder)
        window = MainWindow(root / "dados")
        window.ensurePolished()
        window.close()
        if not (root / "dados" / "historico.sqlite").is_file():
            raise RuntimeError("Não foi possível iniciar o histórico local.")
        runner = Runner()
        programas = [tool("ffmpeg"), tool("ffprobe"), tool("ffplay")]
        if EMPACOTADO:
            from .componentes import Pacote

            if any((ROOT / "ferramentas" / g).exists() for g in ("ffmpeg", "nvenc13")):
                raise RuntimeError("O executável contém ferramentas de vídeo.")
            if Pacote("ffmpeg").pendentes():
                raise RuntimeError("Instalação local incompleta. Abra o Lume para a preparar.")
        else:
            programas.append(NV13)
        for exe in programas:
            raw, _ = runner.run([exe, "-version"], timeout=45, capture=True)
            if Path(exe).stem.encode().lower() not in raw.lower():
                raise RuntimeError(f"Falhou a verificação de {exe}.")
        src = root / "Gravação de teste & som.mp4"
        runner.run(
            [
                tool("ffmpeg"),
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=320x180:r=25:duration=1",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=48000:duration=1",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "12",
                "-c:a",
                "aac",
                src,
            ],
            timeout=60,
        )
        result = Processor(Hardware(), runner).process(
            probe(src, runner), Options(device="cpu", skip_larger=False, verify=True)
        )
        if not result.path or not result.path.is_file() or result.encoder != "libx264":
            raise RuntimeError("O ensaio de compressão com áudio falhou.")
