# -*- coding: utf-8 -*-
"""Download de arquivos ZIP do IBGE em uma tarefa do QGIS."""
import os
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import Request, urlopen
from qgis.core import QgsTask, QgsApplication
from qgis.PyQt.QtCore import pyqtSignal


class IBGEDownload(QgsTask):
    concluido = pyqtSignal(str)
    erro = pyqtSignal(str)
    cancelado = pyqtSignal()

    def __init__(self, url, pasta):
        super().__init__('Download IBGE', QgsTask.CanCancel)
        self.url = url
        self.pasta = Path(pasta)
        self.arquivo = None
        self.mensagem_erro = ''

    def zip_valido(self, caminho):
        try:
            with zipfile.ZipFile(caminho) as z:
                if not z.namelist():
                    return False
                for info in z.infolist():
                    if self.isCanceled():
                        return False
                    with z.open(info) as entrada:
                        while entrada.read(1024 * 1024):
                            if self.isCanceled():
                                return False
                return True
        except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError):
            return False

    def run(self):
        temporario = None
        try:
            partes = urlsplit(self.url)
            if partes.scheme != 'https' or partes.hostname != 'geoftp.ibge.gov.br':
                raise ValueError('Endereço fora do servidor oficial do IBGE.')
            nome = unquote(partes.path.rsplit('/', 1)[-1])
            if not nome.lower().endswith('.zip') or any(c in nome for c in '/\\:'):
                raise ValueError('Nome de arquivo ZIP inválido.')
            self.pasta.mkdir(parents=True, exist_ok=True)
            destino = self.pasta / nome
            if destino.is_file() and self.zip_valido(destino):
                self.arquivo = str(destino)
                self.setProgress(100)
                return not self.isCanceled()
            if self.isCanceled():
                return False
            pedido = Request(self.url, headers={'User-Agent': 'IBGE Downloader QGIS'})
            with urlopen(pedido, timeout=60) as resposta:
                final = urlsplit(resposta.geturl())
                if final.scheme != 'https' or final.hostname != 'geoftp.ibge.gov.br':
                    raise ValueError('Redirecionamento para servidor não autorizado.')
                total = int(resposta.headers.get('Content-Length') or 0)
                recebido = 0
                with tempfile.NamedTemporaryFile(dir=self.pasta, suffix='.part', delete=False) as saida:
                    temporario = Path(saida.name)
                    while not self.isCanceled():
                        bloco = resposta.read(256 * 1024)
                        if not bloco:
                            break
                        saida.write(bloco)
                        recebido += len(bloco)
                        if total:
                            self.setProgress(min(99, recebido * 100 / total))
            if self.isCanceled():
                return False
            if total and recebido != total:
                raise IOError('Download incompleto.')
            if not self.zip_valido(temporario):
                raise IOError('Arquivo ZIP inválido ou corrompido.')
            if self.isCanceled():
                return False
            os.replace(temporario, destino)
            self.arquivo = str(destino)
            self.setProgress(100)
            return True
        except Exception as exc:
            self.mensagem_erro = str(exc)
            return False
        finally:
            if temporario is not None:
                try:
                    temporario.unlink(missing_ok=True)
                except OSError:
                    pass

    def finished(self, resultado):
        if self.isCanceled():
            self.cancelado.emit()
        elif resultado:
            self.concluido.emit(self.arquivo)
        else:
            self.erro.emit(self.mensagem_erro or 'Falha no download.')


def baixar_arquivo(url, pasta):
    """Cria uma tarefa; conecte os sinais antes de iniciar."""
    return IBGEDownload(url, pasta)


def iniciar_tarefa(tarefa):
    return QgsApplication.taskManager().addTask(tarefa)
