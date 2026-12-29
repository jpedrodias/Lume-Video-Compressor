"""Consentimento e progresso da preparação das ferramentas do Lume."""

import logging
from pathlib import Path
from urllib.error import URLError

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QDialog, QFileDialog, QProgressBar

from .componentes import Pacote
from .media import Cancelled, MediaError, human
from .motor import Runner
from .visual import MARK, button, icon, label, layout, panel, svg


class Instalacao(QThread):
    progresso = Signal(str, int)

    def __init__(self, pacote, origem):
        super().__init__()
        self.pacote = pacote
        self.origem = origem
        self.runner = Runner()
        self.erro = ""
        self.cancelada = False

    def run(self):
        try:
            self.pacote.instalar(self.origem, self.runner, self.progresso.emit)
        except Cancelled:
            self.cancelada = True
        except (URLError, TimeoutError, ConnectionError):
            self.erro = (
                "Não foi possível concluir a transferência. Verifique a ligação à Internet "
                "e tente novamente ou escolha uma pasta local."
            )
        except Exception as erro:
            logging.getLogger("lume").exception("Falha na preparação das ferramentas")
            self.erro = str(erro) or "Não foi possível instalar as ferramentas."


class Preparacao(QDialog):
    def __init__(self, pacote, parent=None):
        super().__init__(parent)
        self.pacote = pacote
        self.tarefa = None
        opcional = pacote.grupo == "nvenc13"
        self.setWindowTitle("Lume · Ferramentas de vídeo")
        self.setFixedWidth(546)
        root = layout(self, gap=0, vertical=True)
        mast, linha = panel("mast", (24, 17, 24, 17), 12, False)
        marca = label()
        marca.setPixmap(svg(MARK, 34, 34))
        linha.addWidget(marca)
        linha.addWidget(label("Lume", "brand"))
        linha.addStretch()
        linha.addWidget(label("Ferramentas de vídeo", "subtitle"))
        root.addWidget(mast)
        corpo = layout(gap=14, pad=(24, 22, 24, 20), vertical=True)
        root.addLayout(corpo)
        corpo.addWidget(label("Compatibilidade NVIDIA" if opcional else "Preparar o Lume", "headline"))
        self.descricao = label("", wrap=True)
        corpo.addWidget(self.descricao)
        cartao, detalhes = panel(pad=16, gap=8)
        linha = layout()
        simbolo = label()
        simbolo.setPixmap(icon("chip" if opcional else "film", "#067865", 21).pixmap(21, 21))
        linha.addWidget(simbolo)
        nome = "FFmpeg 8.1.1 · NVENC 13.0" if opcional else "FFmpeg 9.1 · FFprobe e FFplay"
        linha.addWidget(label(nome, "strong"))
        linha.addStretch()
        linha.addWidget(label(human(pacote.total), "num"))
        detalhes.addLayout(linha)
        detalhes.addWidget(label("GitHub · GyanD e 7-Zip (extrator temporário 7zr)", "small", True))
        self.estado = label("O Lume verifica a integridade dos ficheiros (SHA-256).", "teal", True)
        detalhes.addWidget(self.estado)
        self.barra = QProgressBar()
        self.barra.setRange(0, pacote.total)
        self.barra.setTextVisible(False)
        self.barra.hide()
        detalhes.addWidget(self.barra)
        corpo.addWidget(cartao)
        corpo.addWidget(label(
            "Os vídeos ficam no computador. Após a instalação, pode usar o Lume sem Internet.",
            "dim", True,
        ))
        self.erro = label("", "error", True)
        self.erro.hide()
        corpo.addWidget(self.erro)
        acoes = layout(gap=8)
        self.importar = button("Usar pasta", "folder", "plain", "Importar uma pasta já extraída, sem Internet")
        self.importar.clicked.connect(self.escolher)
        self.cancelar = button("Continuar sem NVENC" if opcional else "Cancelar")
        self.cancelar.clicked.connect(self.reject)
        self.obter = button("Descarregar e instalar", kind="primary")
        self.obter.clicked.connect(lambda: self.iniciar(None))
        acoes.addWidget(self.importar)
        acoes.addStretch()
        acoes.addWidget(self.cancelar)
        acoes.addWidget(self.obter)
        corpo.addLayout(acoes)
        self.cancelar.setFocus()

    def verificar(self):
        try:
            faltam = self.pacote.pendentes()
        except (OSError, RuntimeError, MediaError) as erro:
            self.erro.setText(str(erro))
            self.erro.show()
            faltam = []
        else:
            if not faltam:
                return True
            self.estado.setToolTip("\n".join(faltam))
        if self.pacote.grupo == "nvenc13":
            texto = (
                "O controlador NVIDIA precisa de uma versão de compatibilidade. "
                "Quer descarregá-la? Pode continuar com outro codificador."
            )
        elif len(faltam) == len(self.pacote.ficheiros):
            texto = (
                "Faltam as ferramentas para ler, reproduzir e comprimir vídeos. "
                "Quer descarregá-las e instalá-las neste computador?"
            )
        else:
            texto = (
                "Há ficheiros em falta ou danificados. Quer descarregar o pacote "
                "para reparar as ferramentas de vídeo?"
            )
        self.descricao.setText(texto)
        return self.exec() == QDialog.Accepted

    def escolher(self):
        pasta = QFileDialog.getExistingDirectory(self, "Escolha a pasta do FFmpeg já extraída")
        if pasta:
            self.iniciar(Path(pasta))

    def iniciar(self, origem):
        if self.tarefa:
            return
        self.erro.hide()
        self.barra.setValue(0)
        self.barra.show()
        self.estado.setText("A preparar…")
        self.obter.hide()
        self.importar.hide()
        self.cancelar.setText("Cancelar")
        self.tarefa = Instalacao(self.pacote, origem)
        self.tarefa.progresso.connect(self.atualizar)
        self.tarefa.finished.connect(self.terminar)
        self.tarefa.start()

    def atualizar(self, texto, valor):
        self.barra.setValue(valor)
        if self.tarefa and not self.tarefa.runner.stopped.is_set():
            if valor < self.pacote.total:
                texto += f"  ·  {valor * 100 // self.pacote.total} %"
            self.estado.setText(texto)

    def terminar(self):
        tarefa = self.tarefa
        tarefa.wait()
        self.tarefa = None
        tarefa.deleteLater()
        if tarefa.cancelada:
            self.reject()
        elif tarefa.erro:
            self.estado.setText("A instalação não foi concluída.")
            self.erro.setText(tarefa.erro)
            self.erro.show()
            self.barra.hide()
            self.importar.show()
            self.obter.setText("Tentar novamente" if tarefa.origem is None else "Descarregar e instalar")
            self.obter.show()
            self.cancelar.setEnabled(True)
            if self.pacote.grupo == "nvenc13":
                self.cancelar.setText("Continuar sem NVENC")
            self.adjustSize()
        else:
            self.accept()

    def reject(self):
        if self.tarefa:
            self.tarefa.runner.cancel()
            self.estado.setText("A cancelar…")
            self.cancelar.setEnabled(False)
            return
        super().reject()

    def closeEvent(self, evento):
        if self.tarefa:
            self.reject()
            evento.ignore()
        else:
            super().closeEvent(evento)


def preparar_ferramentas(grupo="ffmpeg", parent=None):
    dialogo = Preparacao(Pacote(grupo), parent)
    try:
        return dialogo.verificar()
    finally:
        dialogo.deleteLater()
