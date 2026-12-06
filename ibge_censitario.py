
import re
from urllib.parse import urljoin

from .ibge_arquivos import listar_diretorio, nome_arquivo


BASE_CENSITARIA = (
    "https://geoftp.ibge.gov.br/"
    "organizacao_do_territorio/"
    "malhas_territoriais/"
    "malhas_de_setores_censitarios__divisoes_intramunicipais/"
)


TIPOS_CENSITARIOS = {
    "setores": "setores",
    "setores_censitarios": "setores",
    "distritos": "distritos",
    "subdistritos": "subdistritos",
    "bairros": "bairros",
}


UFS_VALIDAS = {
    "AC", "AL", "AP", "AM", "BA",
    "CE", "DF", "ES", "GO", "MA",
    "MT", "MS", "MG", "PA", "PB",
    "PR", "PE", "PI", "RJ", "RN",
    "RS", "RO", "RR", "SC", "SP",
    "SE", "TO"
}


def localizar_malha_censitaria(tipo, ano, uf=None):

    tipo = str(tipo).strip().lower()
    ano = int(ano)

    if tipo not in TIPOS_CENSITARIOS:
        raise ValueError(
            f"Tipo censitário inválido: {tipo}"
        )

    if ano != 2022:
        raise ValueError(
            f"O ano {ano} ainda não está implementado "
            "para este produto censitário."
        )

    sigla = (
        "BR" if uf is None
        else str(uf).strip().upper()
    )

    if sigla != "BR" and sigla not in UFS_VALIDAS:
        raise ValueError(
            f"UF inválida: {sigla}"
        )

    produto = TIPOS_CENSITARIOS[tipo]

    cobertura = (
        "BR" if sigla == "BR" else "UF"
    )

    diretorio = urljoin(
        BASE_CENSITARIA,
        f"censo_{ano}/{produto}/shp/{cobertura}/"
    )

    alvo = (
        f"{sigla}_{produto}_CD{ano}.zip"
    ).casefold()

    links = listar_diretorio(diretorio)

    for link in links:

        nome = nome_arquivo(link).casefold()

        if nome == alvo:
            return link

    raise RuntimeError(
        f"Arquivo {alvo} não encontrado "
        "no servidor do IBGE."
    )


def listar_anos_censitarios(tipo):

    tipo = str(tipo).strip().lower()

    if tipo not in TIPOS_CENSITARIOS:
        raise ValueError(
            f"Tipo censitário inválido: {tipo}"
        )

    produto = TIPOS_CENSITARIOS[tipo]

    anos = set()

    for link in listar_diretorio(BASE_CENSITARIA):

        if not link.endswith("/"):
            continue

        nome = nome_arquivo(link).casefold()

        resultado = re.fullmatch(
            r"censo_(\d{4})",
            nome
        )

        if not resultado:
            continue

        ano = int(resultado.group(1))

        if ano != 2022:
            continue

        for item in listar_diretorio(link):

            if (
                item.endswith("/")
                and nome_arquivo(item).casefold() == produto
            ):
                anos.add(ano)
                break

    return sorted(anos, reverse=True)
