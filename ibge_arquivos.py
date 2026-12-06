# -*- coding: utf-8 -*-
"""Localização de arquivos ZIP em diretórios públicos do IBGE.
As funções de rede devem ser executadas em uma tarefa, fora da thread da interface.
"""
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
from http.client import HTTPSConnection
from contextlib import contextmanager

BASE_MALHAS = ('https://geoftp.ibge.gov.br/organizacao_do_territorio/'
               'malhas_territoriais/')


@contextmanager
def abrir_https_ibge(url, timeout=30):
    """Abre somente HTTPS no GeoFTP, inclusive em redirecionamentos."""
    for _ in range(6):
        partes = urlsplit(url)
        if (partes.scheme != 'https' or partes.hostname != 'geoftp.ibge.gov.br'
                or partes.username is not None or partes.password is not None
                or partes.port not in (None, 443)):
            raise ValueError('Endereço fora do servidor oficial GeoFTP.')
        caminho = partes.path or '/'
        if partes.query:
            caminho += '?' + partes.query
        conexao = HTTPSConnection('geoftp.ibge.gov.br', timeout=timeout)
        try:
            conexao.request('GET', caminho, headers={'User-Agent': 'IBGE Downloader QGIS'})
            resposta = conexao.getresponse()
            if resposta.status in (301, 302, 303, 307, 308):
                destino = resposta.getheader('Location')
                if not destino:
                    raise RuntimeError('Redirecionamento sem destino.')
                url = urljoin(url, destino)
                continue
            if resposta.status != 200:
                raise RuntimeError(f'Erro HTTP {resposta.status} no servidor IBGE.')
            with resposta:
                yield resposta
            return
        finally:
            conexao.close()
    raise RuntimeError('Limite de redirecionamentos excedido.')


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.links.append(href)


def listar_diretorio(url):
    """Retorna somente links filhos do diretório oficial informado."""
    url = url.rstrip('/') + '/'
    base = urlsplit(url)
    if base.scheme != 'https' or base.hostname != 'geoftp.ibge.gov.br':
        raise ValueError('Endereço fora do servidor oficial GeoFTP.')
    with abrir_https_ibge(url, timeout=30) as resposta:
        html = resposta.read().decode('utf-8', errors='replace')
    parser = _Links()
    parser.feed(html)
    links = set()
    for href in parser.links:
        destino = urljoin(url, href)
        partes = urlsplit(destino)
        if partes.scheme != 'https' or partes.netloc != base.netloc:
            continue
        if partes.query or partes.fragment or not partes.path.startswith(base.path):
            continue
        resto = unquote(partes.path[len(base.path):]).rstrip('/')
        if not resto or '/' in resto or resto in ('.', '..'):
            continue
        links.add(destino)
    return sorted(links)


def nome_arquivo(url):
    return unquote(urlsplit(url).path.rstrip('/').split('/')[-1])


def localizar_malha_municipal(ano, uf=None):
    """Localiza malha municipal moderna (Brasil ou UF, sigla de duas letras).
    Não substitui silenciosamente um arquivo estadual por um nacional.
    """
    ano = int(ano)
    sigla = 'BR' if uf is None else str(uf).upper()
    if not re.fullmatch(r'[A-Z]{2}', sigla):
        raise ValueError('Informe a sigla da UF, por exemplo SC.')
    raiz = urljoin(BASE_MALHAS, 'malhas_municipais/')
    pastas = listar_diretorio(raiz)
    candidatas = [p for p in pastas if p.endswith('/') and
                  nome_arquivo(p).casefold() in (str(ano), f'municipio_{ano}')]
    if not candidatas:
        raise RuntimeError(f'Diretório de {ano} não localizado.')
    alvo = f'{sigla}_Municipios_{ano}.zip'.casefold()
    fila = [(p, 0) for p in candidatas]
    vistos = set()
    while fila:
        pasta, nivel = fila.pop(0)
        if pasta in vistos:
            continue
        vistos.add(pasta)
        for link in listar_diretorio(pasta):
            nome = nome_arquivo(link).casefold()
            if nome == alvo:
                return link
            if link.endswith('/') and nivel < 3:
                if nome in ('brasil', 'ufs', 'uf', sigla.casefold(),
                            'municipios', 'malha_municipal'):
                    fila.append((link, nivel + 1))
    raise RuntimeError(f'Arquivo {alvo} não encontrado. O ano pode usar outra estrutura.')


TIPOS_MALHAS = {
    "pais": "Pais",
    "uf": "UF",
    "regioes": "Regioes",
    "municipios": "Municipios",
    "regioes_imediatas": "RG_Imediatas",
    "regioes_intermediarias": "RG_Intermediarias"
}


def localizar_malha_territorial(tipo, ano, uf=None):

    if tipo not in TIPOS_MALHAS:
        raise ValueError("Tipo de malha não reconhecido.")

    ano = int(ano)
    sigla = "BR" if uf is None else str(uf).upper()

    if not re.fullmatch(r"[A-Z]{2}", sigla):
        raise ValueError("Sigla de UF inválida.")

    if tipo in ("pais", "regioes"):
        sigla = "BR"

    raiz = urljoin(BASE_MALHAS, "malhas_municipais/")

    pastas = listar_diretorio(raiz)

    candidatas = [
        p for p in pastas
        if p.endswith("/")
        and nome_arquivo(p).casefold()
        in (str(ano), f"municipio_{ano}")
    ]

    if not candidatas:
        raise RuntimeError(
            f"Diretório do ano {ano} não localizado."
        )

    produto = TIPOS_MALHAS[tipo]

    alvo = (
        f"{sigla}_{produto}_{ano}.zip"
    ).casefold()

    fila = [(p, 0) for p in candidatas]
    vistos = set()

    while fila:

        pasta, nivel = fila.pop(0)

        if pasta in vistos:
            continue

        vistos.add(pasta)

        for link in listar_diretorio(pasta):

            nome = nome_arquivo(link).casefold()

            if nome == alvo:
                return link

            if link.endswith("/") and nivel < 3:

                if nome in (
                    "brasil",
                    "ufs",
                    "uf",
                    sigla.casefold(),
                    "municipios",
                    "malha_municipal"
                ):
                    fila.append((link, nivel + 1))

    raise RuntimeError(
        f"Arquivo {alvo} não encontrado "
        f"no servidor do IBGE."
    )