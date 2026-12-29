"""Elementos visuais da aplicação, desenhados localmente em Qt."""

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

ICON = {
    "add": '<path d="M12 5v14M5 12h14"/>',
    "folder": '<path d="M2 7V5a1 1 0 0 1 1-1h6l2 3h10a1 1 0 0 1 1 1v11H2zM2 10h20"/>',
    "history": '<path d="M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l3 2"/>',
    "chip": '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3M9 9h6v6H9z"/>',
    "remove": '<path d="M6 6l12 12M6 18L18 6"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.4"/>',
    "play": '<path d="M7 4l12 8-12 8z"/>',
    "stop": '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    "export": '<path d="M5 16v4h14v-4M12 3v12m-5-5 5 5 5-5"/>',
    "film": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M10 9l5 3-5 3z"/>',
    "link": '<path d="M14 4h6v6M20 4 9 15M10 5H4v15h15v-6"/>',
    "go": '<path d="M3 12h17M14 5l7 7-7 7"/>',
    "reset": '<path d="M4 10a8 8 0 1 1 2 8M4 4v6h6"/>',
    "check": '<path d="m4 12 5 5L20 6"/>',
    "stats": '<path d="M4 20V10M12 20V4m8 16v-7"/>',
}
MARK = """<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">
<rect x="1" y="1" width="46" height="46" rx="14" fill="#66e3c2"/>
<path d="M12 13 29 24 12 35Z" fill="#102c3b"/><path d="m27 14 9 10-9 10" fill="none"
stroke="#0c735e" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>"""

ART = """<svg xmlns="http://www.w3.org/2000/svg" width="172" height="114" viewBox="0 0 172 114">
<ellipse cx="85" cy="99" rx="62" ry="6" fill="#e1eeec"/>
<g transform="rotate(-10 68 52)"><rect x="30" y="16" width="94" height="68" rx="10" fill="#c8e5e3"/>
<rect x="37" y="23" width="80" height="54" rx="6" fill="#f3fbfa"/></g>
<rect x="45" y="26" width="97" height="68" rx="10" fill="#183c4d"/>
<rect x="51" y="32" width="85" height="56" rx="5" fill="#8fe0cc"/>
<circle cx="117" cy="47" r="8" fill="#ffe1a0"/>
<path d="m51 73 18-21 25 25 11-11 12 3 19-17v31a5 5 0 0 1-5 5H56a5 5 0 0 1-5-5Z" fill="#199982"/>
<path d="M51 79 72 69l14 7 24-19 26 18v8a5 5 0 0 1-5 5H56a5 5 0 0 1-5-5Z" fill="#0b736a"/>
<circle cx="91" cy="60" r="18" fill="white"/><path d="M86 51.5 100 60l-14 8.5Z" fill="#153e4c"/>
<path d="M17 57h11m-5.5-5.5v11m123-49h9m-4.5-4.5v9" stroke="#27ad97" stroke-width="3" stroke-linecap="round"/>
<circle cx="22" cy="83" r="3" fill="#f4b154"/><circle cx="155" cy="74" r="3" fill="#92d7ca"/></svg>"""


def svg(text, w, h):
    p = QPixmap(w * 2, h * 2)
    p.fill(Qt.transparent)
    paint = QPainter(p)
    QSvgRenderer(QByteArray(text.encode())).render(paint)
    paint.end()
    p.setDevicePixelRatio(2)
    return p


def icon(symbol, color="#345161", size=18):
    return QIcon(
        svg(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
            f'fill="none" stroke="{color}" stroke-width="1.85" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICON[symbol]}</svg>',
            size,
            size,
        )
    )


def label(text="", name="", wrap=False):
    a = QLabel(text)
    a.setTextFormat(Qt.PlainText)
    a.setWordWrap(wrap)
    a.setObjectName(name)
    return a


def button(text="", symbol="", kind="", hint=""):
    b = QPushButton(text)
    b.setObjectName(kind)
    if symbol:
        b.setIcon(icon(symbol, "#ffffff" if kind in ("primary", "dark", "danger", "top") else "#345161"))
        b.setIconSize(QSize(17, 17))
    if hint:
        b.setToolTip(hint)
        b.setAccessibleName(hint)
    b.setAutoDefault(False)
    b.setCursor(Qt.PointingHandCursor)
    return b


def layout(parent=None, gap=8, pad=0, vertical=False):
    box = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    box.setContentsMargins(*(pad if isinstance(pad, tuple) else (pad,) * 4))
    box.setSpacing(gap)
    return box


def panel(name="card", pad=18, gap=10, vertical=True):
    w = QFrame()
    w.setObjectName(name)
    return w, layout(w, gap, pad, vertical)


class ShortLabel(QLabel):
    def __init__(self, value="", name=""):
        super().__init__()
        self.setObjectName(name)
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.full = ""
        self.change(value)

    def change(self, value):
        self.full = str(value)
        self.setToolTip(self.full)
        self.fit()

    def fit(self):
        super().setText(self.fontMetrics().elidedText(self.full, Qt.ElideMiddle, max(8, self.width() - 2)))

    def resizeEvent(self, e):
        self.fit()
        super().resizeEvent(e)


class Choice(QComboBox):
    def __init__(self, items):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setMinimumWidth(60)
        self.setCursor(Qt.PointingHandCursor)
        for key, desc in items.items():
            self.addItem(desc, key)
        self.setMaxVisibleItems(12)

    def wheelEvent(self, e):
        e.ignore()

    def select(self, key):
        self.setCurrentIndex(max(0, self.findData(key)))

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#4d6976"), 1.65))
        x, y = self.width() - 17, self.height() // 2
        p.drawLine(x - 4, y - 2, x, y + 2)
        p.drawLine(x, y + 2, x + 4, y - 2)
        p.end()


class StillCompare(QWidget):
    """Cortina de comparação no mesmo instante, com movimento do rato."""

    def __init__(self, before, after):
        super().__init__()
        self.a, self.b = QPixmap(), QPixmap()
        self.a.loadFromData(before)
        self.b.loadFromData(after)
        self.fraction = 0.5
        self.setMinimumSize(360, 185)
        self.setCursor(Qt.SplitHCursor)
        self.setToolTip("Arraste a linha para comparar a imagem.")
        self.changed = lambda v: None

    def setValue(self, value):
        self.fraction = value / 100
        self.update()

    def mousePressEvent(self, event):
        if hasattr(self, "ref"):
            self.changed(
                int(100 * min(1.0, max(0.0, (event.position().x() - self.ref.left()) / self.ref.width())))
            )

    mouseMoveEvent = mousePressEvent

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#102633"))
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        area = self.a.size().scaled(self.size(), Qt.KeepAspectRatio)
        r = QRectF(
            (self.width() - area.width()) / 2,
            (self.height() - area.height()) / 2,
            area.width(),
            area.height(),
        )
        self.ref = r
        x = round(r.x() + r.width() * self.fraction)
        p.drawPixmap(r, self.b, QRectF(self.b.rect()))
        p.setClipRect(0, 0, x, self.height())
        p.drawPixmap(r, self.a, QRectF(self.a.rect()))
        p.setClipping(False)
        p.setPen(QPen(QColor("#72f4d0"), 2))
        p.drawLine(x, round(r.top()), x, round(r.bottom()))
        p.end()


CSS = """
QMainWindow, QDialog { background: #f2f5f7; }
QWidget { font-size: 13px; color: #172f40; }
QLabel { background: transparent; border: 0; }
QLabel#brand { font-size: 26px; font-weight: 750; color: #faffff; }
QLabel#subtitle { color: #b6cdd6; font-size: 14px; }
QLabel#section { font-size: 18px; font-weight: 700; }
QLabel#headline { font-size: 20px; font-weight: 700; }
QLabel#strong, QLabel#name { font-weight: 650; }
QLabel#name { font-size: 14px; }
QLabel#dim, QLabel#small { color: #506b79; }
QLabel#small { font-size: 12px; }
QLabel#teal { color:#006e60; font-weight:650; }
QLabel#num { background:#e4f6f1; padding: 3px 8px; border-radius: 7px; color: #066956; font-weight:650; }
QLabel#error { color: #ae402c; font-weight:600; }
QFrame#mast { background:#102c3b; border:0; }
QFrame#base { background:white; border-top: 1px solid #dce5e9; }
QFrame#card { background:#ffffff; border:1px solid #d9e3e7; border-radius:14px; }
QFrame#hint { background:#eaf7f4; border:0; border-radius:9px; }
QFrame#drop { background:#f7fbfb; border:2px dashed #bbd5d4; border-radius:11px; }
QFrame#drop[active=true] { background:#e7f8f2; border-color:#008675; }
QFrame#tabs { background:#edf2f4; border:0; border-radius:9px; }
QFrame#line { background:#e2eaee; border:0; max-height:1px; min-height:1px; }
QPushButton { background:#fff; border:1px solid #c9d7de; font-weight:600; padding: 8px 13px; border-radius:8px; }
QPushButton:hover { background:#edf5f5; border-color:#93b7b2; }
QPushButton:pressed { background:#e0eaef; }
QPushButton:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color:#009580; }
QPushButton#primary { background:#087968; border-color:#087968; color:white; }
QPushButton#primary:hover { background:#056655; }
QPushButton#dark { background:#193b4d; border-color:#193b4d; color:white; }
QPushButton#dark:hover { background:#245266; }
QPushButton#top { background:#1b3a4b; border-color:#385564; color:#f1fafb; padding:7px 12px; }
QPushButton#top:hover {background:#294e5f; }
QPushButton#danger { background:#b44834; border-color:#b44834; color:white; }
QPushButton#danger:hover { background:#963925; }
QPushButton#plain, QPushButton#tab { border:1px solid transparent; background:transparent; color:#40606e; padding:6px; }
QPushButton#plain:hover { background:#e7f0f3; color:#102c3b; }
QPushButton#tab:checked { background:#fff; border-color:#dbe4e9; color:#0a665a; }
QPushButton:disabled, QPushButton#primary:disabled, QPushButton#dark:disabled {background:#e5ecef; color:#8095a1; border-color:#e2e8eb;}
QPushButton#plain:disabled {color:#96aab4; background:transparent; border-color:transparent;}
QComboBox, QSpinBox, QDoubleSpinBox { background:#fff; border:1px solid #c9d7de; border-radius:7px; padding:6px 9px; min-height:20px; }
QComboBox { padding-right:19px; }
QComboBox:hover {border-color:#85aba8;}
QComboBox::drop-down {width:15px; border:0px;}
QComboBox::down-arrow {image:none;}
QComboBox QAbstractItemView {background:white; color:#173645; padding:4px; selection-background-color:#ddf3ef; selection-color:#123532; outline:none;}
QComboBox QAbstractItemView::item { min-height:26px; }
QProgressBar { background:#e5edef; border:0; border-radius:4px; max-height:8px; min-height:8px; }
QProgressBar::chunk { background:#0b9882; border-radius:4px; }
QListWidget, QScrollArea, QStackedWidget { background:transparent; border:0; outline:0; }
QListWidget::item { border:1px solid #e1eaec; border-radius:9px; margin:3px 0; }
QListWidget::item:hover {background:#f6fafb;}
QListWidget::item:selected { background:#effaf7; border:1px solid #79bfb0; }
QCheckBox {spacing:9px; min-height:25px;}
QCheckBox::indicator {width:17px; height:17px;}
QSlider::groove:horizontal { height:6px; background:#e5edef; border-radius:3px; }
QSlider::sub-page:horizontal {background:#14917f; border-radius:3px;}
QSlider::handle:horizontal {width:16px; height:16px; margin:-6px 0; border-radius:9px; border:1px solid #0b7264; background:#098773;}
QScrollBar:vertical { width:9px; margin:0px; background:transparent; }
QScrollBar::handle:vertical { background:#c9d8de; min-height:30px; border-radius:4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0px;}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {background:transparent;}
QTableWidget, QPlainTextEdit { background:white; border:1px solid #dbe5e8; border-radius:7px;
selection-background-color:#def4ef; selection-color:#112e3a; gridline-color:#e9f0f2; }
QHeaderView::section {background:#ecf2f4; border:0; padding:9px; font-weight:bold;}
QToolTip {color:white; background:#173846; border:1px solid #244e5e; padding:5px;}
"""


def configure(app):
    app.setStyle("Fusion")
    app.setApplicationName("Lume")
    app.setApplicationDisplayName("Lume")
    app.setWindowIcon(QIcon(svg(MARK, 48, 48)))
    f = QFont("Segoe UI")
    f.setPixelSize(13)
    app.setFont(f)
    palette = app.style().standardPalette()
    for role, value in [
        (QPalette.Window, "#f2f5f7"),
        (QPalette.Base, "#ffffff"),
        (QPalette.Text, "#172f40"),
        (QPalette.WindowText, "#172f40"),
        (QPalette.ButtonText, "#172f40"),
        (QPalette.Highlight, "#087968"),
        (QPalette.HighlightedText, "#ffffff"),
    ]:
        palette.setColor(role, QColor(value))
    app.setPalette(palette)
    app.setStyleSheet(CSS)
