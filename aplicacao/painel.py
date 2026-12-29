from dataclasses import asdict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QWidget,
)

from .media import CODECS, DEVICES, MODES, PRESETS, Options
from .visual import Choice, button, label, layout, panel


def field(box, caption, control):
    line = layout(gap=5, vertical=True)
    tag = label(caption, "strong")
    tag.setBuddy(control)
    line.addWidget(tag)
    line.addWidget(control)
    box.addLayout(line, 1 if box.direction() == box.Direction.LeftToRight else 0)


class Settings(QFrame):
    changed = Signal()

    def __init__(self, saved):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumWidth(316)
        self.setMaximumWidth(375)
        self.hold = True
        outer = layout(self, gap=12, pad=(17, 15, 17, 13), vertical=True)
        tabs, tabrow = panel("tabs", 3, 3, False)
        self.group = QButtonGroup(self)
        self.stack = QStackedWidget()
        self.pages = []
        for i, caption in enumerate(("Compressão", "Opções")):
            item = button(caption, kind="tab")
            item.setCheckable(True)
            self.group.addButton(item, i)
            item.setChecked(i == 0)
            tabrow.addWidget(item, 1)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            child = QWidget()
            child.setStyleSheet("QWidget#page {background:white;}")
            child.setObjectName("page")
            self.pages.append(layout(child, gap=11, pad=(1, 0, 5, 1), vertical=True))
            scroll.setWidget(child)
            self.stack.addWidget(scroll)
        self.group.idClicked.connect(self.stack.setCurrentIndex)
        outer.addWidget(tabs)
        outer.addWidget(self.stack, 1)
        main, more = self.pages
        self.profile = Choice({k: v[0] for k, v in PRESETS.items()})
        field(main, "Perfil", self.profile)
        self.hint = label("", "dim", True)
        main.addWidget(self.hint)
        self.mode = Choice(MODES)
        field(main, "Objetivo", self.mode)
        self.controls = QStackedWidget()
        a, b = QWidget(), QWidget()
        block = layout(a, gap=4, vertical=True)
        row = layout()
        self.criterion = label("", "strong")
        self.value = label("", "num")
        row.addWidget(self.criterion, 1)
        row.addWidget(self.value)
        block.addLayout(row)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimumHeight(23)
        self.slider.setCursor(Qt.PointingHandCursor)
        block.addWidget(self.slider)
        pair = layout()
        self.low, self.high = label("", "small"), label("", "small")
        pair.addWidget(self.low)
        pair.addStretch()
        pair.addWidget(self.high)
        block.addLayout(pair)
        self.controls.addWidget(a)
        self.mb = QDoubleSpinBox()
        self.mb.setRange(0.1, 1_000_000)
        self.mb.setSuffix(" MB")
        self.mb.setDecimals(1)
        self.mb.setValue(100)
        self.mb.setSingleStep(5)
        self.mb.setKeyboardTracking(False)
        field(layout(b, gap=4, vertical=True), "Tamanho por vídeo", self.mb)
        self.controls.addWidget(b)
        guide, note = panel("hint", 10, 4)
        note.addWidget(label("Análise antes de comprimir", "teal"))
        note.addWidget(
            label("Escolhe o nível que poupa mais espaço dentro da qualidade de referência.", "small", True)
        )
        self.controls.addWidget(guide)
        self.controls.setMinimumHeight(78)
        self.controls.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        main.addWidget(self.controls)
        self.codec, self.device = Choice(CODECS), Choice(DEVICES)
        field(main, "Codec de vídeo", self.codec)
        self.limit = Choice(
            {0: "Original", 2160: "Até 2160p", 1080: "Até 1080p", 720: "Até 720p", 480: "Até 480p"}
        )
        self.fps = Choice({0: "Original", **{v: f"Até {v} fps" for v in (24, 25, 30, 50, 60)}})
        row = layout(gap=10)
        field(row, "Resolução", self.limit)
        field(row, "Fotogramas/s", self.fps)
        main.addLayout(row)
        field(main, "Codificação", self.device)
        self.info = label("", "small", True)
        main.addWidget(self.info)
        main.addStretch()
        self.audio = Choice({v: f"AAC · {v} kbit/s" for v in (64, 96, 128, 160, 192, 256, 320)})
        self.hdr_mode = Choice({"auto": "Preservar em H.265 ou AV1", "sdr": "Converter sempre para SDR"})
        field(more, "Áudio", self.audio)
        more.addWidget(
            label(
                "Inclui a primeira faixa de áudio em mono ou estéreo. O valor pode baixar para cumprir o tamanho.",
                "small",
                True,
            )
        )
        field(more, "Vídeos HDR", self.hdr_mode)
        more.addWidget(
            label(
                "Em H.264, o HDR é convertido em SDR. Os dados dinâmicos Dolby Vision não são preservados.",
                "small",
                True,
            )
        )
        more.addWidget(panel("line", 0)[0])
        self.verify = QCheckBox("Verificar todo o vídeo e o áudio")
        self.skip = QCheckBox("Guardar só se a cópia for menor")
        more.addWidget(self.verify)
        more.addWidget(
            label(
                "Volta a ler a cópia do início ao fim. Os controlos de duração, orientação e faixas são sempre feitos.",
                "small",
                True,
            )
        )
        more.addWidget(self.skip)
        more.addWidget(
            label(
                "O original fica sempre intacto. A data de gravação é copiada quando disponível.",
                "small",
                True,
            )
        )
        more.addStretch()
        reset = button("Repor definições", "reset")
        reset.clicked.connect(lambda: self.load({"profile": "movel", "mode": "percent", "fps": 30}))
        more.addWidget(reset)
        self.profile.currentIndexChanged.connect(self.apply_profile)
        self.mode.currentIndexChanged.connect(self.change_mode)
        for ctrl in (self.limit, self.fps, self.codec, self.device, self.audio, self.hdr_mode):
            ctrl.currentIndexChanged.connect(self.changed_ui)
        self.mb.valueChanged.connect(self.changed_ui)
        self.slider.valueChanged.connect(self.slider_changed)
        self.skip.toggled.connect(self.changed_ui)
        self.verify.toggled.connect(self.changed_ui)
        self.load(saved or {"profile": "movel", "mode": "percent", "fps": 30})

    def load(self, saved):
        self.hold = True
        opts = {**asdict(Options()), **saved}
        for key in ("profile", "mode", "limit", "fps", "codec", "device", "audio", "hdr_mode"):
            getattr(self, key).select(opts[key])
        self.q, self.pct = opts["quality"], opts["percent"]
        self.verify.setChecked(opts["verify"])
        self.skip.setChecked(opts["skip_larger"])
        self.mb.setValue(opts["mb"])
        self.hold = False
        self.change_mode()

    def apply_profile(self):
        if self.hold:
            return
        profile = self.profile.currentData()
        if profile != "livre":
            self.hold = True
            _, codec, limit, fps, q, audio, _ = PRESETS[profile]
            self.codec.select(codec)
            self.limit.select(limit)
            self.fps.select(fps)
            self.audio.select(audio)
            self.q = q
            if profile == "movel":
                self.pct = 90
            self.mode.select({"smart": "smart", "movel": "percent"}.get(profile, "quality"))
            self.hold = False
        self.change_mode()

    def change_mode(self):
        if self.hold:
            return
        self.hold = True
        m = self.mode.currentData()
        self.controls.setCurrentIndex({"size": 1, "smart": 2}.get(m, 0))
        if m == "percent":
            self.slider.setRange(1, 99)
            self.slider.setValue(self.pct)
            self.criterion.setText("Redução pretendida")
            self.low.setText("1 %")
            self.high.setText("99 %")
        else:
            self.slider.setRange(0, 24)
            self.slider.setValue(38 - self.q)
            self.criterion.setText("Qualidade")
            self.low.setText("Menor ficheiro")
            self.high.setText("Mais detalhe")
        self.hold = False
        self.slider_changed()

    def slider_changed(self):
        if self.hold:
            return
        if self.mode.currentData() == "percent":
            self.pct = self.slider.value()
            self.value.setText(f"{self.pct} %")
        else:
            self.q = 38 - self.slider.value()
            self.value.setText(
                (
                    "Muito alta"
                    if self.q <= 18
                    else "Alta"
                    if self.q <= 22
                    else "Média"
                    if self.q <= 26
                    else "Baixa"
                    if self.q <= 31
                    else "Mínima"
                )
                + f" · {self.q}"
            )
            self.value.setToolTip(
                "O número indica o parâmetro de compressão. Valores baixos preservam mais detalhe."
            )
        self.changed_ui()

    def changed_ui(self):
        if self.hold:
            return
        opt = self.options()
        p = PRESETS[opt.profile]
        custom = (opt.codec, opt.limit, opt.fps, opt.quality, opt.audio) != p[1:6]
        adjusted = opt.profile == "movel" and (opt.mode != "percent" or opt.percent != 90)
        if adjusted or (opt.profile == "smart" and opt.mode != "smart"):
            self.hold = True
            self.profile.select("livre")
            self.hold = False
        if opt.mode == "smart":
            self.hint.setText("Compara três níveis de compressão com VMAF ou SSIM antes de criar a cópia.")
        elif opt.profile == "movel" and not adjusted and not custom:
            self.hint.setText(p[6])
        elif opt.targeted:
            self.hint.setText("O tamanho é aproximado. Uma redução muito elevada pode afetar a qualidade.")
        elif custom:
            self.hint.setText("Ajustes manuais aplicados ao perfil. A resolução nunca é aumentada.")
        else:
            self.hint.setText(p[6])
        if opt.targeted and opt.device == "cpu" and opt.codec in ("h264", "hevc"):
            text = "Para aproximar o tamanho, usa o CPU em duas passagens."
        elif opt.targeted and opt.device == "auto" and opt.codec in ("h264", "hevc"):
            text = "Dá prioridade à GPU. Para maior precisão no tamanho, escolha CPU."
        elif opt.targeted:
            text = "Uma passagem. O tamanho final pode variar mais com esta opção."
        elif opt.device == "auto":
            text = "Testa a gráfica e recorre ao CPU se necessário."
        elif opt.device != "cpu":
            text = "Se a gráfica falhar, o processo recomeça no CPU."
        else:
            text = "Usa o processador. O formato final é MP4."
        self.info.setText(text)
        self.changed.emit()

    def options(self):
        v = lambda widget: widget.currentData()
        return Options(
            v(self.profile),
            v(self.codec),
            v(self.limit),
            v(self.fps),
            self.q,
            v(self.audio),
            v(self.device),
            v(self.mode),
            self.pct,
            self.mb.value(),
            "",
            self.verify.isChecked(),
            self.skip.isChecked(),
            v(self.hdr_mode),
        )
