"""Ponto de entrada do worker para o build com PyInstaller.

Usa import ABSOLUTO (worker.stonetag_worker.main). O executavel gerado roda
sem pacote pai, entao um import relativo (from .main import main) quebraria com
"attempted relative import with no known parent package". O __main__.py do
pacote continua existindo para o modo dev (python -m worker.stonetag_worker).
"""
import sys

from worker.stonetag_worker.main import main

if __name__ == "__main__":
    sys.exit(main())
