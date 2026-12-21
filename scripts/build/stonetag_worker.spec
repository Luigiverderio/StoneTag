# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

PROJECT_ROOT = Path(SPECPATH).parents[1]

# Garante que o pacote 'worker' seja importavel durante a analise do PyInstaller.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _find_tesseract_dir():
    """Procura a instalacao do Tesseract-OCR para empacotar com o worker.

    Pode ser sobrescrito com a variavel de ambiente TESSERACT_DIR.
    """
    candidates = []
    env_dir = os.environ.get("TESSERACT_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates += [
        Path("C:/Program Files/Tesseract-OCR"),
        Path("C:/Program Files (x86)/Tesseract-OCR"),
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


_tesseract_dir = _find_tesseract_dir()
if _tesseract_dir is not None:
    _datas = [(str(_tesseract_dir), "tesseract")]
    print(f"[stonetag_worker.spec] Tesseract encontrado em: {_tesseract_dir}")
else:
    _datas = []
    print(
        "[stonetag_worker.spec] AVISO: Tesseract-OCR nao encontrado. "
        "Worker sera compilado SEM OCR empacotado. "
        "Defina TESSERACT_DIR se ele estiver em outro caminho."
    )

a = Analysis(
    [str(PROJECT_ROOT / 'scripts' / 'build' / 'worker_entry.py')],
    pathex=[str(PROJECT_ROOT)],
    binaries=[],
    datas=_datas,
    hiddenimports=collect_submodules('worker'),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'PySide6', 'PyQt5'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='stonetag-worker',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
