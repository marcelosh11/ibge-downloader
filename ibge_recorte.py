
# -*- coding: utf-8 -*-

from pathlib import Path
from uuid import uuid4

import processing

from qgis.core import (
    QgsVectorLayer,
    QgsFeatureRequest,
    QgsExpression,
    QgsProcessingContext,
    QgsProcessingFeedback,
    QgsProject
)


def criar_mascara(
    arquivo_limite,
    codigo_uf=None,
    codigo_municipio=None
):

    camada = QgsVectorLayer(
        str(arquivo_limite),
        "Limite territorial",
        "ogr"
    )

    if not camada.isValid():
        raise RuntimeError(
            "Camada de limite territorial inválida."
        )

    campos = camada.fields().names()

    if codigo_municipio is not None:

        campo = "CD_MUN"
        codigo = str(codigo_municipio)

    elif codigo_uf is not None:

        campo = "CD_UF"
        codigo = str(codigo_uf)

    else:

        raise ValueError(
            "Informe o código do estado ou município."
        )

    if campo not in campos:

        raise RuntimeError(
            f"Campo {campo} não encontrado na malha."
        )

    expressao = (
        f'to_string("{campo}") = '
        + QgsExpression.quotedString(codigo)
    )

    mascara = camada.materialize(
        QgsFeatureRequest().setFilterExpression(
            expressao
        )
    )

    if mascara.featureCount() == 0:

        raise RuntimeError(
            f"Limite territorial não encontrado: {codigo}"
        )

    return mascara


def recortar_camada(
    arquivo,
    mascara,
    pasta_destino,
    identificador
):

    caminho = Path(arquivo)

    camada = QgsVectorLayer(
        str(caminho),
        caminho.stem,
        "ogr"
    )

    if not camada.isValid():

        raise RuntimeError(
            f"Camada inválida: {caminho.name}"
        )

    if not camada.crs().isValid():

        raise RuntimeError(
            "A camada de origem possui SRC inválido."
        )

    if not mascara.crs().isValid():

        raise RuntimeError(
            "A máscara possui SRC inválido."
        )

    contexto = QgsProcessingContext()

    contexto.setProject(
        QgsProject.instance()
    )

    feedback = QgsProcessingFeedback()

    pasta = Path(pasta_destino)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    # Corrigir geometrias da máscara

    mascara_corrigida = processing.run(
        "native:fixgeometries",
        {
            "INPUT": mascara,
            "OUTPUT": "memory:"
        },
        context=contexto,
        feedback=feedback
    )["OUTPUT"]

    # Unificar os limites territoriais

    mascara_unificada = processing.run(
        "native:dissolve",
        {
            "INPUT": mascara_corrigida,
            "FIELD": [],
            "OUTPUT": "memory:"
        },
        context=contexto,
        feedback=feedback
    )["OUTPUT"]

    # Compatibilizar os SRCs

    if mascara_unificada.crs() != camada.crs():

        mascara_unificada = processing.run(
            "native:reprojectlayer",
            {
                "INPUT": mascara_unificada,
                "TARGET_CRS": camada.crs(),
                "OUTPUT": "memory:"
            },
            context=contexto,
            feedback=feedback
        )["OUTPUT"]

    # Corrigir geometrias da camada original

    camada_corrigida = processing.run(
        "native:fixgeometries",
        {
            "INPUT": camada,
            "OUTPUT": "memory:"
        },
        context=contexto,
        feedback=feedback
    )["OUTPUT"]

    # Definir arquivo de saída

    destino = pasta / (
        f"{caminho.stem}_{identificador}.gpkg"
    )

    if destino.exists():

        destino = pasta / (
            f"{caminho.stem}_{identificador}_"
            f"{uuid4().hex[:8]}.gpkg"
        )

    # Executar o recorte

    resultado = processing.run(
        "native:clip",
        {
            "INPUT": camada_corrigida,
            "OVERLAY": mascara_unificada,
            "OUTPUT": str(destino)
        },
        context=contexto,
        feedback=feedback
    )

    saida = QgsVectorLayer(
        str(destino),
        destino.stem,
        "ogr"
    )

    if not saida.isValid():

        raise RuntimeError(
            "O resultado do recorte é inválido."
        )

    return resultado["OUTPUT"]


def recortar_camadas(
    arquivos,
    arquivo_limite,
    pasta_destino,
    codigo_uf=None,
    codigo_municipio=None
):

    mascara = criar_mascara(
        arquivo_limite,
        codigo_uf,
        codigo_municipio
    )

    identificador = (
        str(codigo_municipio)
        if codigo_municipio is not None
        else str(codigo_uf)
    )

    camadas_recortadas = []
    erros = []

    for arquivo in arquivos:

        try:

            resultado = recortar_camada(
                arquivo,
                mascara,
                pasta_destino,
                identificador
            )

            camadas_recortadas.append(
                resultado
            )

        except Exception as erro:

            erros.append(
                f"{arquivo}: {erro}"
            )

    return {
        "camadas": camadas_recortadas,
        "quantidade": len(camadas_recortadas),
        "erros": erros
    }
