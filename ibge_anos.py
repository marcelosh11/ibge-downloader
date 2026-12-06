
# -*- coding: utf-8 -*-

"""
IBGE Downloader
Consulta dos anos disponíveis no servidor do IBGE.
"""

import re

from html.parser import HTMLParser
from urllib.parse import unquote

from qgis.PyQt.QtCore import QObject, QUrl, pyqtSignal
from qgis.PyQt.QtNetwork import QNetworkRequest
from qgis.core import QgsNetworkAccessManager

from .ibge_catalogo import URL_MALHAS


URL_MUNICIPIOS = (
    URL_MALHAS + "malhas_municipais/"
)

URL_SETORES = (
    URL_MALHAS
    + "malhas_de_setores_censitarios__divisoes_intramunicipais/"
)


class LeitorDiretorios(HTMLParser):

    def __init__(self):
        super().__init__()
        self.diretorios = []

    def handle_starttag(self, tag, attrs):

        if tag != "a":
            return

        for nome, valor in attrs:

            if nome == "href" and valor:

                caminho = unquote(valor)

                if caminho.endswith("/"):
                    self.diretorios.append(caminho)


class IBGEAnos(QObject):

    anos_carregados = pyqtSignal(str, list)
    erro = pyqtSignal(str, str)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.cache = {}

        self.manager = QgsNetworkAccessManager.instance()

    def obter_diretorio(self, produto):

        if produto == "Malha municipal":
            return URL_MUNICIPIOS

        if produto == "Setores censitários":
            return URL_SETORES

        return None

    def buscar_anos(self, produto):

        if produto in self.cache:

            self.anos_carregados.emit(
                produto,
                self.cache[produto]
            )

            return

        url = self.obter_diretorio(produto)

        if url is None:

            self.erro.emit(
                produto,
                "Catálogo de anos ainda não configurado."
            )

            return

        requisicao = QNetworkRequest(QUrl(url))

        resposta = self.manager.get(requisicao)

        resposta.finished.connect(
            lambda: self.processar_resposta(
                produto,
                resposta
            )
        )

    def processar_resposta(self, produto, resposta):

        try:

            if resposta.error():

                raise RuntimeError(
                    resposta.errorString()
                )

            conteudo = bytes(
                resposta.readAll()
            ).decode("utf-8", errors="replace")

            leitor = LeitorDiretorios()
            leitor.feed(conteudo)

            anos = set()

            for diretorio in leitor.diretorios:

                nome = diretorio.rstrip("/").split("/")[-1]

                if produto == "Malha municipal":

                    resultado = re.fullmatch(
                        r"municipio_(\d{4})",
                        nome
                    )

                else:

                    resultado = re.fullmatch(
                        r"(?:censo_)?(\d{4})",
                        nome
                    )

                if resultado:

                    ano = int(resultado.group(1))
                    anos.add(ano)

            anos = sorted(anos, reverse=True)

            if not anos:

                raise RuntimeError(
                    "Nenhum ano encontrado no servidor."
                )

            self.cache[produto] = anos

            self.anos_carregados.emit(
                produto,
                anos
            )

        except Exception as erro:

            self.erro.emit(
                produto,
                str(erro)
            )

        finally:

            resposta.deleteLater()
