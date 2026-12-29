import subprocess as sp
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QPlainTextEdit,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
)

from .aceleracao import GPUS
from .ambiente import VERSAO
from .media import CODECS, DEVICES, clock, human
from .motor import player
from .visual import StillCompare, button, label, layout, panel


def ask(parent, title, text):
    msg = QMessageBox(QMessageBox.Question, title, text, parent=parent)
    yes = msg.addButton("Sim", QMessageBox.YesRole)
    no = msg.addButton("Não", QMessageBox.NoRole)
    msg.setDefaultButton(no)
    msg.setEscapeButton(no)
    msg.exec()
    return msg.clickedButton() is yes


def open_dir(path):
    if path and Path(path).is_dir():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def show_text(parent, title, text, caption=""):
    d = QDialog(parent)
    d.setWindowTitle(title)
    d.resize(580, 365)
    col = layout(d, 14, 20, True)
    col.addWidget(label(title, "section"))
    if caption:
        col.addWidget(label(caption, "dim", True))
    details = QPlainTextEdit()
    details.setReadOnly(True)
    details.setPlainText(text)
    col.addWidget(details)
    close = button("Fechar")
    close.clicked.connect(d.accept)
    col.addWidget(close, 0, Qt.AlignRight)
    d.exec()


def table(rows, headings):
    widget = QTableWidget(len(rows), len(headings))
    widget.setHorizontalHeaderLabels(headings)
    widget.verticalHeader().hide()
    widget.verticalHeader().setDefaultSectionSize(38)
    widget.setEditTriggers(QAbstractItemView.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SingleSelection)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    for i, row in enumerate(rows):
        for j, field in enumerate(row):
            item = QTableWidgetItem(str(field))
            item.setToolTip(str(field))
            widget.setItem(i, j, item)
    return widget


def show_hw(parent, raw, codec):

    d = QDialog(parent)
    d.setWindowTitle("Aceleração por hardware")
    d.resize(748, min(425, parent.screen().availableGeometry().height() - 60))
    col = layout(d, 11, 20, True)
    col.addWidget(label("Codificação na placa gráfica", "section"))
    col.addWidget(
        label(
            "Teste com três fotogramas a 640 × 480 e 8 bits. Selecione uma célula para ver o resultado.",
            "dim",
            True,
        )
    )
    data = {(r.codec, r.device): r for r in raw}
    rows = [[desc, *[data[c, e].status for e in GPUS]] for c, desc in CODECS.items()]
    grid = table(rows, ["Codec", "NVIDIA · NVENC", "Intel · Quick Sync", "AMD · AMF"])
    grid.setSelectionBehavior(QAbstractItemView.SelectItems)
    grid.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    grid.setFixedHeight(158)
    for i, c in enumerate(CODECS):
        for j, device in enumerate(GPUS, 1):
            entry = data[c, device]
            item = grid.item(i, j)
            item.setTextAlignment(Qt.AlignCenter)
            item.setToolTip(entry.detail)
            item.setBackground(QColor("#eaf7f2" if entry.available else "#f5f7f8"))
            item.setForeground(QColor("#096453" if entry.available else "#526679"))
    col.addWidget(grid)
    box, note = panel("hint", 12, 6)
    title = label("", "teal")
    msg = label("", "dim", True)
    note.addWidget(title)
    note.addWidget(msg)
    col.addWidget(box)
    col.addWidget(
        label(
            "A disponibilidade pode variar com a resolução e a profundidade de cor. O CPU continua disponível.",
            "small",
            True,
        )
    )
    controls = layout()
    copy = button("Copiar diagnóstico")
    use = button("Usar gráfica", "chip", "primary")
    close = button("Fechar")
    controls.addWidget(copy)
    controls.addStretch()
    controls.addWidget(close)
    controls.addWidget(use)
    col.addLayout(controls)
    result = []

    def selected():
        c = list(CODECS)[max(0, grid.currentRow())]
        device = GPUS[max(0, grid.currentColumn() - 1)]
        return data[c, device]

    def update():
        item = selected()
        title.setText(f"{DEVICES[item.device]}    ·    {CODECS[item.codec]}")
        msg.setText(item.detail)
        use.setText("Usar " + DEVICES[item.device].split(" · ")[0])
        ok = data[codec, item.device].available
        use.setEnabled(ok)
        use.setToolTip(
            f"Aplicar esta gráfica ao codec selecionado, {CODECS[codec]}."
            if ok
            else f"Esta gráfica não passou no teste de {CODECS[codec]}, o codec selecionado na janela principal."
        )

    def apply():
        result.append(selected().device)
        d.accept()

    def copy_report():
        report = f"Lume {VERSAO} · Teste de aceleração · 640 × 480\n\n" + "\n\n".join(r.report() for r in raw)
        QApplication.clipboard().setText(report)
        copy.setText("Diagnóstico copiado")

    copy.clicked.connect(copy_report)
    close.clicked.connect(d.reject)
    use.clicked.connect(apply)
    grid.itemSelectionChanged.connect(update)
    grid.currentCellChanged.connect(update)
    index = next((i for i, dev in enumerate(GPUS, 1) if data[codec, dev].available), 1)
    grid.setCurrentCell(list(CODECS).index(codec), index)
    update()
    d.exec()
    return result[0] if result else None


def show_history(parent, archive):
    d = QDialog(parent)
    d.setWindowTitle("Histórico")
    d.resize(min(940, parent.width()), 475)
    col = layout(d, 12, 19, True)
    jobs = archive.rows()
    total = sum(row[3] - row[4] for row in jobs if row[2])
    col.addWidget(label("Histórico de compressão", "section"))
    col.addWidget(
        label(
            f"{len(jobs)} registos   ·   Diferença acumulada de {human(total)} entre originais e cópias guardadas",
            "dim",
        )
    )
    rows = [
        [
            dt[:16],
            Path(src).name,
            human(before),
            human(after) if dst else "Descartada",
            f"{(1 - after / before) * 100:.1f} %".replace(".", ",") if dst else "—",
            enc,
            clock(sec),
        ]
        for dt, src, dst, before, after, profile, mode, enc, sec, note in jobs
    ]
    grid = table(rows, ["Data", "Vídeo", "Original", "Cópia", "Redução", "Codificador", "Tempo"])
    grid.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    col.addWidget(grid)
    more = label(
        "Selecione uma linha para consultar os detalhes."
        if jobs
        else "As próximas compressões vão aparecer aqui.",
        "dim",
        True,
    )
    more.setTextInteractionFlags(Qt.TextSelectableByMouse)
    col.addWidget(more)
    row = layout()
    clear = button("Limpar histórico", kind="plain")
    folder = button("Abrir pasta", "folder")
    export = button("Exportar CSV", "export")
    done = button("Fechar")
    folder.setEnabled(False)
    export.setEnabled(bool(jobs))
    clear.setEnabled(bool(jobs))

    def select():
        i = grid.currentRow()
        if i >= 0:
            _, src, dst, _, _, prof, mode, _, _, note = jobs[i]
            more.setText(f"{prof}  ·  {mode}\n{dst or src}\n{note}".rstrip())
            folder.setEnabled(bool(dst and Path(dst).parent.is_dir()))

    def save():
        path, _ = QFileDialog.getSaveFileName(d, "Exportar relatório", "Lume_historico.csv", "CSV (*.csv)")
        if path:
            archive.export(path)

    def remove():
        if ask(d, "Limpar histórico", "Apagar os registos do histórico? Os vídeos ficam intactos."):
            archive.clear()
            d.accept()

    grid.itemSelectionChanged.connect(select)
    done.clicked.connect(d.accept)
    export.clicked.connect(save)
    clear.clicked.connect(remove)
    folder.clicked.connect(lambda: open_dir(Path(jobs[grid.currentRow()][2]).parent))
    row.addWidget(clear)
    row.addStretch()
    row.addWidget(folder)
    row.addWidget(export)
    row.addWidget(done)
    col.addLayout(row)
    d.exec()


def compare(parent, src, opt, result):
    d = QDialog(parent)
    d.setWindowTitle("Pré-visualização")
    space = parent.screen().availableGeometry()
    d.resize(min(990, int(space.width() * 0.88)), min(735, int(space.height() * 0.87)))
    col = layout(d, 10, 18, True)
    top = layout()
    top.addWidget(label("Original   ·   " + human(src.size), "strong"))
    top.addStretch()
    top.addWidget(label("Cópia estimada   ·   " + human(result.estimate), "teal"))
    col.addLayout(top)
    display = StillCompare(result.before, result.after)
    col.addWidget(display, 1)
    slider = QSlider(Qt.Horizontal)
    slider.setRange(0, 100)
    slider.setValue(50)
    slider.valueChanged.connect(display.setValue)
    display.changed = slider.setValue
    col.addWidget(slider)
    seconds = f"{result.span:g}".replace(".", ",")
    detail = f"{result.encoder}    ·    Amostra de {seconds} s    ·    Arraste o separador para comparar."
    col.addWidget(label(detail, "strong", True))
    col.addWidget(
        label(
            "O tamanho é extrapolado a partir deste excerto e pode variar ao longo do vídeo. "
            + result.note,
            "dim",
            True,
        )
    )
    row = layout()
    processes = []

    def play(original):
        hdr = src.transfer if src.hdr and (original or opt.keep_hdr(src)) else ""
        processes.append(
            player(src.path if original else result.path, result.start if original else 0, result.span, hdr)
        )

    a, b = button("Ver original", "play"), button("Ver cópia", "play")
    a.clicked.connect(lambda: play(True))
    b.clicked.connect(lambda: play(False))
    row.addWidget(a)
    row.addWidget(b)
    row.addStretch()
    close = button("Fechar", kind="primary")
    close.clicked.connect(d.accept)
    row.addWidget(close)
    col.addLayout(row)
    try:
        d.exec()
    finally:
        for proc in processes:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(2)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()
