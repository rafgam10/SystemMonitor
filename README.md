# SystemMonitor

[![CI](https://github.com/rafgam10/SystemMonitor/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rafgam10/SystemMonitor/actions/workflows/ci.yml)
[![Licença MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Projeto voltado ao monitoramento de **CPU, memória e processos no Linux**.

## Sobre

O SystemMonitor tem como objetivo facilitar a consulta de informações sobre o uso de recursos do sistema
e os processos em execução, ajudando a identificar consumo elevado e acompanhar o comportamento do Linux.

## Estado atual

**Em fase inicial de preparação do repositório.**

Atualmente, o projeto contém documentação, licença e configurações de colaboração e validação no GitHub.
Ainda não há código da aplicação, dependências declaradas, testes ou versões publicadas.

As funcionalidades abaixo são objetivos de desenvolvimento, não recursos já disponíveis.

## Funcionalidades planejadas

- [ ] Exibir informações de utilização da CPU.
- [ ] Exibir informações de uso da memória.
- [ ] Listar processos em execução e seu consumo de recursos.
- [ ] Definir a interface de visualização e a atualização das informações.
- [ ] Adicionar testes e validar o funcionamento no Linux.
- [ ] Documentar os requisitos, a instalação e o uso da primeira versão.

## Como obter o projeto

Para baixar o repositório, é necessário ter o Git instalado:

```bash
git clone https://github.com/rafgam10/SystemMonitor.git
cd SystemMonitor
```

O Linux é a plataforma-alvo da futura aplicação. Os requisitos de execução serão definidos junto com
a implementação.

**Não há instalação de dependências nem comando de execução disponível neste estágio.**
A preparação atual do repositório não exige criar ambiente virtual.

## Organização do repositório

| Caminho | Finalidade |
| --- | --- |
| `README.md` | Apresentação e estado atual do projeto. |
| `LICENSE` | Licença MIT. |
| `CONTRIBUTING.md` | Orientações para contribuir. |
| `SECURITY.md` | Política e canais para relatos de segurança. |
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

Essas verificações **não são testes da aplicação**. Uma suíte de testes deverá ser incluída quando houver código.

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
