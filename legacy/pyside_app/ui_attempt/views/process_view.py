from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..components import (
    Card,
    DropZone,
    LogRow,
    PrimaryButton,
    ProgressSection,
    SecondaryButton,
    muted_label,
)


class ProcessView(QFrame):
    def __init__(
        self,
        *,
        icon_path,
        on_select_files,
        on_files_dropped,
        on_choose_output,
        on_process,
        on_open_result,
        on_clear_logs,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("Page")
        self._log_rows = []

        root = QGridLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setHorizontalSpacing(18)
        root.setVerticalSpacing(18)

        self.process_card = Card()
        self.process_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        title = QLabel("Processar fotos")
        title.setObjectName("SectionTitle")
        self.process_card.layout.addWidget(title)

        self.status_label = muted_label("Selecione as fotos para comecar.")
        self.process_card.layout.addWidget(self.status_label)

        self.drop_zone = DropZone(icon_path=icon_path)
        self.drop_zone.clicked.connect(on_select_files)
        self.drop_zone.files_dropped.connect(on_files_dropped)
        self.process_card.layout.addWidget(self.drop_zone, 1)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        actions.setContentsMargins(0, 0, 0, 0)

        self.select_button = PrimaryButton("Selecionar fotos", min_width=146)
        self.select_button.clicked.connect(on_select_files)
        actions.addWidget(self.select_button)

        self.output_button = SecondaryButton("Escolher saida", min_width=146)
        self.output_button.clicked.connect(on_choose_output)
        actions.addWidget(self.output_button)

        self.process_button = SecondaryButton("Processar", min_width=114)
        self.process_button.clicked.connect(on_process)
        actions.addWidget(self.process_button)

        self.result_button = SecondaryButton("Abrir resultado", min_width=132)
        self.result_button.clicked.connect(on_open_result)
        actions.addWidget(self.result_button)
        actions.addStretch(1)

        self.process_card.layout.addLayout(actions)

        self.selection_label = muted_label("0 foto(s) selecionada(s)")
        self.process_card.layout.addWidget(self.selection_label)

        self.progress = ProgressSection()
        self.process_card.layout.addWidget(self.progress)

        root.addWidget(self.process_card, 0, 0)

        side = QWidget()
        side.setFixedWidth(330)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(18)

        self.output_card = Card()
        self.output_card.setMaximumHeight(190)
        output_header = QHBoxLayout()
        output_header.setSpacing(8)
        output_title = QLabel("Pasta de saida")
        output_title.setObjectName("SectionTitle")
        output_header.addWidget(output_title, 1)
        self.output_card.layout.addLayout(output_header)

        self.output_path_label = muted_label("")
        self.output_path_label.setWordWrap(True)
        self.output_card.layout.addWidget(self.output_path_label)

        self.change_output_button = SecondaryButton("Alterar pasta", min_width=132)
        self.change_output_button.clicked.connect(on_choose_output)
        self.output_card.layout.addWidget(self.change_output_button)

        side_layout.addWidget(self.output_card)

        self.logs_card = Card()
        logs_header = QHBoxLayout()
        logs_header.setSpacing(12)
        logs_title = QLabel("Logs recentes")
        logs_title.setObjectName("SectionTitle")
        logs_header.addWidget(logs_title, 1)

        self.clear_logs_button = SecondaryButton("Limpar logs", min_width=112)
        self.clear_logs_button.clicked.connect(on_clear_logs)
        logs_header.addWidget(self.clear_logs_button)
        self.logs_card.layout.addLayout(logs_header)

        panel = QFrame()
        panel.setObjectName("LogPanel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(12, 12, 12, 12)
        panel_layout.setSpacing(0)

        self.empty_logs = muted_label("Nenhum processamento recente")
        self.empty_logs.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel_layout.addWidget(self.empty_logs, 1)

        self.log_container = QWidget()
        self.log_layout = QVBoxLayout(self.log_container)
        self.log_layout.setContentsMargins(0, 0, 0, 0)
        self.log_layout.setSpacing(0)
        self.log_layout.addStretch(1)

        self.log_scroll = QScrollArea()
        self.log_scroll.setWidgetResizable(True)
        self.log_scroll.setWidget(self.log_container)
        self.log_scroll.setVisible(False)
        panel_layout.addWidget(self.log_scroll, 1)

        self.logs_card.layout.addWidget(panel, 1)
        side_layout.addWidget(self.logs_card, 1)

        root.addWidget(side, 0, 1)
        root.setColumnStretch(0, 1)
        root.setColumnMinimumWidth(1, 330)

    def set_output_path(self, path):
        self.output_path_label.setText(str(path))

    def set_selected_count(self, count, output_path):
        self.selection_label.setText(f"{count} foto(s) selecionada(s) | Saida: {output_path}")
        if count > 0:
            self.status_label.setText("Fotos selecionadas. Pronto para processar.")
        else:
            self.status_label.setText("Selecione as fotos para comecar.")

    def set_status(self, text):
        self.status_label.setText(text)

    def set_progress(self, done, total):
        self.progress.set_progress(done, total)

    def add_log_row(self, original, result, time_text, success=True):
        self.empty_logs.setVisible(False)
        self.log_scroll.setVisible(True)

        row = LogRow(
            Path(original).name if original else "-",
            result,
            time_text,
            success=success,
        )
        insert_at = max(0, self.log_layout.count() - 1)
        self.log_layout.insertWidget(insert_at, row)
        self._log_rows.append(row)

    def clear_logs(self):
        for row in self._log_rows:
            row.setParent(None)
            row.deleteLater()
        self._log_rows.clear()
        self.empty_logs.setVisible(True)
        self.log_scroll.setVisible(False)

    def set_actions_enabled(self, enabled):
        for button in (
            self.select_button,
            self.output_button,
            self.process_button,
            self.result_button,
            self.change_output_button,
            self.clear_logs_button,
            self.drop_zone.select_button,
        ):
            button.setEnabled(enabled)
