from __future__ import annotations

import logging
import tempfile
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QMetaObject, Q_RETURN_ARG, QSize, Qt, QTimer, Slot
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QStackedWidget,
    QWidget,
)

from .dialogos import ask, compare, open_dir, show_history, show_hw, show_text
from .ambiente import EMPACOTADO, VERSAO
from .media import EXTENSIONS, MediaError, clock, human
from .motor import Hardware, player
from .painel import Settings
from .registo import Archive
from .tarefas import Task
from .visual import ART, MARK, ShortLabel, button, icon, label, layout, panel, svg

LOG = logging.getLogger("lume")


class VideoRow(QWidget):
    def __init__(self, src, image, host):
        super().__init__()
        self.src, self.result, self.problem = src, None, ""
        line = layout(self, gap=11, pad=(11, 9, 8, 9))
        thumb = label()
        thumb.setAlignment(Qt.AlignCenter)
        thumb.setFixedSize(87, 56)
        thumb.setStyleSheet("background:#102c3b;border-radius:6px;")
        pix = QPixmap()
        if image and pix.loadFromData(image):
            thumb.setPixmap(pix.scaled(86, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            thumb.setPixmap(icon("film", "#add4d7", 25).pixmap(25, 25))
        line.addWidget(thumb)
        details = layout(gap=3, vertical=True)
        self.title = ShortLabel(src.path.name, "name")
        self.title.setToolTip(str(src.path))
        details.addWidget(self.title)
        self.desc = ShortLabel(src.short, "small")
        details.addWidget(self.desc)
        self.state = ShortLabel("", "teal")
        details.addWidget(self.state)
        line.addLayout(details, 1)
        numbers = layout(gap=4, vertical=True)
        self.amount = label(human(src.size), "strong")
        self.amount.setAlignment(Qt.AlignRight)
        length = label(clock(src.duration), "small")
        length.setAlignment(Qt.AlignRight)
        numbers.addWidget(self.amount)
        numbers.addWidget(length)
        line.addLayout(numbers)
        self.more = button("", "info", "plain", "Consultar os detalhes do vídeo")
        self.more.clicked.connect(lambda: host.details(self))
        self.remove = button("", "remove", "plain", "Retirar da lista")
        self.remove.clicked.connect(lambda: host.remove(src.path))
        line.addWidget(self.more)
        line.addWidget(self.remove)
        self.set_status("Pronto")

    def set_status(self, text, error=False):
        self.state.setStyleSheet("color:#b3432a;" if error else "color:#067160;")
        self.state.change(text)

    def complete(self, result):
        self.result = result
        self.problem = ""
        if result.path:
            reduction = round(100 * (1 - result.size / self.src.size), 1)
            text = (
                f"{human(result.size)}   ·   {str(reduction).replace('.', ',')} % de redução"
                if reduction >= 0
                else f"{human(result.size)}   ·   Cópia maior"
            )
            self.set_status(text + "   ·   " + result.encoder)
        else:
            self.set_status("Sem redução · cópia descartada")
        self.state.setToolTip(result.note or str(result.path))


class MainWindow(QMainWindow):
    def __init__(self, data_dir):
        super().__init__()
        self.setWindowTitle(f"Lume {VERSAO}  |  Compressor de vídeo")
        self.setAcceptDrops(True)
        self.archive = Archive(data_dir)
        saved = self.archive.preferences()
        self.destination = saved.get("destination", "")
        self.rows = {}
        self.hw = Hardware(self.pedir_nv13 if EMPACOTADO else None)
        self.task = None
        self.pending_close = False
        self.preview_tmp = None
        self.players = []
        self.last_message = ""
        self.setMinimumSize(902, 560)
        area = self.screen().availableGeometry()
        self.resize(min(1150, area.width() - 36), min(800, area.height() - 48))
        base = QWidget()
        self.setCentralWidget(base)
        root = layout(base, 0, 0, True)
        mast, top = panel("mast", (24, 14, 24, 14), 12, False)
        logo = label()
        logo.setPixmap(svg(MARK, 40, 40))
        top.addWidget(logo)
        top.addWidget(label("Lume", "brand"))
        top.addSpacing(6)
        top.addWidget(label("Compressor de vídeo", "subtitle"))
        top.addStretch()
        self.equip = button("Testar GPU", "chip", "top")
        self.history = button("Histórico", "history", "top")
        self.equip.clicked.connect(lambda: self.begin(Task("detect", self.hw)))
        self.history.clicked.connect(lambda: show_history(self, self.archive))
        top.addWidget(self.equip)
        top.addWidget(self.history)
        root.addWidget(mast)
        middle = layout(gap=18, pad=(22, 19, 22, 18))
        left = layout(gap=14, vertical=True)
        queue, col = panel(pad=(18, 15, 18, 14), gap=12)
        head = layout(gap=8)
        head.addWidget(label("Vídeos", "section"))
        self.count = label("0", "num")
        head.addWidget(self.count)
        head.addStretch()
        self.clear = button("Limpar", kind="plain", hint="Retirar os vídeos da lista sem apagar ficheiros")
        self.clear.clicked.connect(self.reset_rows)
        self.folder = button("Pasta", "folder", hint="Adicionar vídeos de uma pasta e das suas subpastas")
        self.folder.clicked.connect(self.add_folder)
        self.files = button("Adicionar vídeos", "add", "dark")
        self.files.clicked.connect(self.add_files)
        for ctrl in (self.clear, self.folder, self.files):
            head.addWidget(ctrl)
        col.addLayout(head)
        self.stack = QStackedWidget()
        self.drop, empty = panel("drop", 12, 9)
        empty.addStretch()
        picture = label()
        picture.setPixmap(svg(ART, 161, 107))
        empty.addWidget(picture, 0, Qt.AlignCenter)
        empty.addWidget(label("Arraste os vídeos para aqui", "headline"), 0, Qt.AlignCenter)
        desc = label("Pode também adicionar uma pasta inteira.", "dim", True)
        desc.setAlignment(Qt.AlignCenter)
        empty.addWidget(desc)
        empty.addSpacing(4)
        empty.addWidget(
            label("MP4    ·    MOV    ·    MKV    ·    AVI    ·    WebM    ·    M4V", "small"),
            0,
            Qt.AlignCenter,
        )
        empty.addStretch()
        self.drop.setCursor(Qt.PointingHandCursor)
        self.drop.mouseReleaseEvent = self.drop_click
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setSpacing(0)
        self.list.currentItemChanged.connect(self.refresh)
        self.list.itemDoubleClicked.connect(lambda item: self.details(self.list.itemWidget(item)))
        self.stack.addWidget(self.drop)
        self.stack.addWidget(self.list)
        col.addWidget(self.stack, 1)
        self.summary = ShortLabel("Os vídeos são processados neste computador.", "dim")
        below = layout(gap=4)
        below.addWidget(self.summary, 1)
        self.play = button(
            "Reproduzir", "play", "plain", "Reproduzir a cópia ou o original se ainda não existir uma cópia"
        )
        self.play.clicked.connect(self.watch)
        below.addWidget(self.play)
        col.addLayout(below)
        left.addWidget(queue, 1)
        dst, row = panel("card", (17, 12, 16, 12), 10, False)
        folder_icon = label()
        folder_icon.setPixmap(icon("folder", "#067865", 24).pixmap(24, 24))
        row.addWidget(folder_icon)
        desc = layout(gap=4, vertical=True)
        desc.addWidget(label("Guardar em", "strong"))
        self.location = ShortLabel("", "dim")
        desc.addWidget(self.location)
        row.addLayout(desc, 1)
        self.reset = button("", "reset", "plain", "Voltar à subpasta Comprimidos junto de cada original")
        self.reset.clicked.connect(lambda: self.change_dest(""))
        self.opendir = button("", "link", "plain", "Abrir a pasta de destino do vídeo selecionado")
        self.opendir.clicked.connect(self.show_dest)
        self.browse = button("Alterar")
        self.browse.clicked.connect(self.ask_dest)
        row.addWidget(self.reset)
        row.addWidget(self.opendir)
        row.addWidget(self.browse)
        left.addWidget(dst)
        middle.addLayout(left, 1)
        self.options = Settings(saved)
        self.options.setFixedWidth(345 if area.width() > 1070 else 319)
        self.options.changed.connect(self.refresh)
        middle.addWidget(self.options)
        root.addLayout(middle, 1)
        basebar, foot = panel("base", (24, 15, 24, 16), 12, False)
        metrics = layout(gap=7, vertical=True)
        line = layout()
        self.status = ShortLabel("Pronto para começar", "strong")
        self.percentage = label("", "teal")
        line.addWidget(self.status, 1)
        line.addWidget(self.percentage)
        metrics.addLayout(line)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        metrics.addWidget(self.bar)
        foot.addLayout(metrics, 1)
        foot.addSpacing(8)
        self.preview = button("Pré-visualizar", "film", hint="Comparar um excerto com o vídeo selecionado")
        self.preview.clicked.connect(lambda: self.start(True))
        self.compress = button("Comprimir", "go", "primary")
        self.compress.clicked.connect(lambda: self.start(False))
        self.stop = button("Cancelar", "stop", "danger")
        self.stop.clicked.connect(self.cancel)
        for btn in (self.preview, self.compress, self.stop):
            btn.setMinimumSize(146, 44)
            foot.addWidget(btn)
        self.stop.hide()
        root.addWidget(basebar)
        self.shortcuts = []
        for key, action in [
            ("Ctrl+O", self.add_files),
            ("Ctrl+Shift+O", self.add_folder),
            ("Delete", self.remove_selected),
            ("Ctrl+Return", lambda: self.start(False)),
            ("Escape", self.cancel),
        ]:
            s = QShortcut(QKeySequence(key), self)
            s.activated.connect(action)
            self.shortcuts.append(s)
        self.refresh()

    def pedir_nv13(self):
        # A sondagem corre em Task. A confirmação e o diálogo pertencem à janela.
        return QMetaObject.invokeMethod(
            self, "preparar_nv13", Qt.BlockingQueuedConnection, Q_RETURN_ARG(bool)
        )

    @Slot(result=bool)
    def preparar_nv13(self):
        from .preparacao import preparar_ferramentas

        if not self.task or self.task.runner.stopped.is_set() or self.pending_close:
            return False
        return preparar_ferramentas("nvenc13", self)

    def prefs(self):
        return replace(self.options.options(), destination=self.destination)

    def save(self):
        try:
            self.archive.save(self.prefs())
        except OSError:
            LOG.exception("Não foi possível guardar as preferências")

    def selected(self):
        return self.list.itemWidget(self.list.currentItem()) if self.list.currentItem() else None

    def refresh(self, *args):
        if self.task:
            return
        n = len(self.rows)
        self.count.setText(str(n))
        self.stack.setCurrentIndex(int(n > 0))
        self.clear.setVisible(bool(n))
        self.play.setVisible(bool(n))
        self.compress.setEnabled(bool(n))
        self.preview.setEnabled(self.selected() is not None)
        self.compress.setText(f"Comprimir {n} vídeos" if n > 1 else "Comprimir")
        self.location.change(self.destination or "Subpasta «Comprimidos» junto de cada original")
        self.reset.setVisible(bool(self.destination))
        cur = self.selected()
        target_dir = (
            self.prefs().out_dir(cur.src) if cur else Path(self.destination) if self.destination else None
        )
        if cur and cur.result and cur.result.path:
            target_dir = cur.result.path.parent
        self.opendir.setVisible(bool(target_dir and target_dir.is_dir()))
        if n:
            total = sum(v.src.size for v in self.rows.values())
            duration = sum(v.src.duration for v in self.rows.values())
            txt = human(total) + " ao todo   ·   " + clock(duration)
            opt = self.prefs()
            if opt.targeted:
                txt += "   →   ≈ " + human(sum(opt.target(v.src) for v in self.rows.values()))
            elif cur:
                w, h = opt.geometry(cur.src)
                txt += f"   →   {w} × {h}  ·  MP4"
            self.summary.change(txt)
        else:
            self.summary.change("Os vídeos são processados neste computador.")
        if self.last_message:
            self.status.change(self.last_message)
        else:
            self.bar.setValue(0)
            self.percentage.setText("")
            self.status.change("Os originais ficam intactos" if n else "Pronto para começar")

    def details(self, row):
        if not row:
            return
        m = row.src
        txt = [
            str(m.path),
            "",
            m.short,
            f"Duração de {clock(m.duration)}   ·   {human(m.size)}",
            f"Débito médio de {m.size * 8 / m.duration / 1e6:.2f} Mbit/s",
            "Áudio "
            + (
                f"{m.audio.upper()} · {m.channels} " + ("canal" if m.channels == 1 else "canais")
                if m.audio
                else "ausente"
            ),
        ]
        if m.created:
            txt.append("Gravado em " + m.created)
        if m.other_tracks:
            txt.append("Há faixas adicionais. Só se incluem a primeira de vídeo e a primeira de áudio.")
        if m.dolby:
            txt.append("O ficheiro contém Dolby Vision. A cópia não mantém os metadados dinâmicos.")
        r = row.result
        if r:
            txt += [
                "",
                str(r.path or "Cópia descartada"),
                f"{human(r.size)}   ·   {r.encoder}   ·   {clock(r.seconds)}",
                r.note,
            ]
        if row.problem:
            txt += ["", row.problem]
        show_text(self, "Detalhes do vídeo", "\n".join(txt))

    def watch(self):
        row = self.selected()
        if not row:
            return
        path = row.result.path if row.result and row.result.path else row.src.path
        if path.is_file():
            self.players = [p for p in self.players if p.poll() is None]
            hdr = (
                row.src.transfer
                if row.src.hdr and (path == row.src.path or "HDR de 10 bits" in row.result.note)
                else ""
            )
            self.players.append(player(path, hdr=hdr))
        else:
            QMessageBox.warning(self, "Reprodução", "O ficheiro já não se encontra nessa pasta.")

    def show_dest(self):
        cur = self.selected()
        if cur and cur.result and cur.result.path:
            open_dir(cur.result.path.parent)
        elif cur:
            open_dir(self.prefs().out_dir(cur.src))
        elif self.destination:
            open_dir(self.destination)

    def ask_dest(self):
        dest = QFileDialog.getExistingDirectory(self, "Pasta para os vídeos comprimidos", self.destination)
        if dest:
            self.change_dest(dest)

    def change_dest(self, dest):
        self.destination = dest
        self.refresh()

    def add_files(self):
        if self.task:
            return
        patterns = " ".join("*" + e for e in sorted(EXTENSIONS))
        paths, _ = QFileDialog.getOpenFileNames(self, "Adicionar vídeos", "", f"Vídeos ({patterns})")
        self.load_paths(paths)

    def add_folder(self):
        if not self.task:
            folder = QFileDialog.getExistingDirectory(self, "Adicionar pasta e subpastas")
            if folder:
                self.load_paths([folder])

    def drop_click(self, event):
        if event.button() == Qt.LeftButton and not self.task:
            self.add_files()

    def highlight(self, yes):
        self.drop.setProperty("active", yes)
        self.drop.style().unpolish(self.drop)
        self.drop.style().polish(self.drop)
        self.drop.update()

    def dragEnterEvent(self, e):
        if not self.task and e.mimeData().hasUrls() and any(u.isLocalFile() for u in e.mimeData().urls()):
            self.highlight(True)
            e.acceptProposedAction()

    def dragLeaveEvent(self, e):
        self.highlight(False)
        e.accept()

    def dropEvent(self, e):
        self.highlight(False)
        if not self.task:
            self.load_paths([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])
            e.acceptProposedAction()

    def load_paths(self, paths):
        if paths and not self.task:
            self.begin(
                Task(
                    "load",
                    self.hw,
                    paths=paths,
                    known=set(self.rows),
                    destination=Path(self.destination).resolve() if self.destination else None,
                )
            )

    def reset_rows(self):
        if self.task:
            return
        self.rows.clear()
        self.last_message = ""
        self.list.clear()
        self.refresh()

    def remove_selected(self):
        if self.selected() and self.list.hasFocus():
            self.remove(self.selected().src.path)

    def remove(self, path):
        if not self.task and path in self.rows:
            row = self.rows.pop(path)
            self.list.takeItem(self.list.row(row.item))
            self.last_message = ""
            self.refresh()

    def start(self, preview):
        if self.task or not self.rows or (preview and not self.selected()):
            return
        opt = self.prefs()
        jobs = [self.selected().src] if preview else [row.src for row in self.rows.values()]
        problems = []
        for m in jobs:
            try:
                opt.rates(m)
            except MediaError as e:
                problems.append(f"{m.path.name}\n{e}")
        if len(problems) == len(jobs):
            show_text(self, "Reveja o objetivo", "\n\n".join(problems[:12]))
            return
        if (
            not preview
            and any(row.result and row.result.path for row in self.rows.values())
            and not ask(
                self,
                "Voltar a comprimir",
                "A lista contém vídeos já concluídos. Criar novas cópias de toda a lista?",
            )
        ):
            return
        self.save()
        self.preview_tmp = tempfile.TemporaryDirectory(prefix="lume-amostra-") if preview else None
        if not preview:
            for row in self.rows.values():
                row.result = None
                row.problem = ""
                row.set_status("Em fila")
        self.begin(
            Task(
                "process", self.hw, opts=opt, jobs=jobs, preview=self.preview_tmp.name if preview else None
            )
        )

    def busy(self, active):
        for ctrl in (
            self.files,
            self.folder,
            self.clear,
            self.equip,
            self.options,
            self.browse,
            self.reset,
            self.play,
        ):
            ctrl.setEnabled(not active)
        for row in self.rows.values():
            row.remove.setEnabled(not active)
        self.compress.setVisible(not active)
        self.preview.setVisible(not active)
        self.stop.setVisible(active)
        self.stop.setEnabled(active)
        self.stop.setText("Cancelar")

    def begin(self, task):
        if self.task:
            return
        self.task = task
        self.busy(True)
        self.last_message = ""
        self.percentage.setText("")
        self.status.change("A preparar…")
        self.bar.setRange(0, 0 if task.action == "load" else 1000)
        self.bar.setValue(0)
        task.notice.connect(self.on_event, Qt.QueuedConnection)
        task.finished.connect(self.finished, Qt.QueuedConnection)
        task.start()

    def cancel(self):
        if self.task:
            self.task.stop()
            self.stop.setText("A cancelar…")
            self.stop.setEnabled(False)

    def on_event(self, kind, value):
        if not self.task:
            return
        if kind == "load":
            self.status.change("A analisar " + value)
        elif kind == "item":
            src, image = value
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 93))
            row = VideoRow(src, image, self)
            self.rows[src.path] = row
            row.item = item
            row.remove.setEnabled(False)
            self.list.addItem(item)
            self.list.setItemWidget(item, row)
            self.count.setText(str(len(self.rows)))
            self.stack.setCurrentIndex(1)
            if self.list.currentRow() < 0:
                self.list.setCurrentItem(item)
        elif kind == "start":
            if not self.preview_tmp:
                row = self.rows[value]
                self.list.setCurrentItem(row.item)
                self.list.scrollToItem(row.item)
                row.set_status("A preparar")
        elif kind == "progress":
            path, ratio, message, pct = value
            self.status.change(message)
            self.percentage.setText(pct)
            self.bar.setValue(round(ratio * 1000))
            if path and not self.preview_tmp:
                self.rows[path].set_status(message.split("  ·  ", 1)[-1])
        elif kind == "done":
            src, result = value
            self.rows[src.path].complete(result)
            self.archive.add(src, result, self.task.kw["opts"])
        elif kind == "failed":
            path, error = value
            row = self.rows[path]
            row.problem = error
            row.set_status("Falhou · consulte os detalhes", True)
            row.state.setToolTip(error)

    def finished(self):
        task = self.task
        task.wait()
        self.task = None
        self.busy(False)
        self.bar.setRange(0, 1000)
        self.bar.setValue(0)
        self.percentage.setText("")
        if task.cancelled:
            self.last_message = "Operação cancelada. As cópias concluídas foram mantidas."
            if task.action == "process" and not self.preview_tmp:
                for row in self.rows.values():
                    if not row.result and not row.problem:
                        row.set_status("Cancelado" if row.src.path == task.current else "Por processar")
        elif task.error:
            self.last_message = "Não foi possível concluir a operação."
        elif task.action == "process" and not self.preview_tmp:
            results = [r.result for r in self.rows.values() if r.result]
            saved = sum(x.saved for x in results)
            created = sum(bool(x.path) for x in results)
            count = f"{created} de {len(self.rows)}"
            self.last_message = f"Cópias guardadas · {count}    |    " + (
                f"Redução de {human(saved)}" if saved >= 0 else f"Aumento de {human(-saved)}"
            )
            self.bar.setValue(1000 if not task.warnings else 0)
        elif task.action == "load" and task.count == 0:
            self.last_message = "Nenhum vídeo novo encontrado. Verifique o formato ou a lista."
        else:
            self.last_message = ""
        self.refresh()
        try:
            if not self.pending_close and not task.cancelled:
                if task.error:
                    show_text(self, "Ocorreu um erro", task.error)
                elif task.action == "detect":
                    chosen = show_hw(self, task.data, self.prefs().codec)
                    if chosen:
                        self.options.device.select(chosen)
                        self.save()
                elif self.preview_tmp and task.data:
                    compare(self, task.kw["jobs"][0], task.kw["opts"], task.data)
                if task.warnings:
                    show_text(
                        self,
                        "Ficheiros com problemas",
                        "\n\n".join(task.warnings[:25]),
                        f"{len(task.warnings)} ficheiro(s) não processado(s). Os originais foram mantidos.",
                    )
        finally:
            if self.preview_tmp:
                self.preview_tmp.cleanup()
                self.preview_tmp = None
            task.deleteLater()
            if self.pending_close:
                QTimer.singleShot(0, self.close)

    def closeEvent(self, event):
        if self.task:
            event.ignore()
            if ask(self, "Sair do Lume", "Cancelar a operação em curso e sair?"):
                if self.task:
                    self.pending_close = True
                    self.cancel()
                else:
                    QTimer.singleShot(0, self.close)
            return
        self.save()
        for p in self.players:
            if p.poll() is None:
                p.terminate()
        event.accept()
