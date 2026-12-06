# -*- coding: utf-8 -*-

from pathlib import Path

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsProviderRegistry,
    QgsMapLayerType
)

from qgis.utils import iface


def adicionar_camadas(arquivos, aproximar=True):

    projeto = QgsProject.instance()

    camadas_adicionadas = []
    erros = []

    for arquivo in arquivos:

        caminho = Path(arquivo)

        if not caminho.is_file():

            erros.append(
                f"Arquivo não encontrado: {caminho}"
            )

            continue

        extensao = caminho.suffix.lower()

        try:

            if extensao == ".shp":

                camada = QgsVectorLayer(
                    str(caminho),
                    caminho.stem,
                    "ogr"
                )

                if not camada.isValid():

                    erros.append(
                        f"Camada inválida: {caminho.name}"
                    )

                    continue

                projeto.addMapLayer(camada)
                camadas_adicionadas.append(camada)

            elif extensao == ".gpkg":

                detalhes = (
                    QgsProviderRegistry.instance()
                    .querySublayers(str(caminho))
                )

                for detalhe in detalhes:

                    if detalhe.type() != QgsMapLayerType.VectorLayer:
                        continue

                    camada = QgsVectorLayer(
                        detalhe.uri(),
                        detalhe.name(),
                        detalhe.providerKey()
                    )

                    if camada.isValid():

                        projeto.addMapLayer(camada)
                        camadas_adicionadas.append(camada)

                    else:

                        erros.append(
                            f"Camada inválida: {detalhe.name()}"
                        )

            else:

                erros.append(
                    f"Formato não suportado: {extensao}"
                )

        except Exception as erro:

            erros.append(
                f"{caminho.name}: {erro}"
            )

    if camadas_adicionadas and aproximar:

        iface.mapCanvas().zoomToFeatureExtent(
            camadas_adicionadas[0].extent()
        ) if (
            camadas_adicionadas[0].crs()
            == iface.mapCanvas().mapSettings().destinationCrs()
        ) else None

        iface.setActiveLayer(camadas_adicionadas[0])
        iface.zoomToActiveLayer()
        iface.mapCanvas().refresh()

    return {
        "camadas": camadas_adicionadas,
        "quantidade": len(camadas_adicionadas),
        "erros": erros
    }