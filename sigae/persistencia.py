import json
import os


class ArmazenamentoJSON:
    def __init__(self, caminho):
        self.caminho = caminho
        pasta = os.path.dirname(os.path.abspath(caminho))
        os.makedirs(pasta, exist_ok=True)

    def carregar(self, sistema):
        if not os.path.exists(self.caminho):
            return False
        with open(self.caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        sistema.carregar_dict(dados)
        return True

    def salvar(self, sistema):
        tmp = self.caminho + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(sistema.para_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.caminho)

