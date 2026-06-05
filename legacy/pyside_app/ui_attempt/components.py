from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QCursor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)


EXTENSOES_IMAGEM = {".jpg", ".jpeg", ".png"}


def _refresh_style(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def muted_label(text=""):
    label = QLabel(text)
    label.setObjectName("MutedText")
    label.setWordWrap(True)
    return label


def title_label(text):
    label = QLabel(text)
    label.setObjectName("TitleText")
    return label


class PrimaryButton(QPushButton):
    def __init__(self, text, parent=None, min_width=0):
        super().__init__(text, parent)
        self.setObjectName("PrimaryButton")
        self.setMinimumHeight(42)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self._fit_text(min_width)

    def _fit_text(self, min_width):
        text_width = self.fontMetrics().horizontalAdvance(self.text()) + 38
        self.setMinimumWidth(max(min_width, text_width))


class SecondaryButton(QPushButton):
    def __init__(self, text, parent=None, min_width=0):
        super().__init__(text, parent)
        self.setObjectName("SecondaryButton")
        self.setMinimumHeight(42)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self._fit_text(min_width)

    def _fit_text(self, min_width):
        text_width = self.fontMetrics().horizontalAdvance(self.text()) + 38
        self.setMinimumWidth(max(min_width, text_width))


class Badge(QLabel):
    def __init__(self, text, kind="neutral", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.set_kind(kind)

    def set_kind(self, kind):
        names = {
            "success": "BadgeSuccess",
            "plan": "BadgePlan",
            "neutral": "BadgeNeutral",
        }
        self.setObjectName(names.get(kind, "BadgeNeutral"))
        _refresh_style(self)


class Card(QFrame):
    def __init__(self, parent=None, alt=False):
        super().__init__(parent)
        self.setObjectName("CardAlt" if alt else "Card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(14)


class MetricCard(Card):
    def __init__(self, title, value="--", subtitle="", parent=None):
        super().__init__(parent)
        self.title_label = muted_label(title)
        self.value_label = QLabel(str(value))
        self.value_label.setObjectName("MetricValue")
        self.subtitle_label = muted_label(subtitle)

        self.layout.addWidget(self.title_label)
        self.layout.addWidget(self.value_label)
        self.layout.addWidget(self.subtitle_label)
        self.layout.addStretch(1)

    def set_values(self, value, subtitle=None):
        self.value_label.setText(str(value))
        if subtitle is not None:
            self.subtitle_label.setText(str(subtitle))


class SidebarButton(QPushButton):
    def __init__(self, text, page_key, icon=None, parent=None):
        super().__init__(text, parent)
        self.page_key = page_key
        self.setObjectName("SidebarButton")
        self.setMinimumHeight(46)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if icon is not None and not icon.isNull():
            self.setIcon(icon)
            self.setIconSize(QSize(18, 18))

    def set_active(self, active):
        self.setObjectName("SidebarButtonActive" if active else "SidebarButton")
        _refresh_style(self)


class DropZone(QFrame):
    files_dropped = Signal(list)
    clicked = Signal()

    def __init__(self, icon_path=None, parent=None):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setMinimumHeight(330)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(12)
        layout.addStretch(1)

        icon = QLabel()
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pixmap = QPixmap(str(icon_path)) if icon_path else QPixmap()
        if not pixmap.isNull():
            icon.setPixmap(
                pixmap.scaled(
                    64,
                    64,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            icon.setObjectName("LogoMark")
            icon.setFixedSize(64, 64)
            icon.setText("S")
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignCenter)

        headline = QLabel("Arraste e solte suas fotos aqui")
        headline.setObjectName("SectionTitle")
        headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(headline)

        subtitle = muted_label("ou selecione arquivos JPG, JPEG ou PNG para processar")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        self.select_button = PrimaryButton("Selecionar fotos", min_width=148)
        layout.addWidget(self.select_button, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addStretch(1)

        self.select_button.clicked.connect(self.clicked.emit)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if any(Path(url.toLocalFile()).suffix.lower() in EXTENSOES_IMAGEM for url in urls):
            event.acceptProposedAction()
            return
        event.ignore()

    def dropEvent(self, event):
        paths = [
            Path(url.toLocalFile())
            for url in event.mimeData().urls()
            if Path(url.toLocalFile()).suffix.lower() in EXTENSOES_IMAGEM
        ]
        if paths:
            self.files_dropped.emit(paths)
            event.acceptProposedAction()
            return
        event.ignore()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class LogRow(QFrame):
    def __init__(self, original, result, time_text, success=True, parent=None):
        super().__init__(parent)
        self.setObjectName("LogRow")
        self.setMinimumHeight(48)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(10)

        status = QLabel("OK" if success else "ERRO")
        status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status.setFixedWidth(44)
        status.setStyleSheet(
            "color: #22C55E; font-weight: 850;"
            if success
            else "color: #F87171; font-weight: 850;"
        )
        layout.addWidget(status)

        names = QVBoxLayout()
        names.setSpacing(2)

        original_label = QLabel(str(original))
        original_label.setStyleSheet("font-weight: 750;")
        original_label.setWordWrap(False)
        names.addWidget(original_label)

        result_label = muted_label(str(result))
        result_label.setWordWrap(False)
        names.addWidget(result_label)

        layout.addLayout(names, 1)

        time_label = muted_label(time_text)
        time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        time_label.setFixedWidth(64)
        layout.addWidget(time_label)


class ProgressSection(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("CardAlt")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 16, 16, 16)
        self.layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(8)

        self.label = QLabel("0 de 0 fotos processadas")
        self.label.setStyleSheet("font-size: 15px; font-weight: 800;")
        header.addWidget(self.label, 1)

        self.percent = muted_label("0%")
        self.percent.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.percent.setFixedWidth(52)
        header.addWidget(self.percent)
        self.layout.addLayout(header)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.layout.addWidget(self.bar)

    def set_progress(self, done, total):
        done = max(0, int(done))
        total = max(0, int(total))
        percent = 0 if total == 0 else int((done / total) * 100)
        self.label.setText(f"{done} de {total} fotos processadas")
        self.percent.setText(f"{percent}%")
        self.bar.setValue(percent)

