# -*- coding: utf-8 -*-

import zipfile
import shutil

from pathlib import Path
from tempfile import mkdtemp


def localizar_camadas(pasta):

    pasta = Path(pasta)

    extensoes = {".shp", ".gpkg"}

    camadas = [
        str(arquivo)
        for arquivo in pasta.rglob("*")
        if arquivo.is_file()
        and arquivo.suffix.lower() in extensoes
    ]

    return sorted(camadas)


def extrair_arquivo(arquivo_zip, pasta_destino=None):

    arquivo_zip = Path(arquivo_zip)

    if not arquivo_zip.is_file():
        raise FileNotFoundError(
            "Arquivo ZIP não encontrado."
        )

    if not zipfile.is_zipfile(arquivo_zip):
        raise ValueError(
            "Arquivo ZIP inválido ou corrompido."
        )

    if pasta_destino is None:
        pasta_destino = arquivo_zip.parent

    pasta_destino = Path(pasta_destino)
    pasta_destino.mkdir(parents=True, exist_ok=True)

    pasta_extracao = pasta_destino / arquivo_zip.stem

    contador = 1

    while pasta_extracao.exists():
        pasta_extracao = (
            pasta_destino
            / f"{arquivo_zip.stem}_{contador}"
        )
        contador += 1

    pasta_temporaria = Path(
        mkdtemp(
            prefix="ibge_extracao_",
            dir=str(pasta_destino)
        )
    )

    try:

        with zipfile.ZipFile(arquivo_zip, "r") as zip_ref:

            raiz = pasta_temporaria.resolve()

            for membro in zip_ref.infolist():

                destino = (
                    raiz / membro.filename
                ).resolve()

                if not destino.is_relative_to(raiz):
                    raise ValueError(
                        "Caminho inseguro dentro do ZIP."
                    )

            zip_ref.extractall(pasta_temporaria)

        pasta_temporaria.rename(pasta_extracao)

    except Exception:

        shutil.rmtree(
            pasta_temporaria,
            ignore_errors=True
        )

        raise

    camadas = localizar_camadas(pasta_extracao)

    return {
        "pasta": str(pasta_extracao),
        "camadas": camadas
    }