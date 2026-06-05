from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from queue import Empty, Queue
import os
import sys
import tempfile
import threading
import webbrowser

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import requests
import sentry_sdk

from PySide6.QtCore import QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from worker.stonetag_worker.files.renamer import limpar_codigo, salvar_com_nome
from worker.stonetag_worker.image.rotator import corrigir_orientacao


VERSION = "1.0.0"
VERSION_URL = "https://raw.githubusercontent.com/luigiverderio/stonetag/main/version.json"
DOWNLOAD_URL = "https://github.com/luigiverderio/stonetag/releases/latest"
API_BASE_URL = os.environ.get("STONETAG_API_URL", "http://127.0.0.1:8000").rstrip("/")

sentry_sdk.init(
    dsn="https://5b81a0faf64518f915e57850eaf73213@o4511351175577600.ingest.us.sentry.io/4511351180165120",
    release=f"stonetag@{VERSION}",
    traces_sample_rate=0.2,
)
EXTENSOES = {".jpg", ".jpeg", ".png"}
PASTA_SAIDA_PADRAO = Path.home() / "Desktop" / "StoneTag - Renomeadas"

APP_STYLE = """
QMainWindow {
    background-color: #0F172A;
}

QWidget {
    color: #E5E7EB;
    font-family: Arial;
    font-size: 11pt;
}

QStackedWidget,
QWidget#Shell,
QWidget#ShellMain,
QFrame#Page {
    background-color: #0F172A;
}

QFrame#Sidebar {
    background-color: #111827;
    border-right: 1px solid #334155;
}

QFrame#Header,
QFrame#Card,
QFrame#DropZone {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 8px;
}

QPushButton {
    background-color: #334155;
    color: #E5E7EB;
    border: 1px solid #475569;
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 700;
}

QPushButton:hover {
    background-color: #475569;
}

QPushButton#PrimaryButton {
    background-color: #3B82F6;
    color: white;
    border-color: #3B82F6;
}

QPushButton#PrimaryButton:hover {
    background-color: #2563EB;
}

QPushButton#SidebarButton {
    background-color: transparent;
    border: none;
    border-radius: 8px;
    padding: 10px 12px;
    text-align: left;
    color: #CBD5E1;
}

QPushButton#SidebarButton:hover {
    background-color: #1E293B;
    color: #F8FAFC;
}

QPushButton#SidebarButton[active="true"] {
    background-color: #1D4ED8;
    color: #FFFFFF;
}

QPushButton:disabled {
    color: #64748B;
    background-color: #1E293B;
    border-color: #334155;
}

QLabel {
    color: #E5E7EB;
    background-color: transparent;
}

QLabel#Muted {
    color: #94A3B8;
    background-color: transparent;
}

QLabel#SuccessBadge {
    background-color: #14532D;
    color: #BBF7D0;
    border-radius: 8px;
    padding: 4px 10px;
    font-weight: 700;
}

QLabel#PlanBadge {
    background-color: #312E81;
    color: #C4B5FD;
    border-radius: 8px;
    padding: 4px 10px;
    font-weight: 700;
}

QLabel#WarningBadge {
    background-color: #7F1D1D;
    color: #FECACA;
    border-radius: 8px;
    padding: 4px 10px;
    font-weight: 700;
}

QProgressBar {
    background-color: #0F172A;
    border: 1px solid #334155;
    border-radius: 8px;
    height: 14px;
    text-align: center;
    color: #E5E7EB;
}

QProgressBar::chunk {
    background-color: #3B82F6;
    border-radius: 8px;
}

QPlainTextEdit {
    background-color: #0B1120;
    color: #E5E7EB;
    border: 1px solid #334155;
    border-radius: 8px;
    selection-background-color: #3B82F6;
    selection-color: #FFFFFF;
    font-family: Consolas;
    font-size: 10pt;
}

QLineEdit {
    background-color: #0B1120;
    color: #E5E7EB;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px 12px;
}

QLineEdit:focus {
    border-color: #3B82F6;
}
"""


def verificar_atualizacao(callback):
    """Roda em thread separada. Chama callback(nova_versao) se houver update."""
    try:
        resp = requests.get(VERSION_URL, timeout=5)
        resp.raise_for_status()
        dados = resp.json()
        nova = dados.get("version", "")
        if nova and nova != VERSION:
            callback(nova)
    except Exception:
        pass  # falha silenciosa — não interrompe o app


def caminho_recurso(caminho_relativo):
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    else:
        base = PROJECT_ROOT

    return base / caminho_relativo


def icone_aplicativo():
    caminho_icone = caminho_recurso(Path("assets") / "icons" / "icone.ico")
    if caminho_icone.exists():
        return QIcon(str(caminho_icone))

    return QIcon()


class BarraSegmentada(QWidget):
    def __init__(self):
        super().__init__()
        self.total = 0
        self.concluidas = 0
        self.setMinimumHeight(30)

    def definir_progresso(self, concluidas, total):
        self.concluidas = max(0, concluidas)
        self.total = max(0, total)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        largura = self.width()
        altura = self.height()
        margem = 2

        painter.setPen(QPen(QColor("#4b5563"), 1))
        painter.setBrush(QColor("#1f2933"))
        painter.drawRoundedRect(QRectF(0, 0, largura - 1, altura - 1), 4, 4)

        if self.total <= 0:
            return

        espaco = 3
        largura_util = largura - (margem * 2)
        altura_barra = altura - (margem * 2)
        largura_segmento = (largura_util - (espaco * (self.total - 1))) / self.total

        if largura_segmento < 2:
            espaco = 1
            largura_segmento = (largura_util - (espaco * (self.total - 1))) / self.total

        for indice in range(self.total):
            x = margem + indice * (largura_segmento + espaco)
            retangulo = QRectF(x, margem, largura_segmento, altura_barra)

            if indice < self.concluidas:
                cor = QColor("#22c55e")
            else:
                cor = QColor("#3a3a3a")

            painter.setPen(QPen(QColor("#ffffff"), 1))
            painter.setBrush(cor)
            painter.drawRoundedRect(retangulo, 2, 2)


class QueueWriter:
    def __init__(self, fila: Queue):
        self.fila = fila

    def write(self, texto: str) -> int:
        if texto:
            self.fila.put(("log", texto))
        return len(texto)

    def flush(self):
        pass


def make_badge(texto, kind="plan"):
    badge = QLabel(texto)
    if kind == "success":
        badge.setObjectName("SuccessBadge")
    elif kind == "warning":
        badge.setObjectName("WarningBadge")
    else:
        badge.setObjectName("PlanBadge")
    badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return badge


def make_card(title, value, subtitle=None):
    card = QFrame()
    card.setObjectName("Card")

    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(8)

    title_label = QLabel(title)
    title_label.setObjectName("Muted")
    layout.addWidget(title_label)

    value_label = QLabel(value)
    value_label.setStyleSheet("font-size: 24px; font-weight: 800;")
    layout.addWidget(value_label)

    subtitle_label = QLabel(subtitle or "")
    subtitle_label.setObjectName("Muted")
    subtitle_label.setWordWrap(True)
    layout.addWidget(subtitle_label)

    card.value_label = value_label
    card.subtitle_label = subtitle_label
    return card


class SidebarButton(QPushButton):
    def __init__(self, text, page_key, parent=None):
        super().__init__(text, parent)
        self.page_key = page_key
        self.setObjectName("SidebarButton")
        self.setCheckable(True)
        self.setMinimumHeight(42)

    def definir_ativo(self, ativo):
        self.setChecked(ativo)
        self.setProperty("active", "true" if ativo else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class DropZone(QFrame):
    def __init__(self, on_files, parent=None):
        super().__init__(parent)
        self.on_files = on_files
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(230)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)
        layout.addStretch(1)

        titulo = QLabel("Arraste e solte suas fotos aqui")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 22px; font-weight: 900;")
        layout.addWidget(titulo)

        subtitulo = QLabel("ou use o botao Selecionar fotos")
        subtitulo.setObjectName("Muted")
        subtitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitulo)

        layout.addStretch(1)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if any(Path(url.toLocalFile()).suffix.lower() in EXTENSOES for url in urls):
            event.acceptProposedAction()
            return
        event.ignore()

    def dropEvent(self, event):
        caminhos = [
            Path(url.toLocalFile())
            for url in event.mimeData().urls()
            if Path(url.toLocalFile()).suffix.lower() in EXTENSOES
        ]
        if caminhos:
            self.on_files(caminhos)
            event.acceptProposedAction()
            return
        event.ignore()


class LoginPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("loginPage")
        self.setStyleSheet("""
            QWidget#loginPage {
                background-color: #101010;
                color: #ffffff;
                font-family: Arial;
                font-size: 11pt;
            }

            QFrame#loginBrand {
                background-color: #171717;
                border-right: 1px solid #2f2f2f;
            }

            QFrame#loginCard {
                background-color: #1d1d1d;
                border: 1px solid #343434;
            }

            QLabel {
                color: #ffffff;
            }

            QLineEdit {
                background-color: #0d0d0d;
                color: #ffffff;
                border: 1px solid #3a3a3a;
                padding: 10px 12px;
                min-height: 24px;
            }

            QLineEdit:focus {
                border-color: #22c55e;
            }

            QCheckBox {
                color: #d1d5db;
            }

            QPushButton {
                background-color: #2a2a2a;
                color: #ffffff;
                border: 1px solid #4a4a4a;
                padding: 9px 13px;
                font-weight: 700;
            }

            QPushButton:hover {
                background-color: #353535;
                border-color: #6b7280;
            }

            QPushButton#botaoEntrar {
                background-color: #15803d;
                border-color: #22c55e;
            }

            QPushButton#botaoEntrar:hover {
                background-color: #166534;
            }

            QPushButton:disabled {
                color: #9ca3af;
                background-color: #202020;
                border-color: #333333;
            }
        """)

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        marca = QFrame()
        marca.setObjectName("loginBrand")
        marca.setMinimumWidth(260)
        marca.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        marca_layout = QVBoxLayout(marca)
        marca_layout.setContentsMargins(28, 30, 28, 30)
        marca_layout.setSpacing(10)

        nome = QLabel("StoneTag")
        nome.setStyleSheet("font-size: 34px; font-weight: 900;")
        marca_layout.addWidget(nome)

        versao = QLabel(f"v{VERSION}")
        versao.setStyleSheet("font-size: 13px; color: #9ca3af; font-weight: 700;")
        marca_layout.addWidget(versao)

        marca_layout.addStretch(1)

        status = QLabel("Licenca e cota conectadas ao backend")
        status.setWordWrap(True)
        status.setStyleSheet("font-size: 13px; color: #d1d5db;")
        marca_layout.addWidget(status)

        api = QLabel(API_BASE_URL)
        api.setWordWrap(True)
        api.setStyleSheet("font-size: 12px; color: #9ca3af;")
        marca_layout.addWidget(api)

        raiz.addWidget(marca)

        conteudo = QWidget()
        conteudo_layout = QVBoxLayout(conteudo)
        conteudo_layout.setContentsMargins(42, 42, 42, 42)
        conteudo_layout.addStretch(1)

        card = QFrame()
        card.setObjectName("loginCard")
        card.setMaximumWidth(430)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(12)

        titulo = QLabel("Entrar")
        titulo.setStyleSheet("font-size: 28px; font-weight: 900;")
        card_layout.addWidget(titulo)

        self.erro = QLabel("")
        self.erro.setVisible(False)
        self.erro.setWordWrap(True)
        self.erro.setStyleSheet(
            "background-color: #7f1d1d; color: #ffffff; padding: 8px; font-weight: 700;"
        )
        card_layout.addWidget(self.erro)

        label_email = QLabel("E-mail")
        label_email.setStyleSheet("font-weight: 700;")
        card_layout.addWidget(label_email)

        self.campo_email = QLineEdit()
        self.campo_email.setPlaceholderText("admin@stonetag.com.br")
        self.campo_email.setText("admin@stonetag.com.br")
        card_layout.addWidget(self.campo_email)

        label_senha = QLabel("Senha")
        label_senha.setStyleSheet("font-weight: 700;")
        card_layout.addWidget(label_senha)

        self.campo_senha = QLineEdit()
        self.campo_senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.campo_senha.setPlaceholderText("Digite sua senha")
        card_layout.addWidget(self.campo_senha)

        self.mostrar_senha = QCheckBox("Mostrar senha")
        self.mostrar_senha.toggled.connect(self.alternar_visibilidade_senha)
        card_layout.addWidget(self.mostrar_senha)

        self.botao_entrar = QPushButton("Entrar")
        self.botao_entrar.setObjectName("botaoEntrar")
        card_layout.addWidget(self.botao_entrar)

        self.campo_email.returnPressed.connect(self.campo_senha.setFocus)

        conteudo_layout.addWidget(card)
        conteudo_layout.addStretch(1)
        raiz.addWidget(conteudo, 1)

    def credenciais(self):
        return self.campo_email.text().strip(), self.campo_senha.text()

    def definir_erro(self, mensagem):
        self.erro.setText(mensagem)
        self.erro.setVisible(True)
        self.campo_senha.clear()
        self.campo_senha.setFocus()

    def limpar_erro(self):
        self.erro.clear()
        self.erro.setVisible(False)

    def definir_carregando(self, carregando):
        self.botao_entrar.setEnabled(not carregando)
        self.campo_email.setEnabled(not carregando)
        self.campo_senha.setEnabled(not carregando)
        self.mostrar_senha.setEnabled(not carregando)
        self.botao_entrar.setText("Entrando..." if carregando else "Entrar")

    def alternar_visibilidade_senha(self, mostrar):
        modo = QLineEdit.EchoMode.Normal if mostrar else QLineEdit.EchoMode.Password
        self.campo_senha.setEchoMode(modo)


class StoneTagApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("StoneTag")
        icone = icone_aplicativo()
        if not icone.isNull():
            self.setWindowIcon(icone)
        self.resize(1180, 720)
        self.setMinimumSize(980, 640)
        self.aplicar_tema()

        self.fila = Queue()
        self.processando = False
        self.imagens = []
        self.pasta_saida = PASTA_SAIDA_PADRAO
        self.total_fotos = 0
        self.fotos_processadas = 0
        self.api_token = ""
        self.usuario_logado = ""
        self.assinatura = None

        self.criar_layout()
        self.atualizar_resumo()
        self.atualizar_progresso()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.processar_fila)
        self.timer.start(100)

        # Verifica atualização em background ao abrir
        threading.Thread(
            target=verificar_atualizacao,
            args=(self._on_update_disponivel,),
            daemon=True,
        ).start()

    def aplicar_tema(self):
        self.setStyleSheet(APP_STYLE)

    def criar_layout(self):
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.login_page = LoginPage(self)
        self.login_page.botao_entrar.clicked.connect(self.fazer_login)
        self.login_page.campo_senha.returnPressed.connect(self.fazer_login)
        self.stack.addWidget(self.login_page)

        self.tela_principal = self.criar_app_shell()
        self.stack.addWidget(self.tela_principal)
        self.stack.setCurrentWidget(self.login_page)
        self.navegar("dashboard")
        return

        self.tela_principal = QWidget()
        layout = QVBoxLayout(self.tela_principal)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        titulo = QLabel("StoneTag")
        titulo.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(titulo)

        # Banner de atualização (oculto por padrão)
        self.banner_update = QPushButton("🔄 Nova versão disponível — clique para baixar")
        self.banner_update.setVisible(False)
        self.banner_update.clicked.connect(lambda: webbrowser.open(DOWNLOAD_URL))
        self.banner_update.setStyleSheet(
            "background-color: #15803d; color: #ffffff; font-weight: 700; "
            "padding: 8px; border: none; text-align: left;"
        )
        layout.addWidget(self.banner_update)

        self.status = QLabel("Selecione as fotos para começar.")
        self.status.setStyleSheet("font-size: 14px; color: #ffffff;")
        layout.addWidget(self.status)

        conta = QHBoxLayout()

        self.label_conta = QLabel("Conta nao carregada.")
        self.label_conta.setStyleSheet("font-size: 13px; color: #d1d5db;")
        conta.addWidget(self.label_conta, 1)

        self.botao_atualizar_plano = QPushButton("Atualizar plano")
        self.botao_atualizar_plano.clicked.connect(
            lambda: self.atualizar_assinatura_backend(mostrar_erro=True)
        )
        conta.addWidget(self.botao_atualizar_plano)

        self.botao_sair = QPushButton("Sair")
        self.botao_sair.clicked.connect(self.sair)
        conta.addWidget(self.botao_sair)

        layout.addLayout(conta)

        botoes = QHBoxLayout()

        self.botao_fotos = QPushButton("Selecionar fotos")
        self.botao_fotos.clicked.connect(self.selecionar_fotos)
        botoes.addWidget(self.botao_fotos)

        self.botao_saida = QPushButton("Escolher saída")
        self.botao_saida.clicked.connect(self.escolher_saida)
        botoes.addWidget(self.botao_saida)

        self.botao_processar = QPushButton("Processar")
        self.botao_processar.clicked.connect(self.iniciar_processamento)
        botoes.addWidget(self.botao_processar)

        self.botao_resultado = QPushButton("Abrir resultado")
        self.botao_resultado.clicked.connect(self.abrir_resultado)
        botoes.addWidget(self.botao_resultado)

        layout.addLayout(botoes)

        self.resumo = QLabel("")
        layout.addWidget(self.resumo)

        self.contador = QLabel("0 de 0 fotos processadas")
        self.contador.setStyleSheet("font-size: 18px; font-weight: 800; color: #ffffff;")
        layout.addWidget(self.contador)

        self.progresso = BarraSegmentada()
        layout.addWidget(self.progresso)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log, 1)

        self.stack.addWidget(self.tela_principal)
        self.stack.setCurrentWidget(self.login_page)

    def criar_app_shell(self):
        tela = QWidget()
        tela.setObjectName("Shell")
        shell = QHBoxLayout(tela)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        shell.addWidget(self.criar_sidebar())

        main = QWidget()
        main.setObjectName("ShellMain")
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(24, 20, 24, 24)
        main_layout.setSpacing(16)

        main_layout.addWidget(self.criar_header())

        self.banner_update = QPushButton("Nova versao disponivel - clique para baixar")
        self.banner_update.setVisible(False)
        self.banner_update.clicked.connect(lambda: webbrowser.open(DOWNLOAD_URL))
        main_layout.addWidget(self.banner_update)

        self.content_stack = QStackedWidget()
        self.pages = {
            "dashboard": self.criar_dashboard_page(),
            "processar": self.criar_process_page(),
            "assinatura": self.criar_subscription_page(),
            "configuracoes": self.criar_settings_page(),
        }
        for page in self.pages.values():
            self.content_stack.addWidget(page)

        main_layout.addWidget(self.content_stack, 1)
        shell.addWidget(main, 1)
        return tela

    def criar_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(248)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 20, 18, 20)
        layout.setSpacing(10)

        marca = QLabel("StoneTag")
        marca.setStyleSheet("font-size: 26px; font-weight: 900;")
        layout.addWidget(marca)

        subtitulo = QLabel("Processamento de etiquetas")
        subtitulo.setObjectName("Muted")
        layout.addWidget(subtitulo)
        layout.addSpacing(16)

        self.sidebar_buttons = {}
        for texto, chave in (
            ("Dashboard", "dashboard"),
            ("Processar", "processar"),
            ("Assinatura", "assinatura"),
            ("Configuracoes", "configuracoes"),
        ):
            botao = SidebarButton(texto, chave)
            botao.clicked.connect(lambda checked=False, page=chave: self.navegar(page))
            self.sidebar_buttons[chave] = botao
            layout.addWidget(botao)

        layout.addStretch(1)

        user_card = QFrame()
        user_card.setObjectName("Card")
        user_layout = QVBoxLayout(user_card)
        user_layout.setContentsMargins(14, 14, 14, 14)
        user_layout.setSpacing(6)

        self.sidebar_user_label = QLabel("Usuario")
        self.sidebar_user_label.setStyleSheet("font-size: 15px; font-weight: 800;")
        user_layout.addWidget(self.sidebar_user_label)

        self.sidebar_email_label = QLabel("Nao conectado")
        self.sidebar_email_label.setObjectName("Muted")
        self.sidebar_email_label.setWordWrap(True)
        user_layout.addWidget(self.sidebar_email_label)

        self.sidebar_plan_label = QLabel("Plano nao carregado")
        self.sidebar_plan_label.setObjectName("Muted")
        self.sidebar_plan_label.setWordWrap(True)
        user_layout.addWidget(self.sidebar_plan_label)

        self.botao_sair = SidebarButton("Sair", "sair")
        self.botao_sair.clicked.connect(self.sair)
        user_layout.addWidget(self.botao_sair)

        layout.addWidget(user_card)
        return sidebar

    def criar_header(self):
        header = QFrame()
        header.setObjectName("Header")
        header.setMinimumHeight(92)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(14)

        textos = QVBoxLayout()
        textos.setSpacing(4)

        self.header_title = QLabel("Dashboard")
        self.header_title.setStyleSheet("font-size: 24px; font-weight: 800;")
        textos.addWidget(self.header_title)

        self.label_conta = QLabel("Conta nao carregada.")
        self.label_conta.setObjectName("Muted")
        self.label_conta.setWordWrap(True)
        textos.addWidget(self.label_conta)

        layout.addLayout(textos, 1)

        self.header_usage_label = QLabel("0/0 imagens")
        self.header_usage_label.setObjectName("Muted")
        layout.addWidget(self.header_usage_label)

        self.plan_badge = make_badge("Plano", "plan")
        layout.addWidget(self.plan_badge)

        self.status_badge = make_badge("Status", "warning")
        layout.addWidget(self.status_badge)

        return header

    def criar_dashboard_page(self):
        page = QFrame()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        grid = QGridLayout()
        grid.setSpacing(14)

        self.card_plano = make_card("Plano atual", "--", "Assinatura da empresa")
        self.card_usadas = make_card("Imagens usadas", "0", "Uso no mes atual")
        self.card_restantes = make_card("Imagens restantes", "0", "Cota disponivel")
        self.card_status = make_card("Status", "--", "Licenca")

        for indice, card in enumerate(
            (self.card_plano, self.card_usadas, self.card_restantes, self.card_status)
        ):
            grid.addWidget(card, 0, indice)

        layout.addLayout(grid)

        callout = QFrame()
        callout.setObjectName("Card")
        callout_layout = QHBoxLayout(callout)
        callout_layout.setContentsMargins(18, 18, 18, 18)

        textos = QVBoxLayout()
        titulo = QLabel("Processar fotos")
        titulo.setStyleSheet("font-size: 20px; font-weight: 800;")
        textos.addWidget(titulo)

        desc = QLabel("Selecione imagens, corrija orientacao e envie ao backend para extrair o codigo.")
        desc.setObjectName("Muted")
        desc.setWordWrap(True)
        textos.addWidget(desc)

        callout_layout.addLayout(textos, 1)

        botao = QPushButton("Ir para Processar")
        botao.setObjectName("PrimaryButton")
        botao.clicked.connect(lambda: self.navegar("processar"))
        callout_layout.addWidget(botao)

        layout.addWidget(callout)
        layout.addStretch(1)
        return page

    def criar_process_page(self):
        page = QFrame()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        topo = QGridLayout()
        topo.setSpacing(14)

        process_card = QFrame()
        process_card.setObjectName("Card")
        process_layout = QVBoxLayout(process_card)
        process_layout.setContentsMargins(18, 18, 18, 18)
        process_layout.setSpacing(12)

        titulo = QLabel("Processar fotos")
        titulo.setStyleSheet("font-size: 20px; font-weight: 800;")
        process_layout.addWidget(titulo)

        self.status = QLabel("Selecione as fotos para comecar.")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        process_layout.addWidget(self.status)

        self.drop_zone = DropZone(self.adicionar_imagens)
        process_layout.addWidget(self.drop_zone)

        botoes = QHBoxLayout()

        self.botao_fotos = QPushButton("Selecionar fotos")
        self.botao_fotos.setObjectName("PrimaryButton")
        self.botao_fotos.clicked.connect(self.selecionar_fotos)
        botoes.addWidget(self.botao_fotos)

        self.botao_saida = QPushButton("Escolher saida")
        self.botao_saida.clicked.connect(self.escolher_saida)
        botoes.addWidget(self.botao_saida)

        self.botao_processar = QPushButton("Processar")
        self.botao_processar.clicked.connect(self.iniciar_processamento)
        botoes.addWidget(self.botao_processar)

        self.botao_resultado = QPushButton("Abrir resultado")
        self.botao_resultado.clicked.connect(self.abrir_resultado)
        botoes.addWidget(self.botao_resultado)

        process_layout.addLayout(botoes)

        self.resumo = QLabel("")
        self.resumo.setObjectName("Muted")
        self.resumo.setWordWrap(True)
        process_layout.addWidget(self.resumo)

        self.contador = QLabel("0 de 0 fotos processadas")
        self.contador.setStyleSheet("font-size: 16px; font-weight: 900;")
        process_layout.addWidget(self.contador)

        self.progresso = QProgressBar()
        self.progresso.setRange(0, 100)
        self.progresso.setValue(0)
        process_layout.addWidget(self.progresso)

        topo.addWidget(process_card, 0, 0, 2, 1)

        saida_card = QFrame()
        saida_card.setObjectName("Card")
        saida_layout = QVBoxLayout(saida_card)
        saida_layout.setContentsMargins(18, 18, 18, 18)

        saida_titulo = QLabel("Pasta de saida")
        saida_titulo.setStyleSheet("font-size: 18px; font-weight: 900;")
        saida_layout.addWidget(saida_titulo)

        self.process_saida_label = QLabel(str(self.pasta_saida))
        self.process_saida_label.setObjectName("Muted")
        self.process_saida_label.setWordWrap(True)
        saida_layout.addWidget(self.process_saida_label)

        alterar = QPushButton("Alterar pasta")
        alterar.clicked.connect(self.escolher_saida)
        saida_layout.addWidget(alterar)
        saida_layout.addStretch(1)

        topo.addWidget(saida_card, 0, 1)

        logs_card = QFrame()
        logs_card.setObjectName("Card")
        logs_layout = QVBoxLayout(logs_card)
        logs_layout.setContentsMargins(18, 18, 18, 18)
        logs_layout.setSpacing(10)

        logs_header = QHBoxLayout()
        logs_titulo = QLabel("Logs recentes")
        logs_titulo.setStyleSheet("font-size: 18px; font-weight: 900;")
        logs_header.addWidget(logs_titulo, 1)

        limpar = QPushButton("Limpar logs")
        limpar.clicked.connect(self.limpar_log)
        logs_header.addWidget(limpar)
        logs_layout.addLayout(logs_header)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        logs_layout.addWidget(self.log, 1)

        topo.addWidget(logs_card, 1, 1)
        topo.setColumnStretch(0, 2)
        topo.setColumnStretch(1, 1)

        layout.addLayout(topo, 1)
        return page

    def criar_subscription_page(self):
        page = QFrame()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        grid = QGridLayout()
        grid.setSpacing(14)

        self.ass_company = make_card("Empresa", "--")
        self.ass_plan = make_card("Plano", "--")
        self.ass_status = make_card("Status", "--")
        self.ass_period = make_card("Periodo", "--")
        self.ass_limit = make_card("Limite mensal", "--")
        self.ass_used = make_card("Usadas", "--")
        self.ass_remaining = make_card("Restantes", "--")

        cards = (
            self.ass_company,
            self.ass_plan,
            self.ass_status,
            self.ass_period,
            self.ass_limit,
            self.ass_used,
            self.ass_remaining,
        )
        for indice, card in enumerate(cards):
            grid.addWidget(card, indice // 3, indice % 3)

        layout.addLayout(grid)

        self.botao_atualizar_plano = QPushButton("Atualizar plano")
        self.botao_atualizar_plano.setObjectName("PrimaryButton")
        self.botao_atualizar_plano.clicked.connect(
            lambda: self.atualizar_assinatura_backend(mostrar_erro=True)
        )
        layout.addWidget(self.botao_atualizar_plano)
        layout.addStretch(1)
        return page

    def criar_settings_page(self):
        page = QFrame()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        self.settings_saida_card = make_card("Pasta de saida", str(self.pasta_saida))
        layout.addWidget(self.settings_saida_card)

        self.settings_backend_card = make_card("Backend", API_BASE_URL)
        layout.addWidget(self.settings_backend_card)

        self.settings_version_card = make_card("Versao do app", VERSION)
        layout.addWidget(self.settings_version_card)

        alterar = QPushButton("Alterar pasta de saida")
        alterar.clicked.connect(self.escolher_saida)
        layout.addWidget(alterar)
        layout.addStretch(1)
        return page

    def navegar(self, page_key):
        if not hasattr(self, "pages") or page_key not in self.pages:
            return

        self.content_stack.setCurrentWidget(self.pages[page_key])
        titulos = {
            "dashboard": "Dashboard",
            "processar": "Processar fotos",
            "assinatura": "Assinatura",
            "configuracoes": "Configuracoes",
        }
        self.header_title.setText(titulos[page_key])
        for chave, botao in self.sidebar_buttons.items():
            botao.definir_ativo(chave == page_key)

    def detalhe_resposta_backend(self, resposta):
        try:
            dados = resposta.json()
        except ValueError:
            return resposta.text or f"HTTP {resposta.status_code}"

        detalhe = dados.get("detail", dados)
        if isinstance(detalhe, list):
            mensagens = []
            for item in detalhe:
                if isinstance(item, dict):
                    mensagens.append(str(item.get("msg", item)))
                else:
                    mensagens.append(str(item))
            return "; ".join(mensagens)

        return str(detalhe)

    def cabecalhos_backend(self):
        return {"Authorization": f"Bearer {self.api_token}"}

    def fazer_login(self):
        email, senha = self.login_page.credenciais()
        self.login_page.limpar_erro()

        if email == "":
            self.login_page.definir_erro("Informe o e-mail.")
            return False

        if senha == "":
            self.login_page.definir_erro("Informe a senha.")
            return False

        self.login_page.definir_carregando(True)
        QApplication.processEvents()

        try:
            resposta = requests.post(
                f"{API_BASE_URL}/auth/login",
                json={"email": email, "password": senha},
                timeout=10,
            )
            if not resposta.ok:
                self.login_page.definir_erro(
                    f"Login falhou.\n\n{self.detalhe_resposta_backend(resposta)}"
                )
                return False

            dados = resposta.json()
            self.api_token = dados["access_token"]
            self.usuario_logado = email

            if not self.atualizar_assinatura_backend(mostrar_erro=False):
                self.login_page.definir_erro("Login feito, mas nao foi possivel carregar o plano.")
                return False

            self.login_page.campo_senha.clear()
            self.stack.setCurrentWidget(self.tela_principal)
            self.navegar("dashboard")
            self.status.setText("Selecione as fotos para comecar.")
            self.status.setStyleSheet("")
            return True
        except requests.RequestException as erro:
            self.login_page.definir_erro(
                f"Nao foi possivel conectar ao backend.\n\n{API_BASE_URL}\n\n{erro}"
            )
            return False
        finally:
            self.login_page.definir_carregando(False)

    def atualizar_assinatura_backend(self, mostrar_erro=True):
        if not self.api_token:
            if mostrar_erro:
                QMessageBox.warning(self, "StoneTag", "Faca login antes de consultar o plano.")
            self.assinatura = None
            self.atualizar_label_conta()
            return False

        try:
            resposta = requests.get(
                f"{API_BASE_URL}/subscription/status",
                headers=self.cabecalhos_backend(),
                timeout=10,
            )
            if not resposta.ok:
                if resposta.status_code == 401:
                    self.api_token = ""
                    self.usuario_logado = ""
                    self.assinatura = None
                    self.stack.setCurrentWidget(self.login_page)
                    self.login_page.definir_erro("Sessao expirada. Entre novamente.")
                if mostrar_erro:
                    QMessageBox.warning(
                        self,
                        "StoneTag",
                        f"Nao foi possivel consultar o plano.\n\n{self.detalhe_resposta_backend(resposta)}",
                    )
                self.atualizar_label_conta()
                return False

            self.assinatura = resposta.json()
            self.atualizar_label_conta()
            return True
        except requests.RequestException as erro:
            if mostrar_erro:
                QMessageBox.critical(
                    self,
                    "StoneTag",
                    f"Nao foi possivel conectar ao backend.\n\n{API_BASE_URL}\n\n{erro}",
                )
            self.atualizar_label_conta()
            return False

    def atualizar_label_conta(self):
        if not self.api_token:
            self.label_conta.setText("Conta nao carregada.")
            self.header_usage_label.setText("")
            self.plan_badge.setText("Plano")
            self.status_badge.setText("Status")
            self.status_badge.setObjectName("WarningBadge")
            self.sidebar_user_label.setText("Usuario")
            self.sidebar_email_label.setText("Nao conectado")
            self.sidebar_plan_label.setText("Plano nao carregado")
            return

        if not self.assinatura:
            self.label_conta.setText(f"Conectado: {self.usuario_logado} | plano nao carregado")
            self.sidebar_user_label.setText("Usuario")
            self.sidebar_email_label.setText(self.usuario_logado)
            self.sidebar_plan_label.setText("Plano nao carregado")
            return

        usado = self.assinatura.get("used_images", 0)
        limite = self.assinatura.get("monthly_image_limit", 0)
        restante = self.assinatura.get("remaining_images", 0)
        empresa = self.assinatura.get("company_name", "Empresa")
        plano = self.assinatura.get("plan_name", "Plano")
        status = self.assinatura.get("status", "unknown")
        self.label_conta.setText(f"{empresa} | {self.usuario_logado}")
        self.header_usage_label.setText(f"{usado}/{limite} imagens usadas")
        self.plan_badge.setText(f"Plano {plano}")
        self.status_badge.setText("Assinatura ativa" if status == "active" else status)
        self.status_badge.setObjectName("SuccessBadge" if status == "active" else "WarningBadge")
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)

        self.sidebar_user_label.setText(empresa)
        self.sidebar_email_label.setText(self.usuario_logado)
        self.sidebar_plan_label.setText(f"{plano} | {usado}/{limite} imagens")

        self.card_plano.value_label.setText(str(plano))
        self.card_plano.subtitle_label.setText(empresa)
        self.card_usadas.value_label.setText(str(usado))
        self.card_usadas.subtitle_label.setText(self.assinatura.get("period", "Periodo atual"))
        self.card_restantes.value_label.setText(str(restante))
        self.card_restantes.subtitle_label.setText(f"Limite mensal: {limite}")
        self.card_status.value_label.setText(str(status))
        self.card_status.subtitle_label.setText("Pronto para processar" if status == "active" else "Verifique assinatura")

        self.ass_company.value_label.setText(str(empresa))
        self.ass_plan.value_label.setText(str(plano))
        self.ass_status.value_label.setText(str(status))
        self.ass_period.value_label.setText(str(self.assinatura.get("period", "--")))
        self.ass_limit.value_label.setText(str(limite))
        self.ass_used.value_label.setText(str(usado))
        self.ass_remaining.value_label.setText(str(restante))

    def validar_licenca_para_processar(self):
        if not self.api_token:
            self.stack.setCurrentWidget(self.login_page)
            self.login_page.definir_erro("Entre na conta antes de processar imagens.")
            return False

        if not self.atualizar_assinatura_backend(mostrar_erro=True):
            return False

        status = self.assinatura.get("status")
        restantes = int(self.assinatura.get("remaining_images", 0))

        if status != "active":
            QMessageBox.warning(self, "StoneTag", f"Plano nao esta ativo: {status}")
            return False

        if restantes < len(self.imagens):
            QMessageBox.warning(
                self,
                "StoneTag",
                f"Seu plano tem {restantes} imagem(ns) restante(s), mas {len(self.imagens)} foram selecionadas.",
            )
            return False

        return True

    def sair(self):
        if self.processando:
            return

        self.api_token = ""
        self.usuario_logado = ""
        self.assinatura = None
        self.atualizar_label_conta()
        self.login_page.limpar_erro()
        self.login_page.campo_senha.clear()
        self.stack.setCurrentWidget(self.login_page)
        self.login_page.campo_email.setFocus()

    def extrair_codigo_backend(self, imagem):
        if not self.api_token:
            raise RuntimeError("Login nao realizado.")

        imagem = Path(imagem)
        with imagem.open("rb") as arquivo:
            resposta = requests.post(
                f"{API_BASE_URL}/extract",
                headers=self.cabecalhos_backend(),
                files={"image": (imagem.name, arquivo, "application/octet-stream")},
                timeout=180,
            )

        if not resposta.ok:
            raise RuntimeError(self.detalhe_resposta_backend(resposta))

        dados = resposta.json()
        codigo = limpar_codigo(str(dados.get("codigo", "")))
        if codigo == "":
            raise RuntimeError("Codigo vazio retornado pelo backend.")

        return codigo, dados

    def adicionar_imagens(self, arquivos):
        if not arquivos:
            return

        novas = []
        caminhos_atuais = {imagem.resolve() for imagem in self.imagens}

        for arquivo in arquivos:
            caminho = Path(arquivo)
            if caminho.suffix.lower() not in EXTENSOES:
                continue
            if caminho.resolve() in caminhos_atuais:
                continue
            novas.append(caminho)
            caminhos_atuais.add(caminho.resolve())

        self.imagens.extend(novas)
        if novas and not self.processando:
            self.total_fotos = len(self.imagens)
            self.fotos_processadas = 0
            self.atualizar_progresso()
            self.status.setText("Fotos selecionadas. Pronto para processar.")
            self.status.setStyleSheet("font-size: 14px; color: #ffffff;")

        self.escrever_log(f"{len(novas)} foto(s) adicionada(s).\n")
        self.atualizar_resumo()

    def selecionar_fotos(self):
        arquivos, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecionar fotos",
            "",
            "Imagens (*.jpg *.jpeg *.png);;Todos os arquivos (*.*)",
        )
        self.adicionar_imagens(arquivos)

    def escolher_saida(self):
        pasta = QFileDialog.getExistingDirectory(
            self,
            "Escolher pasta de saída",
            str(self.pasta_saida.parent),
        )

        if not pasta:
            return

        self.pasta_saida = Path(pasta)
        self.atualizar_resumo()

    def iniciar_processamento(self):
        if self.processando:
            return

        if not self.imagens:
            QMessageBox.warning(self, "StoneTag", "Selecione pelo menos uma foto.")
            return

        if not self.validar_licenca_para_processar():
            return

        self.limpar_log()
        self.processando = True
        self.total_fotos = len(self.imagens)
        self.fotos_processadas = 0
        self.atualizar_progresso()
        self.alternar_botoes(False)
        self.status.setText("Processando fotos...")
        self.status.setStyleSheet("font-size: 14px; font-weight: 700; color: #ffffff;")

        thread = threading.Thread(target=self.processar_imagens, daemon=True)
        thread.start()

    def processar_imagens(self):
        salvas = 0
        duplicadas = 0
        codigos_processados = set()

        try:
            writer = QueueWriter(self.fila)
            with redirect_stdout(writer), redirect_stderr(writer):
                self.pasta_saida.mkdir(parents=True, exist_ok=True)

                with tempfile.TemporaryDirectory(prefix="stonetag_") as pasta_temporaria:
                    pasta_rotacionadas = Path(pasta_temporaria) / "rotacionadas"

                    print(f"{len(self.imagens)} foto(s) selecionada(s).")
                    print(f"Saída: {self.pasta_saida}\n")

                    total = len(self.imagens)

                    for indice, imagem in enumerate(self.imagens, start=1):
                        self.fila.put(("status", f"Processando {indice} de {total}: {imagem.name}"))
                        print(f"[{indice}/{total}] {imagem.name}")
                        caminho_corrigido = corrigir_orientacao(
                            str(imagem),
                            pasta_saida=pasta_rotacionadas,
                        )

                        try:
                            codigo, dados_uso = self.extrair_codigo_backend(caminho_corrigido)
                            self.fila.put(("uso", dados_uso))
                        except Exception as erro:
                            print(f"Nao foi possivel renomear esta foto: {erro}\n")
                            self.fila.put(("progress", (indice, total)))
                            continue

                        if codigo in codigos_processados:
                            print(f"Codigo encontrado: {codigo}")
                            print("Codigo ja processado, nao vou salvar outra copia.")
                            duplicadas += 1
                        else:
                            caminho_salvo = salvar_com_nome(caminho_corrigido, codigo, self.pasta_saida)
                            print(f"Codigo encontrado: {codigo}")
                            print(f"Salvo em: {caminho_salvo}")
                            salvas += 1
                            codigos_processados.add(codigo)

                        print()
                        self.fila.put(("progress", (indice, total)))

                self.fila.put(("concluido", (salvas, duplicadas, len(self.imagens))))
        except Exception as erro:
            self.fila.put(("erro", str(erro)))
        finally:
            self.fila.put(("finalizado", None))

    def processar_fila(self):
        while True:
            try:
                tipo, valor = self.fila.get_nowait()
            except Empty:
                break

            if tipo == "log":
                self.escrever_log(valor)
            elif tipo == "status":
                self.status.setText(valor)
            elif tipo == "progress":
                concluidas, total = valor
                self.fotos_processadas = concluidas
                self.total_fotos = total
                self.atualizar_progresso()
            elif tipo == "uso":
                if self.assinatura is None:
                    self.assinatura = {}
                for chave in ("used_images", "remaining_images", "monthly_image_limit"):
                    if chave in valor:
                        self.assinatura[chave] = valor[chave]
                self.atualizar_label_conta()
            elif tipo == "concluido":
                salvas, duplicadas, total = valor
                self.fotos_processadas = total
                self.total_fotos = total
                self.atualizar_progresso()
                self.status.setText(
                    f"PROCESSAMENTO CONCLUÍDO: {salvas} salva(s), {duplicadas} duplicada(s)."
                )
                self.status.setStyleSheet(
                    "font-size: 16px; font-weight: 800; color: #ffffff; "
                    "background-color: #15803d; padding: 8px;"
                )
                QMessageBox.information(
                    self,
                    "StoneTag",
                    f"Processamento concluído.\n\n{salvas} imagem(ns) salva(s).\n{duplicadas} duplicada(s).",
                )
            elif tipo == "erro":
                self.status.setText("Erro durante o processamento.")
                self.status.setStyleSheet(
                    "font-size: 16px; font-weight: 800; color: #ffffff; "
                    "background-color: #b91c1c; padding: 8px;"
                )
                QMessageBox.critical(self, "StoneTag", valor)
            elif tipo == "finalizado":
                self.processando = False
                self.alternar_botoes(True)
            elif tipo == "update":
                self.banner_update.setText(f"Nova versao {valor} disponivel - clique para baixar")
                self.banner_update.setVisible(True)

    def atualizar_resumo(self):
        texto = f"{len(self.imagens)} foto(s) selecionada(s) | Saida: {self.pasta_saida}"
        self.resumo.setText(texto)
        if hasattr(self, "process_saida_label"):
            self.process_saida_label.setText(str(self.pasta_saida))
        if hasattr(self, "settings_saida_card"):
            self.settings_saida_card.value_label.setText(str(self.pasta_saida))

    def atualizar_progresso(self):
        percentual = 0
        if self.total_fotos > 0:
            percentual = int((self.fotos_processadas / self.total_fotos) * 100)
        self.progresso.setValue(percentual)
        self.contador.setText(
            f"{self.fotos_processadas} de {self.total_fotos} fotos processadas"
        )

    def escrever_log(self, texto):
        cursor = self.log.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(texto)
        self.log.setTextCursor(cursor)
        self.log.ensureCursorVisible()

    def limpar_log(self):
        self.log.clear()

    def alternar_botoes(self, ativo):
        self.botao_fotos.setEnabled(ativo)
        self.botao_saida.setEnabled(ativo)
        self.botao_processar.setEnabled(ativo)
        self.botao_resultado.setEnabled(ativo)
        self.botao_atualizar_plano.setEnabled(ativo)
        self.botao_sair.setEnabled(ativo)

    def _on_update_disponivel(self, nova_versao):
        """Chamado pela thread de update — usa fila para atualizar UI com segurança."""
        self.fila.put(("update", nova_versao))

    def abrir_resultado(self):
        self.pasta_saida.mkdir(parents=True, exist_ok=True)
        os.startfile(self.pasta_saida.resolve())

    def closeEvent(self, event):
        if self.processando:
            resposta = QMessageBox.question(
                self,
                "Fechar StoneTag",
                "O processamento ainda está em andamento.\n\nDeseja fechar e interromper agora?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if resposta != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

        event.accept()
        os._exit(0)


def run() -> int:
    app = QApplication(sys.argv)
    icone = icone_aplicativo()
    if not icone.isNull():
        app.setWindowIcon(icone)
    app.setFont(QFont("Segoe UI", 10))
    app.setQuitOnLastWindowClosed(True)
    app.lastWindowClosed.connect(lambda: os._exit(0))
    janela = StoneTagApp()
    janela.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
