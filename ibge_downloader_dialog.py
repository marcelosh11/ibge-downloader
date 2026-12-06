# -*- coding: utf-8 -*-
"""
IBGE Downloader
Download de dados geográficos oficiais do IBGE.

Autor: Marcelo dos Santos Hceh
Ano: 2026
Licença: GNU GPL v2 ou posterior.
"""

import os

from qgis.PyQt import uic
from qgis.PyQt import QtWidgets

from qgis.core import QgsTask, QgsApplication, QgsVectorLayer
import processing
from .ibge_arquivos import localizar_malha_municipal, localizar_malha_territorial
from .ibge_censitario import localizar_malha_censitaria
from .ibge_download import baixar_arquivo, iniciar_tarefa
from .ibge_extracao import extrair_arquivo
from .ibge_camadas import adicionar_camadas
from .ibge_recorte import recortar_camadas
from .ibge_api import IBGEApi
from .ibge_anos import IBGEAnos
from .ibge_catalogo import listar_produtos, produto_tematico


FORM_CLASS, _ = uic.loadUiType(
    os.path.join(
        os.path.dirname(__file__),
        'ibge_downloader_dialog_base.ui'
    ),
    from_imports=True,
    import_from='ibge_downloader'
)


TIPOS_CENSITARIOS = {
    "Setores censitários": "setores",
    "Distritos": "distritos",
    "Subdistritos": "subdistritos",
    "Bairros": "bairros",
}

TIPOS_INTEGRADOS = {
    **TIPOS_CENSITARIOS,
    "Malha municipal": "municipios",
    "Malha estadual": "uf",
    "Unidades da Federação": "uf",
    "Limite do Brasil": "pais",
    "Grandes regiões": "regioes",
    "Regiões geográficas imediatas": "regioes_imediatas",
    "Regiões geográficas intermediárias": "regioes_intermediarias",
}


class IBGEDownloaderDialog(QtWidgets.QDialog, FORM_CLASS):

    def __init__(self, parent=None):

        super(IBGEDownloaderDialog, self).__init__(parent)

        self.setupUi(self)
        self._ocupado = False
        self._tarefa = None
        self.setWindowTitle("IBGE Downloader")

        # ==========================================
        # CATÁLOGO DE DADOS
        # ==========================================

        self.catalogo = [
            (nome, "nacional" if produto_tematico(nome)
             or nome == "Limite do Brasil" else "territorial")
            for nome in listar_produtos()
        ]

        # ==========================================
        # UNIDADES FEDERATIVAS
        # ==========================================

        if not any(nome == "Grandes regiões" for nome, _ in self.catalogo):
            self.catalogo.append(("Grandes regiões", "territorial"))

        for nome in TIPOS_CENSITARIOS:
            self.catalogo = [(n, c) for n, c in self.catalogo
                             if n.casefold() != nome.casefold()]
            self.catalogo.append((nome, "territorial"))

        self.estados = [
            ("Acre", "AC", 12),
            ("Alagoas", "AL", 27),
            ("Amapá", "AP", 16),
            ("Amazonas", "AM", 13),
            ("Bahia", "BA", 29),
            ("Ceará", "CE", 23),
            ("Distrito Federal", "DF", 53),
            ("Espírito Santo", "ES", 32),
            ("Goiás", "GO", 52),
            ("Maranhão", "MA", 21),
            ("Mato Grosso", "MT", 51),
            ("Mato Grosso do Sul", "MS", 50),
            ("Minas Gerais", "MG", 31),
            ("Pará", "PA", 15),
            ("Paraíba", "PB", 25),
            ("Paraná", "PR", 41),
            ("Pernambuco", "PE", 26),
            ("Piauí", "PI", 22),
            ("Rio de Janeiro", "RJ", 33),
            ("Rio Grande do Norte", "RN", 24),
            ("Rio Grande do Sul", "RS", 43),
            ("Rondônia", "RO", 11),
            ("Roraima", "RR", 14),
            ("Santa Catarina", "SC", 42),
            ("São Paulo", "SP", 35),
            ("Sergipe", "SE", 28),
            ("Tocantins", "TO", 17)
        ]

        # ==========================================
        # API DO IBGE
        # ==========================================

        self.api_ibge = IBGEApi(self)

        self.api_ibge.municipios_carregados.connect(
            self.preencher_municipios
        )

        self.api_ibge.erro.connect(
            self.erro_municipios
        )

        # ==========================================
        # CONFIGURAÇÃO INICIAL
        # ==========================================

        self.api_anos = IBGEAnos(self)
        self.api_anos.anos_carregados.connect(self.preencher_anos)
        self.api_anos.erro.connect(self.erro_anos)

        self.carregar_tipos()
        self.carregar_estados()

        self.combo_ano.clear()

        self.combo_ano.addItem(
            "Aguardando catálogo de anos"
        )

        self.combo_ano.setEnabled(False)

        self.combo_municipio.clear()

        self.combo_municipio.addItem(
            "Todos os municípios", None
        )

        self.combo_municipio.setEnabled(False)

        self.progress_download.setRange(0, 100)
        self.progress_download.setValue(0)

        self.label_status.setText(
            "Aguardando download..."
        )

        self.line_pasta_destino.setPlaceholderText(
            "Selecione a pasta de destino"
        )

        self.check_extrair.setChecked(True)
        self.check_adicionar_qgis.setChecked(True)
        self.check_recorte.setChecked(False)

        # ==========================================
        # CONEXÃO DOS BOTÕES E CAMPOS
        # ==========================================

        self.btn_procurar_pasta.clicked.connect(
            self.selecionar_pasta
        )

        self.btn_fechar.clicked.connect(
            self.reject
        )

        self.btn_baixar.clicked.connect(
            self.iniciar_download
        )

        self.combo_tipo_dado.currentIndexChanged.connect(
            self.atualizar_campos
        )

        self.combo_tipo_dado.currentIndexChanged.connect(
            self.carregar_anos
        )

        self.combo_estado.currentIndexChanged.connect(
            self.carregar_municipios
        )

        self.check_recorte.toggled.connect(
            self.atualizar_campos
        )

        self.check_extrair.toggled.connect(
            self.atualizar_opcoes
        )

        self.atualizar_campos()

    # ==============================================
    # CARREGAR TIPOS DE DADOS
    # ==============================================

    def carregar_anos(self, *args):
        self.progress_download.setValue(0)
        self.combo_ano.clear()
        self.combo_ano.setToolTip("")
        self.combo_ano.setEnabled(False)
        if self.combo_tipo_dado.currentIndex() <= 0:
            self.combo_ano.addItem("Selecione o tipo de dado", None)
            return
        produto = self.combo_tipo_dado.currentText()
        if produto in TIPOS_CENSITARIOS:
            self.combo_ano.addItem("2022", 2022)
            self.combo_ano.setEnabled(True)
            return
        self.combo_ano.addItem("Consultando anos...", None)
        self.api_anos.buscar_anos("Malha municipal" if produto in TIPOS_INTEGRADOS else produto)

    def preencher_anos(self, produto, anos):
        if self._ocupado:
            return
        atual = self.combo_tipo_dado.currentText()
        esperado = "Malha municipal" if atual in TIPOS_INTEGRADOS else atual
        if atual in TIPOS_CENSITARIOS or produto != esperado:
            return
        self.combo_ano.clear()
        if atual in TIPOS_INTEGRADOS and atual != "Malha municipal":
            anos = [ano for ano in anos if str(ano) == "2025"]
        for ano in sorted(set(anos), reverse=True):
            self.combo_ano.addItem(str(ano), ano)
        if not anos:
            self.combo_ano.addItem("Nenhum ano disponível", None)
        self.combo_ano.setEnabled(bool(anos))

    def erro_anos(self, produto, mensagem):
        if self._ocupado:
            return
        atual = self.combo_tipo_dado.currentText()
        esperado = "Malha municipal" if atual in TIPOS_INTEGRADOS else atual
        if atual in TIPOS_CENSITARIOS or produto != esperado:
            return
        self.combo_ano.clear()
        self.combo_ano.addItem("Anos indisponíveis", None)
        self.combo_ano.setEnabled(False)
        self.combo_ano.setToolTip(mensagem)
        self.label_status.setText(f"Erro ao consultar anos: {mensagem}")

    def carregar_tipos(self):

        self.combo_tipo_dado.clear()

        self.combo_tipo_dado.addItem(
            "Selecione o tipo de dado", None
        )

        for nome, cobertura in self.catalogo:

            self.combo_tipo_dado.addItem(
                nome, cobertura
            )

    # ==============================================
    # CARREGAR ESTADOS
    # ==============================================

    def carregar_estados(self):

        self.combo_estado.clear()

        self.combo_estado.addItem(
            "Brasil - cobertura nacional", None
        )

        for nome, sigla, codigo in self.estados:

            self.combo_estado.addItem(
                f"{nome} ({sigla})", codigo
            )

    # ==============================================
    # ATUALIZAR CAMPOS
    # ==============================================

    def _malha_nacional(self):
        return TIPOS_INTEGRADOS.get(self.combo_tipo_dado.currentText()) in (
            "pais", "regioes", "uf", "regioes_imediatas", "regioes_intermediarias")

    def atualizar_campos(self, *args):

        cobertura = self.combo_tipo_dado.currentData()

        self.check_recorte.blockSignals(True)
        self.combo_estado.blockSignals(True)

        try:

            if cobertura is None:

                self.check_recorte.setChecked(False)
                self.check_recorte.setEnabled(False)

                self.combo_estado.setCurrentIndex(0)
                self.combo_estado.setEnabled(False)

            elif self._malha_nacional() or cobertura == "nacional":

                self.check_recorte.setEnabled(True)

                if self.check_recorte.isChecked():

                    self.combo_estado.setEnabled(True)

                else:

                    self.combo_estado.setCurrentIndex(0)
                    self.combo_estado.setEnabled(False)

            else:

                self.check_recorte.setChecked(False)
                self.check_recorte.setEnabled(False)
                self.combo_estado.setEnabled(True)

        finally:

            self.check_recorte.blockSignals(False)
            self.combo_estado.blockSignals(False)

        self.atualizar_opcoes()
        self.carregar_municipios()

    # ==============================================
    # CARREGAR MUNICÍPIOS PELA API
    # ==============================================

    def carregar_municipios(self, *args):

        self.combo_municipio.clear()
        self.combo_municipio.setEnabled(False)

        codigo_uf = self.combo_estado.currentData()

        if (
            codigo_uf is None
            or not self.combo_estado.isEnabled()
        ):

            self.combo_municipio.addItem(
                "Todos os municípios", None
            )

            self.label_status.setText(
                "Aguardando download..."
            )

            return

        self.combo_municipio.addItem(
            "Carregando municípios..."
        )

        self.label_status.setText(
            "Consultando API do IBGE..."
        )

        self.api_ibge.buscar_municipios(codigo_uf)

    # ==============================================
    # PREENCHER LISTA DE MUNICÍPIOS
    # ==============================================

    def preencher_municipios(self, codigo_uf, municipios):
        if self._ocupado:
            return

        if (
            self.combo_estado.currentData() != codigo_uf
            or not self.combo_estado.isEnabled()
        ):
            return

        self.combo_municipio.clear()

        self.combo_municipio.addItem(
            "Todos os municípios", None
        )

        for nome, codigo in municipios:

            self.combo_municipio.addItem(
                nome, codigo
            )

        self.combo_municipio.setEnabled(True)

        self.label_status.setText(
            f"{len(municipios)} municípios carregados."
        )

    # ==============================================
    # ERRO NA CONSULTA DE MUNICÍPIOS
    # ==============================================

    def erro_municipios(self, codigo_uf, mensagem):
        if self._ocupado:
            return

        if (
            self.combo_estado.currentData() != codigo_uf
            or not self.combo_estado.isEnabled()
        ):
            return

        self.combo_municipio.clear()

        self.combo_municipio.addItem(
            "Erro ao carregar municípios"
        )

        self.combo_municipio.setEnabled(False)

        self.label_status.setText(
            "Falha na comunicação com o IBGE."
        )

        QtWidgets.QMessageBox.warning(
            self,
            "IBGE Downloader",
            mensagem
        )

    # ==============================================
    # EXTRAÇÃO E CARREGAMENTO
    # ==============================================

    def atualizar_opcoes(self, *args):

        recorte = (
            self.check_recorte.isEnabled()
            and self.check_recorte.isChecked()
        )

        if recorte:

            self.check_extrair.setChecked(True)

        self.check_extrair.setEnabled(not recorte)

        extrair = self.check_extrair.isChecked()

        self.check_adicionar_qgis.setEnabled(extrair)

        if not extrair:

            self.check_adicionar_qgis.setChecked(False)

    # ==============================================
    # SELECIONAR PASTA
    # ==============================================

    def selecionar_pasta(self):

        pasta_inicial = (
            self.line_pasta_destino.text().strip()
            or os.path.expanduser("~")
        )

        pasta = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            "Selecionar pasta de destino",
            pasta_inicial
        )

        if pasta:

            self.line_pasta_destino.setText(pasta)

            self.label_status.setText(
                "Pasta de destino selecionada."
            )

    # ==============================================
    # BOTÃO DE DOWNLOAD - MALHA MUNICIPAL
    # ==============================================

    def iniciar_download(self):
        if self._ocupado:
            return
        produto = self.combo_tipo_dado.currentText()
        ano = self.combo_ano.currentData()
        pasta = self.line_pasta_destino.text().strip()
        uf = self.combo_estado.currentData()
        municipio = self.combo_municipio.currentData()
        tipo = TIPOS_INTEGRADOS.get(produto)
        if tipo is None:
            self._aviso("Este produto ainda não está integrado ao download.")
            return
        if ano is None or not pasta:
            self._aviso("Selecione o ano de referência e a pasta de destino.")
            return
        if uf is not None and not self.combo_municipio.isEnabled():
            self._aviso("Aguarde o carregamento dos municípios ou selecione novamente o estado.")
            return
        nacional = self._malha_nacional()
        if nacional and self.check_recorte.isChecked() and uf is None:
            self._aviso("Selecione um estado para realizar o recorte.")
            return
        self._recorte_nacional = nacional and self.check_recorte.isChecked()
        self._uf_recorte = uf
        sigla = next((s for _, s, c in self.estados if c == uf), None)
        if municipio is not None:
            self.check_extrair.setChecked(True)
        self._tipo_atual = tipo
        self._ano_atual = ano
        self._sigla_atual = sigla
        self._resultado_censitario = None
        self._limite_censitario = None
        self._opcoes = (pasta, municipio, self.check_extrair.isChecked(),
                        self.check_adicionar_qgis.isChecked())
        self._bloquear(True)
        self.progress_download.setValue(0)
        self.label_status.setText("Localizando arquivo no IBGE...")
        try:
            self._tarefa = QgsTask.fromFunction(
                "Localizar malha IBGE", self._localizar,
                on_finished=self._localizado, ano=ano, sigla=None if nacional else sigla, tipo=tipo)
            if not QgsApplication.taskManager().addTask(self._tarefa):
                raise RuntimeError("Não foi possível iniciar a consulta.")
        except Exception as exc:
            self._falha(str(exc))

    @staticmethod
    def _localizar(tarefa, ano, sigla, tipo):
        if tipo == "municipios":
            return localizar_malha_municipal(ano, sigla)
        if tipo in TIPOS_CENSITARIOS.values():
            return localizar_malha_censitaria(tipo, ano, sigla)
        return localizar_malha_territorial(tipo, ano, sigla)

    def _localizado(self, erro, url=None):
        if erro or not url:
            self._falha(str(erro or "Arquivo não localizado."))
            return
        try:
            self.label_status.setText("Baixando arquivo ZIP...")
            self._tarefa = baixar_arquivo(url, self._opcoes[0])
            self._tarefa.progressChanged.connect(self._progresso)
            self._tarefa.concluido.connect(self._baixado)
            self._tarefa.erro.connect(self._falha)
            self._tarefa.cancelado.connect(self._cancelado)
            if not iniciar_tarefa(self._tarefa):
                raise RuntimeError("Não foi possível iniciar o download.")
        except Exception as exc:
            self._falha(str(exc))

    def _progresso(self, valor):
        self.progress_download.setValue(min(99, int(valor)))

    def _baixado(self, arquivo):
        pasta, municipio, extrair, adicionar = self._opcoes
        try:
            if not extrair:
                self._sucesso(arquivo)
                return
            self.label_status.setText("Extraindo arquivos...")
            self._tarefa = QgsTask.fromFunction(
                "Extrair arquivo IBGE", self._extrair,
                on_finished=self._extraido, arquivo=arquivo)
            if not QgsApplication.taskManager().addTask(self._tarefa):
                raise RuntimeError("Não foi possível iniciar a extração.")
        except Exception as exc:
            self._falha(str(exc))

    @staticmethod
    def _extrair(tarefa, arquivo):
        return extrair_arquivo(arquivo)

    def _extraido(self, erro, resultado=None):
        if erro or not resultado:
            self._falha(str(erro or "Extração não concluída."))
            return
        pasta, municipio, extrair, adicionar = self._opcoes
        try:
            arquivos = resultado["camadas"]
            if not arquivos:
                raise RuntimeError("Nenhuma camada encontrada no ZIP.")
            destino = resultado["pasta"]
            if municipio is not None or self._recorte_nacional:
                if (self._recorte_nacional or self._tipo_atual in TIPOS_CENSITARIOS.values()) and self._limite_censitario is None:
                    self._resultado_censitario = resultado
                    self.label_status.setText("Localizando malha municipal de referência...")
                    self._tarefa = QgsTask.fromFunction(
                        "Localizar limite municipal", self._localizar,
                        on_finished=self._limite_localizado, ano=self._ano_atual,
                        sigla=self._sigla_atual, tipo="municipios")
                    if not QgsApplication.taskManager().addTask(self._tarefa):
                        raise RuntimeError("Não foi possível consultar o limite municipal.")
                    return
                self.label_status.setText("Recortando município...")
                limite = self._limite_censitario or next((a for a in arquivos if str(a).lower().endswith(".shp")), None)
                if limite is None:
                    raise RuntimeError("Malha municipal SHP não encontrada.")
                destino = os.path.join(pasta, "Recortes")
                os.makedirs(destino, exist_ok=True)
                if self._recorte_nacional and municipio is None:
                    arquivos = self._recortar_uf(arquivos, limite, destino)
                    recorte = {"camadas": arquivos, "erros": []}
                else:
                    recorte = recortar_camadas(arquivos, limite, destino,
                                               codigo_municipio=municipio)
                if recorte["erros"] or not recorte["camadas"]:
                    raise RuntimeError("; ".join(recorte["erros"]) or "Recorte vazio.")
                arquivos = recorte["camadas"]
            if adicionar:
                self.label_status.setText("Adicionando camadas ao QGIS...")
                carregamento = adicionar_camadas(arquivos)
                if carregamento["erros"] or not carregamento["quantidade"]:
                    raise RuntimeError("; ".join(carregamento["erros"]) or "Nenhuma camada adicionada.")
            self._sucesso(destino)
        except Exception as exc:
            self._falha(str(exc))

    def _recortar_uf(self, arquivos, limite, destino):
        # A malha municipal baixada para a UF forma a máscara estadual.
        camada = QgsVectorLayer(str(limite), "Limite estadual", "ogr")
        if not camada.isValid() or not camada.featureCount():
            raise RuntimeError("Malha municipal da UF inválida ou vazia.")
        mascara = processing.run("native:dissolve", {
            "INPUT": camada, "FIELD": [], "OUTPUT": "memory:"
        })["OUTPUT"]
        saidas = []
        for arquivo in arquivos:
            nome = os.path.splitext(os.path.basename(arquivo))[0]
            saida = os.path.join(destino, f"{nome}_UF{self._uf_recorte}.gpkg")
            # Evita sobrescrever uma camada que pode estar aberta no QGIS.
            base = os.path.splitext(saida)[0]
            indice = 1
            while os.path.exists(saida):
                saida = f"{base}_{indice}.gpkg"
                indice += 1
            resultado = processing.run("native:clip", {
                "INPUT": str(arquivo), "OVERLAY": mascara, "OUTPUT": saida
            })["OUTPUT"]
            teste = QgsVectorLayer(str(resultado), nome, "ogr")
            if teste.isValid() and teste.featureCount() > 0:
                saidas.append(str(resultado))
        return saidas

    def _limite_localizado(self, erro, url=None):
        if erro or not url:
            self._falha(str(erro or "Limite municipal não localizado."))
            return
        try:
            self.label_status.setText("Baixando malha municipal de referência...")
            self._tarefa = baixar_arquivo(url, self._opcoes[0])
            self._tarefa.progressChanged.connect(self._progresso)
            self._tarefa.concluido.connect(self._limite_baixado)
            self._tarefa.erro.connect(self._falha)
            self._tarefa.cancelado.connect(self._cancelado)
            if not iniciar_tarefa(self._tarefa):
                raise RuntimeError("Não foi possível baixar o limite municipal.")
        except Exception as exc:
            self._falha(str(exc))

    def _limite_baixado(self, arquivo):
        try:
            self.label_status.setText("Extraindo limite municipal...")
            self._tarefa = QgsTask.fromFunction(
                "Extrair limite municipal", self._extrair,
                on_finished=self._limite_extraido, arquivo=arquivo)
            if not QgsApplication.taskManager().addTask(self._tarefa):
                raise RuntimeError("Não foi possível extrair o limite municipal.")
        except Exception as exc:
            self._falha(str(exc))

    def _limite_extraido(self, erro, resultado=None):
        if erro or not resultado:
            self._falha(str(erro or "Falha na extração do limite municipal."))
            return
        self._limite_censitario = next(
            (a for a in resultado["camadas"] if str(a).lower().endswith(".shp")), None)
        if self._limite_censitario is None:
            self._falha("Limite municipal sem shapefile.")
            return
        self._extraido(None, self._resultado_censitario)

    def _bloquear(self, ocupado):
        self._ocupado = ocupado
        campos = (self.combo_tipo_dado, self.combo_ano, self.combo_estado,
                  self.combo_municipio, self.check_recorte, self.check_extrair,
                  self.check_adicionar_qgis, self.line_pasta_destino,
                  self.btn_procurar_pasta, self.btn_baixar, self.btn_fechar)
        if ocupado:
            self._estado_campos = [(c, c.isEnabled()) for c in campos]
            for c in campos:
                c.setEnabled(False)
        else:
            for c, habilitado in self._estado_campos:
                c.setEnabled(habilitado)

    def reject(self):
        if not self._ocupado:
            super().reject()

    def closeEvent(self, evento):
        if self._ocupado:
            evento.ignore()
        else:
            super().closeEvent(evento)

    def _aviso(self, mensagem):
        QtWidgets.QMessageBox.warning(self, "IBGE Downloader", mensagem)

    def _falha(self, mensagem):
        self._bloquear(False)
        self.progress_download.setValue(0)
        self.label_status.setText("Falha no processamento.")
        self._aviso(mensagem)

    def _cancelado(self):
        self._bloquear(False)
        self.progress_download.setValue(0)
        self.label_status.setText("Download cancelado.")

    def _sucesso(self, destino):
        self._bloquear(False)
        self.progress_download.setValue(100)
        self.label_status.setText("Processo concluído com sucesso!")
        QtWidgets.QMessageBox.information(self, "IBGE Downloader",
            "Processo concluído com sucesso!\n\nDestino:\n" + str(destino))
