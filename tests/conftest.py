import os
import sys

# permite rodar "pytest" da raiz do projeto sem instalar o pacote
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
