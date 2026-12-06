
# -*- coding: utf-8 -*-

import json

from qgis.PyQt.QtCore import QObject, QUrl, pyqtSignal
from qgis.PyQt.QtNetwork import QNetworkRequest
from qgis.core import QgsNetworkAccessManager


class IBGEApi(QObject):

    municipios_carregados = pyqtSignal(int, list)
    erro = pyqtSignal(int, str)

    BASE_URL = (
        "https://servicodados.ibge.gov.br"
        "/api/v1/localidades"
    )

    def __init__(self, parent=None):
        super().__init__(parent)

        self.manager = QgsNetworkAccessManager.instance()
        self.cache = {}

    def buscar_municipios(self, codigo_uf):

        codigo_uf = int(codigo_uf)

        if codigo_uf in self.cache:

            self.municipios_carregados.emit(
                codigo_uf,
                self.cache[codigo_uf]
            )

            return

        url = (
            f"{self.BASE_URL}/estados/"
            f"{codigo_uf}/municipios"
            "?orderBy=nome"
        )

        request = QNetworkRequest(QUrl(url))

        resposta = self.manager.get(request)

        resposta.finished.connect(
            lambda: self.processar_resposta(
                codigo_uf, resposta
            )
        )

    def processar_resposta(self, codigo_uf, resposta):

        try:

            if resposta.error():

                raise RuntimeError(
                    resposta.errorString()
                )

            dados = json.loads(
                bytes(resposta.readAll()).decode("utf-8")
            )

            municipios = [
                (item["nome"], item["id"])
                for item in dados
            ]

            municipios.sort(
                key=lambda item: item[0].casefold()
            )

            self.cache[codigo_uf] = municipios

            self.municipios_carregados.emit(
                codigo_uf,
                municipios
            )

        except Exception as erro:

            self.erro.emit(
                codigo_uf,
                str(erro)
            )

        finally:

            resposta.deleteLater()
