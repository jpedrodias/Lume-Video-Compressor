"""Entrada da aplicação gráfica em português."""

import logging
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

BASE = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(BASE))

from aplicacao.ambiente import DATA, EMPACOTADO, VERSAO


def launch():
    DATA.mkdir(exist_ok=True, parents=True)
    log = logging.getLogger("lume")
    log.setLevel(logging.INFO)
    f = RotatingFileHandler(
        DATA / "lume.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8"
    )
    f.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(f)
    from aplicacao.janela import MainWindow
    from aplicacao.visual import configure
    from PySide6.QtWidgets import QApplication, QMessageBox

    app = QApplication(sys.argv)
    configure(app)

    def report(kind, err, tb):
        log.error("Erro de interface", exc_info=(kind, err, tb))
        QMessageBox.warning(
            None,
            "Lume",
            f"Ocorreu um erro. Consulte {DATA / 'lume.log'}.\n\n" + str(err)[:550],
        )

    sys.excepthook = report
    log.info("Arranque do Lume %s", VERSAO)
    if EMPACOTADO:
        from aplicacao.preparacao import preparar_ferramentas

        if not preparar_ferramentas():
            return 0
    window = MainWindow(DATA)
    window.show()
    return app.exec()


def main():
    test = sys.argv[1:] == ["--verificar-exe"]
    try:
        if test:
            from aplicacao.autoteste import verificar

            verificar()
            return 0
        return launch()
    except Exception:
        msg = traceback.format_exc()
        try:
            DATA.mkdir(parents=True, exist_ok=True)
            (DATA / "arranque.log").write_text(msg, encoding="utf-8")
        except OSError:
            pass
        if sys.stderr is not None:
            print(msg, file=sys.stderr)
        if sys.platform == "win32" and not test:
            import ctypes

            ctypes.windll.user32.MessageBoxW(
                None,
                f"Erro no arranque. Consulte {DATA / 'arranque.log'}.\n\n" + msg[-750:],
                "Lume",
                16,
            )
        return 1


if __name__ == "__main__":
    sys.exit(main())
