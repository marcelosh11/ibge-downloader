# IBGE Downloader

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![QGIS](https://img.shields.io/badge/QGIS-3.40%2B-green)
![License](https://img.shields.io/badge/license-GPL--2.0--or--later-orange)

## 🇧🇷 Português

### Sobre o plugin

O IBGE Downloader é um complemento desenvolvido para o QGIS que facilita o acesso, o download e o carregamento de dados geográficos oficiais disponibilizados pelo Instituto Brasileiro de Geografia e Estatística (IBGE).

O objetivo do projeto é simplificar a obtenção de dados geográficos, reduzindo a necessidade de navegar manualmente pelos diretórios de arquivos do IBGE.

### Dados geográficos

- Limite do Brasil;
- Malhas estaduais;
- Malhas municipais;
- Grandes regiões;
- Regiões geográficas imediatas;
- Regiões geográficas intermediárias;
- Setores censitários;
- Distritos;
- Subdistritos;
- Bairros.

### Funcionalidades

- Download diretamente das fontes oficiais do IBGE;
- Seleção do tipo de dado geográfico;
- Seleção do ano de referência;
- Seleção por estado e município;
- Consulta de municípios por meio da API do IBGE;
- Recorte geográfico de dados nacionais;
- Extração automática de arquivos compactados;
- Carregamento automático das camadas no QGIS;
- Preservação dos atributos originais;
- Barra de progresso do download;
- Seleção da pasta de destino.

A disponibilidade dos dados, anos e recortes depende dos produtos disponibilizados pelo IBGE.

### Requisitos

- QGIS 3.40 ou superior;
- Conexão com a internet.

### Instalação

1. Baixe o arquivo ZIP do plugin.
2. Abra o QGIS.
3. Acesse Complementos > Gerenciar e Instalar Complementos.
4. Selecione Instalar a partir do ZIP.
5. Localize o arquivo ZIP.
6. Clique em Instalar complemento.

### Como utilizar

1. Abra o IBGE Downloader no QGIS.
2. Selecione o tipo de dado geográfico.
3. Escolha o ano de referência.
4. Selecione o estado e o município, quando disponíveis.
5. Habilite o recorte geográfico, se necessário.
6. Escolha a pasta de destino.
7. Configure as opções de extração e carregamento.
8. Clique em Baixar dados.

### Fontes oficiais

- IBGE: https://www.ibge.gov.br/
- Repositório de dados geográficos: https://geoftp.ibge.gov.br/
- API de localidades: https://servicodados.ibge.gov.br/api/docs/localidades

### Desenvolvimento

Projeto desenvolvido no contexto do curso Técnico em Geoprocessamento do Instituto Federal de Santa Catarina (IFSC).

Autor: Marcelo dos Santos Hceh

Ano: 2026

Contato: marceloheck12@gmail.com

### Licença

GNU General Public License v2.0 ou posterior.

Consulte o arquivo LICENSE para mais informações.

### Aviso

O IBGE Downloader é um projeto independente e não constitui um produto oficial do IBGE.

Os dados geográficos são provenientes das fontes oficiais do instituto.

---

## 🇺🇸 English

### About the plugin

IBGE Downloader is a QGIS plugin designed to simplify access to official geographic data provided by the Brazilian Institute of Geography and Statistics (IBGE).

The project aims to streamline geographic data acquisition without requiring users to manually browse IBGE file directories.

### Available geographic data

- Brazilian national boundary;
- State boundaries;
- Municipal boundaries;
- Major geographic regions;
- Immediate geographic regions;
- Intermediate geographic regions;
- Census tracts;
- Districts;
- Subdistricts;
- Neighborhoods.

### Features

- Direct downloads from official IBGE sources;
- Geographic data type selection;
- Reference year selection;
- State and municipality selection;
- Municipality lookup through the IBGE API;
- Geographic clipping of nationwide datasets;
- Automatic archive extraction;
- Automatic layer loading into QGIS;
- Preservation of original attributes;
- Download progress bar;
- Custom destination folder.

Data availability, reference years and geographic clipping options depend on the datasets provided by IBGE.

### Requirements

- QGIS 3.40 or later;
- Internet connection.

### Installation

1. Download the plugin ZIP file.
2. Open QGIS.
3. Go to Plugins > Manage and Install Plugins.
4. Select Install from ZIP.
5. Locate the ZIP file.
6. Click Install Plugin.

### Usage

1. Open IBGE Downloader in QGIS.
2. Select the geographic data type.
3. Select the reference year.
4. Choose the state and municipality, when available.
5. Enable geographic clipping if required.
6. Select the destination folder.
7. Configure extraction and layer loading options.
8. Click the download button.

### Official data sources

- IBGE: https://www.ibge.gov.br/
- Geographic data repository: https://geoftp.ibge.gov.br/
- Localities API: https://servicodados.ibge.gov.br/api/docs/localidades

### Development

Developed as part of the Technical Program in Geoprocessing at the Federal Institute of Santa Catarina (IFSC), Brazil.

Author: Marcelo dos Santos Hceh

Year: 2026

Contact: marceloheck12@gmail.com

### License

GNU General Public License v2.0 or later.

See the LICENSE file for further information.

### Disclaimer

IBGE Downloader is an independent project and is not an official IBGE product.

Geographic datasets are obtained from official IBGE sources.
