# SystemMonitor

[![CI](https://github.com/rafgam10/SystemMonitor/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rafgam10/SystemMonitor/actions/workflows/ci.yml)
[![Licença MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Monitor de **CPU, memória, disco e rede no Linux**, com interface Dracula, alertas,
histórico em SQLite e relatórios CSV/HTML.

## Sobre

O SystemMonitor facilita a consulta de uso dos recursos do sistema, ajudando a identificar
consumo elevado e acompanhar o comportamento do Linux.

## Estado atual

**Em desenvolvimento inicial.**

O monitor possui coleta compartilhada, interface Rich com a paleta Dracula, alertas configuráveis,
histórico persistente e relatórios por período. O banco utiliza SQLAlchemy, SQLite e Alembic.
Não há versões publicadas.

As dependências estão em `requirements.txt`, e a suíte cobre coletores, interface, alertas,
persistência, migrações e exportações.

## Funcionalidades

- [x] Exibir CPU, RAM e espaço ocupado no disco.
- [x] Exibir recebimento e envio da rede em bytes por segundo.
- [x] Aplicar a paleta Dracula e adaptar o painel ao tamanho do terminal.
- [x] Confirmar alertas de aviso e críticos, com registro de recuperação.
- [x] Salvar histórico a cada 5 segundos, sem exclusão automática.
- [x] Consultar o histórico e exportar relatórios CSV/HTML por período.
- [x] Validar o monitor com testes automatizados.
- [ ] Listar processos em execução e seu consumo de recursos.

## Como obter o projeto

Para baixar o repositório, é necessário ter o Git instalado:

```bash
git clone https://github.com/rafgam10/SystemMonitor.git
cd SystemMonitor
```

## Executar

O Linux é a plataforma-alvo. Utilize Python 3.13 e um ambiente com as dependências de
`requirements.txt` instaladas. Na raiz do projeto, prepare ou atualize o banco:

```bash
python -m alembic upgrade head
python run.py
```

O banco padrão é `data/systemmonitor.db`. A migração `0002` preserva as métricas antigas e acrescenta
disco, rede e eventos de alerta. Faça backup antes de migrar um banco importante.
O monitor não aplica migrações automaticamente. Encerre com `Ctrl+C`.

Os limites iniciais são aviso em **80%** e crítico em **90%**, confirmados por **5 segundos**.
A recuperação usa uma margem de 5 pontos percentuais para evitar oscilações.

Para consultar os dados salvos e gerar relatórios:

```bash
python run.py historico --limite 20
python run.py relatorio --formato csv
python run.py relatorio --formato html
python run.py --help
```

Os relatórios são salvos em `reports/`, sem sobrescrever arquivos existentes.
Veja o [guia do monitor](docs/monitor.md) para filtros por período, limites por componente,
seleção de interface e comportamento dos alertas.

## Documentação

- [Uso do monitor](docs/monitor.md): interface, alertas, histórico, relatórios e configuração.
- [Banco de dados e migrações](docs/database.md): configuração e uso da persistência.
- [Guia completo do Rich](docs/rich.md): recursos da biblioteca, exemplos independentes com imagens,
  boas práticas, testes e exportação. Os exemplos são fictícios e não representam
  funcionalidades implementadas do monitor.
- [Guia completo do psutil](docs/psutil.md): CPU, memória, discos, rede, sensores e processos,
  com exemplos independentes, imagens, tratamento de erros e testes.
- [Guias da biblioteca padrão do Python](docs/stdlib.md): `os`, `platform`, `subprocess`, `time`, `datetime`,
  `json`, `csv`, `logging` e `argparse`, com exemplos independentes, imagens e testes, sem instalação via `pip`.

## Organização do repositório

| Caminho | Finalidade |
| --- | --- |
| `README.md` | Apresentação e estado atual do projeto. |
| `LICENSE` | Licença MIT. |
| `CONTRIBUTING.md` | Orientações para contribuir. |
| `SECURITY.md` | Política e canais para relatos de segurança. |
| `requirements.txt` | Dependências Python. |
| `run.py` e `src/cli.py` | Comandos de monitoramento, histórico e relatórios. |
| `src/components/` | Painéis Rich, tabelas, barras e dashboard adaptativo. |
| `src/services/` | Coleta compartilhada, alertas, sessão e relatórios. |
| `src/utils/colors.py` e `src/utils/theme.py` | Paleta existente e tema Dracula. |
| `src/core/config.py` | Configuração compartilhada do banco. |
| `src/storage/` | Conexão, sessões e modelos SQLAlchemy. |
| `alembic.ini` e `migrations/` | Configuração e histórico das migrações. |
| `docs/database.md` | Uso e configuração da persistência. |
| `docs/monitor.md` | Uso da interface e dos comandos. |
| `docs/rich.md` | Guia do Rich com exemplos independentes e imagens. |
| `docs/images/rich/` | Imagens SVG das saídas dos exemplos do Rich. |
| `docs/psutil.md` | Guia do psutil com exemplos independentes, imagens e testes. |
| `docs/images/psutil/` | Imagens SVG das saídas dos exemplos do psutil. |
| `docs/stdlib.md` | Índice dos nove guias da biblioteca padrão do Python. |
| `docs/images/<modulo>/` | Imagens SVG das saídas dos exemplos de cada módulo. |
| `tests/` | Testes de coleta, interface, alertas, histórico, relatórios e migrações. |
| `.github/ISSUE_TEMPLATE/` | Formulários para problemas e propostas. |
| `.github/PULL_REQUEST_TEMPLATE.md` | Modelo de pull request. |
| `.github/workflows/ci.yml` | Validação automática de Markdown e YAML. |
| `.github/dependabot.yml` | Atualização das GitHub Actions utilizadas. |
| `.github/GITHUB_SETUP.md` | Guia de configurações externas do GitHub. |
| `.editorconfig` e `.gitattributes` | Padronização de arquivos e finais de linha. |

## Validação e automações

O workflow **CI** executa em pull requests para `main`, em pushes para `main` e manualmente pelo GitHub Actions.
Ele possui dois checks:

- **Markdown:** verifica a formatação da documentação, incluindo os arquivos de `.github/`.
- **YAML:** verifica a sintaxe e o estilo dos arquivos de configuração.

As Actions são fixadas por SHA de commit, e o workflow utiliza apenas permissão de leitura do conteúdo.
O Dependabot verifica atualizações dessas Actions semanalmente.

Esses checks validam documentação e configuração, não o funcionamento do monitor.
Os testes Python são executados separadamente, com as dependências do projeto disponíveis:

```bash
python -m unittest discover -s tests -v
```

A suíte usa bancos temporários e não altera o banco padrão.

Para uma verificação básica antes de enviar alterações:

```bash
git diff --check
```

Os validadores completos executam no GitHub, sem exigir a instalação de ferramentas locais.
As regras ficam em `.markdownlint.json` e `.yamllint.yml`.

## Como contribuir

Leia o [guia de contribuição](CONTRIBUTING.md) antes de abrir um pull request.
Problemas e sugestões podem ser registrados pelos
[formulários de issues](https://github.com/rafgam10/SystemMonitor/issues/new/choose).

Para configurar proteções da branch, permissões e opções de segurança, consulte o
[guia de configuração do GitHub](.github/GITHUB_SETUP.md).
Essas opções precisam ser ativadas por alguém com acesso administrativo ao repositório.

## Segurança

Não publique vulnerabilidades, credenciais ou informações sensíveis em issues.
Consulte a [política de segurança](SECURITY.md) para orientar o relato.

## Licença

Distribuído sob a [licença MIT](LICENSE).

Copyright © 2026 Rafael Timóteo Costa Oliveira.
