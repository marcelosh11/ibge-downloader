
# -*- coding: utf-8 -*-

"""
Catálogo de dados geográficos oficiais do IBGE.
IBGE Downloader - QGIS
"""

# Diretórios oficiais do IBGE

URL_IBGE = "https://geoftp.ibge.gov.br/"

URL_MALHAS = (
    URL_IBGE
    + "organizacao_do_territorio/malhas_territoriais/"
)

URL_CARTOGRAFIA = (
    URL_IBGE
    + "cartas_e_mapas/bases_cartograficas_continuas/"
)

URL_API = (
    "https://servicodados.ibge.gov.br/api/v1/"
)

# Catálogo de produtos

CATALOGO = {
    "Malha municipal": {
        "categoria": "territorial",
        "codigo": "municipios"
    },
    "Malha estadual": {
        "categoria": "territorial",
        "codigo": "estados"
    },
    "Limite do Brasil": {
        "categoria": "territorial",
        "codigo": "brasil"
    },
    "Distritos": {
        "categoria": "territorial",
        "codigo": "distritos"
    },
    "Subdistritos": {
        "categoria": "territorial",
        "codigo": "subdistritos"
    },
    "Bairros": {
        "categoria": "territorial",
        "codigo": "bairros"
    },
    "Setores censitários": {
        "categoria": "territorial",
        "codigo": "setores"
    },
    "Regiões geográficas imediatas": {
        "categoria": "territorial",
        "codigo": "regioes_imediatas"
    },
    "Regiões geográficas intermediárias": {
        "categoria": "territorial",
        "codigo": "regioes_intermediarias"
    }
}

# Produtos temáticos previstos

PRODUTOS_TEMATICOS = [
    "Rodovias",
    "Ferrovias",
    "Aeroportos e aeródromos",
    "Portos",
    "Hidrovias",
    "Rios e cursos d'água",
    "Massas d'água",
    "Barragens",
    "Ilhas",
    "Pontes",
    "Áreas edificadas",
    "Localidades",
    "Biomas",
    "Vegetação",
    "Solos",
    "Relevo",
    "Usinas de energia",
    "Linhas de transmissão",
    "Base Cartográfica Contínua - BC250"
]

for produto in PRODUTOS_TEMATICOS:
    CATALOGO[produto] = {
        "categoria": "tematico",
        "codigo": None
    }


def listar_produtos():
    return list(CATALOGO.keys())


def obter_produto(nome):
    return CATALOGO.get(nome)


def produto_tematico(nome):
    produto = obter_produto(nome)

    if produto is None:
        return False

    return produto["categoria"] == "tematico"
