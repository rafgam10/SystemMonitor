# SystemMonitor

[![CI](https://github.com/rafgam10/SystemMonitor/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rafgam10/SystemMonitor/actions/workflows/ci.yml)
[![Licença MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Monitore **CPU, memória RAM, disco e rede no terminal Linux**, com tema Dracula,
alertas de consumo elevado, histórico local e relatórios CSV/HTML.

O projeto está em desenvolvimento inicial e ainda não possui versões publicadas.
A instalação é feita a partir deste repositório.

![Interface Dracula do SystemMonitor com os painéis Status, Alertas e Histórico](docs/images/systemmonitor.png)

*Prévia gerada com os componentes da aplicação e dados demonstrativos, sem informações de uma máquina real.*

## O que você pode fazer

- Acompanhar CPU e RAM em tempo real.
- Consultar o percentual de espaço ocupado no disco.
- Ver as taxas de recebimento e envio da rede.
- Receber avisos visuais quando CPU, RAM ou disco ultrapassarem os limites configurados.
- Consultar o histórico salvo entre diferentes execuções.
- Exportar estatísticas e eventos em CSV ou HTML.

**A coleta acontece somente enquanto o monitor está aberto.**
Os comandos de histórico e relatório consultam os dados já salvos, sem iniciar uma coleta em segundo plano.

## Requisitos

- Linux, plataforma-alvo do projeto.
- Python **3.13**, versão usada no desenvolvimento e nos testes.
- Suporte a `venv` e `pip` para essa versão do Python.
- Git para baixar e atualizar o repositório.
- Terminal com pelo menos **40 colunas × 12 linhas**; recomenda-se 80 × 24 ou maior.

Não é necessário executar o monitor com `sudo`, instalar um servidor de banco ou configurar o tema do terminal.
A interface aplica sua própria paleta Dracula; cores de 24 bits oferecem maior fidelidade.

## Instalação

### 1. Baixar o projeto

```bash
git clone https://github.com/rafgam10/SystemMonitor.git
cd SystemMonitor
```

### 2. Criar o ambiente virtual e instalar as dependências

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Se `python3.13` ou o módulo `venv` não estiverem disponíveis, instale-os pelo método adequado à sua distribuição.
Não use `sudo pip install`: as dependências devem ficar na `.venv` do projeto.

### 3. Preparar o banco e abrir o monitor

```bash
python -m alembic upgrade head
python run.py
```

O primeiro comando cria ou atualiza a estrutura do banco SQLite em `data/systemmonitor.db`.
O monitor **não aplica migrações automaticamente**.
Se já houver dados importantes, faça backup antes de atualizar o banco.

Para encerrar, pressione **Ctrl+C**. Para sair do ambiente virtual depois, execute `deactivate`.

Nos próximos usos, entre na pasta do projeto, ative a `.venv` e execute `python run.py`.
Os exemplos abaixo pressupõem que você está nessa pasta com o ambiente ativado.

## Usar no dia a dia

| Ação | Comando |
| --- | --- |
| Abrir o monitor | `python run.py` |
| Consultar as últimas 20 amostras | `python run.py historico --limite 20` |
| Gerar relatório para planilhas | `python run.py relatorio --formato csv` |
| Gerar relatório para o navegador | `python run.py relatorio --formato html` |
| Ver os comandos disponíveis | `python run.py --help` |
| Ver as opções do monitor | `python run.py monitor --help` |

`python run.py monitor` é equivalente a `python run.py`.

### Entender o painel

A interface organiza os dados em **Status**, **Alertas** e **Histórico**, adaptando as regiões ao tamanho do terminal.

| Componente | Cor normal | O que representa |
| --- | --- | --- |
| CPU | Roxo | Utilização global do processador. |
| RAM | Verde | Utilização da memória física calculada pelo psutil. |
| Disco | Laranja | Espaço ocupado no sistema de arquivos `/`. |
| Rede | Ciano | Dados recebidos e enviados por segundo na interface selecionada. |

Na rede, **↓ verde** indica recebimento e **↑ vermelho** indica envio.
As unidades `KiB/s` e `MiB/s` são baseadas em 1024 e representam bytes, não bits.
A primeira leitura pode aparecer como `—` até existir uma segunda amostra para calcular a taxa.

### Escolher a interface de rede

Por padrão, o programa prefere a interface da rota IPv4 padrão ativa.
O nome escolhido aparece ao lado de NETWORK.
Para selecionar outra interface, substitua `wlo1` pelo nome usado no seu computador:

```bash
python run.py monitor --interface wlo1
```

O monitor mede uma interface por vez, sem somar interfaces físicas, Docker e VPN.
Se a interface informada estiver indisponível, ela não é substituída silenciosamente.

## Configurar alertas

Os limites iniciais são iguais para CPU, RAM e disco:

| Estado | Condição | Cor |
| --- | --- | --- |
| Aviso | Uso maior ou igual a 80% durante 5 segundos | Amarelo |
| Crítico | Uso maior ou igual a 90% durante 5 segundos | Vermelho |

Picos mais curtos não geram eventos. O programa registra mudanças de estado e recuperações,
sem repetir um alerta a cada atualização da tela.

A recuperação também exige 5 segundos e utiliza uma margem de 5 pontos percentuais:
um crítico pode cair para aviso abaixo de 85%, e o estado normal retorna abaixo de 75%.
Isso evita oscilações ao redor dos limites.

Exemplo com limites personalizados:

```bash
python run.py monitor \
  --aviso-cpu 85 --critico-cpu 95 \
  --aviso-ram 80 --critico-ram 90 \
  --aviso-disco 85 --critico-disco 95 \
  --confirmacao 5 \
  --margem-recuperacao 5
```

Os valores devem respeitar `0 <= margem < aviso < crítico <= 100`.
A confirmação aceita zero para mudanças imediatas.
Não há alerta percentual da rede, pois ela é exibida como taxa de transferência.

## Consultar o histórico

Por padrão, uma amostra é salva imediatamente e as seguintes são gravadas a cada **5 segundos**.
A atualização visual é independente desse intervalo.

```bash
python run.py historico --limite 20
```

Os registros aparecem do mais recente para o mais antigo.
O limite de consulta pode variar entre 1 e 1000.

Para filtrar um período, ajuste as datas do exemplo:

```bash
python run.py historico \
  --inicio 2026-12-08T00:00:00Z \
  --fim 2026-12-09T00:00:00Z
```

Todos os horários são apresentados em **UTC**.
O início é incluído no período e o fim é excluído.
Datas sem offset são interpretadas como UTC; offsets explícitos são convertidos.

Para salvar amostras a cada 10 segundos:

```bash
python run.py monitor --intervalo-historico 10
```

**Não há exclusão automática do histórico.** O banco pode crescer com o tempo.

## Gerar relatórios

```bash
python run.py relatorio --formato csv
python run.py relatorio --formato html
```

Sem `--saida`, os arquivos recebem nomes com horário UTC na pasta `reports/` da raiz do projeto.
O terminal informa o caminho criado.

- **CSV:** abre em planilhas e contém resumos, contagens de alertas, todas as amostras e transições do período.
- **HTML:** abre no navegador, com tema Dracula, estatísticas, os 200 eventos e as 12 amostras mais recentes.

As estatísticas incluem mínimos, médias, máximos e quantidade de amostras válidas.
As médias são calculadas sobre as amostras salvas; não representam o volume total de tráfego.

Para escolher o período e o arquivo:

```bash
python run.py relatorio --formato html \
  --inicio 2026-12-08T00:00:00Z \
  --fim 2026-12-09T00:00:00Z \
  --saida reports/resumo.html
```

Arquivos existentes **não são sobrescritos**. Escolha outro nome para gerar uma nova versão.
Um caminho relativo em `--saida` é resolvido a partir da pasta atual do terminal.

## Abrir com o comando systemmonitor

Esta etapa é opcional e permite iniciar o programa de qualquer pasta, sem ativar a `.venv` manualmente.
O comando será local ao seu usuário, sem necessidade de `sudo`.

Na raiz do projeto, veja seu caminho absoluto e prepare a pasta de comandos:

```bash
pwd
mkdir -p "$HOME/.local/bin"
```

Crie o arquivo `~/.local/bin/systemmonitor` no editor de sua preferência com este conteúdo.
Substitua `/caminho/absoluto/para/SystemMonitor` pelo resultado de `pwd`:

```sh
#!/bin/sh

PROJECT="/caminho/absoluto/para/SystemMonitor"
exec "$PROJECT/.venv/bin/python" "$PROJECT/run.py" "$@"
```

Se o arquivo já existir, confira seu conteúdo antes de alterá-lo.
Depois, libere a execução e adicione a pasta ao `PATH` da sessão:

```bash
chmod u+x "$HOME/.local/bin/systemmonitor"
export PATH="$HOME/.local/bin:$PATH"
```

Para manter o `PATH` nos próximos terminais, adicione esta linha ao seu `~/.zshrc`, se usa zsh,
ou `~/.bashrc`, se usa Bash:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

No zsh, execute `rehash` caso o comando ainda não seja encontrado.

Agora você pode usar:

```bash
systemmonitor
systemmonitor historico --limite 20
systemmonitor relatorio --formato html
systemmonitor --help
```

Esse atalho depende do projeto e da `.venv` no caminho configurado.
Se mover a pasta ou recriar o ambiente em outro local, ajuste o arquivo.
Ele não equivale a instalar um pacote distribuível com `apt` ou `pip`.

## Onde ficam os dados

| Caminho padrão | Conteúdo |
| --- | --- |
| `data/systemmonitor.db` | Histórico das métricas e mudanças de estado dos alertas. |
| `reports/` | Relatórios gerados, quando não há caminho personalizado. |

O caminho padrão do banco é calculado a partir do projeto, independentemente da pasta de execução.
Para usar outro banco, mantenha a mesma variável de ambiente ao migrar, monitorar e consultar:

```bash
export DATABASE_URL="sqlite:///data/outro-banco.db"
python -m alembic upgrade head
python run.py
```

Caminhos SQLite relativos são resolvidos a partir da raiz do projeto.
O diretório de destino precisa existir, e arquivos `.env` não são carregados automaticamente.
Veja o [guia do banco de dados](docs/database.md) para detalhes.

## Atualizar o projeto

Encerre o monitor e faça backup do banco antes de atualizar.
Se tiver alterações locais no código, preserve-as antes de incorporar novas versões.
Na raiz do repositório:

```bash
git pull --ff-only
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m alembic upgrade head
```

As migrações atuais de atualização preservam os registros existentes.
Não apague o banco nem execute `downgrade` como forma de atualizar: downgrades podem remover dados.

## Solução de problemas

| Problema | O que conferir |
| --- | --- |
| `ModuleNotFoundError` ou módulo `alembic` ausente | Ative a `.venv` e execute `python -m pip install -r requirements.txt`. |
| `Histórico indisponível` | Confira `DATABASE_URL`, as permissões do banco e execute `python -m alembic upgrade head`. |
| `systemmonitor: command not found` | Verifique o arquivo em `~/.local/bin`, o `PATH` e, no zsh, execute `rehash`. |
| `permissão negada: systemmonitor` | Execute `chmod u+x "$HOME/.local/bin/systemmonitor"`. |
| Interface de rede indisponível | Confira o nome usado em `--interface` e se a conexão está ativa. |
| Nenhuma amostra no histórico ou relatório | Deixe o monitor aberto e confira o banco e o período consultados. |
| Relatório já existe | Use outro nome em `--saida`; o programa não sobrescreve arquivos. |
| Mensagem para ampliar o terminal | Aumente a janela para pelo menos 40 colunas × 12 linhas. |

Se o banco falhar, a coleta ao vivo continua, mas isso não significa que o histórico está sendo salvo.
A aplicação tenta gravar novamente; amostras perdidas durante a falha não são reconstruídas.
Não tente corrigir permissões executando o monitor inteiro como root.

## Limitações atuais

- O disco representa apenas o sistema de arquivos `/`, não todos os discos nem a atividade de leitura e escrita.
- A rede inclui tráfego local e não substitui um teste de velocidade da internet.
- Ainda não há listagem ou encerramento de processos, notificações externas ou serviço de coleta em segundo plano.
- Em contêineres, as métricas globais podem não representar os limites específicos do contêiner.
- O histórico não tem política automática de retenção.

## Documentação e contribuição

- [Guia do monitor](docs/monitor.md): funcionamento detalhado e organização do código.
- [Banco de dados e migrações](docs/database.md): configuração, estrutura e manutenção do banco.
- [Guia do Rich](docs/rich.md), [psutil](docs/psutil.md) e [biblioteca padrão](docs/stdlib.md):
  exemplos independentes para estudar as bibliotecas.
- [Como contribuir](CONTRIBUTING.md) e [configuração do GitHub](.github/GITHUB_SETUP.md).
- [Relatar problemas ou sugestões](https://github.com/rafgam10/SystemMonitor/issues/new/choose).

Para executar os testes com as dependências instaladas:

```bash
python -m unittest discover -s tests -v
```

Os testes de persistência usam bancos temporários, sem alterar o banco local.
A CI atual valida Markdown e YAML; os testes Python são executados separadamente.

**Privacidade:** o banco e os relatórios podem conter informações do sistema e nomes de interfaces.
Revise os dados antes de compartilhá-los e não versione esses arquivos locais.
Para vulnerabilidades, siga a [política de segurança](SECURITY.md), sem publicar credenciais ou detalhes sensíveis.

## Licença

Distribuído sob a [licença MIT](LICENSE).

Copyright © 2026 Rafael Timóteo Costa Oliveira.
