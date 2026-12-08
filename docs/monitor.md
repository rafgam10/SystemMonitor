# Uso do SystemMonitor

O monitor utiliza Rich para a interface, psutil para as métricas e SQLite para o histórico.
Não adiciona dependências às que já estão em `requirements.txt`.

## Iniciar

Na raiz do projeto, com as dependências disponíveis:

```bash
python -m alembic upgrade head
python run.py
```

Faça backup do banco antes de aplicar migrações em dados importantes.
`python run.py monitor` é equivalente a `python run.py`.
Use `Ctrl+C` para encerrar. A coleta acontece somente enquanto o monitor está em execução.

Se o banco estiver desatualizado ou inacessível, as métricas ao vivo continuam disponíveis,
mas o painel informa a falha de persistência. Corrija o banco e a aplicação tentará gravar novamente.
Eventos de alerta pendentes são reenviados sem duplicação; amostras perdidas durante a falha
não são reconstruídas. Se ainda houver eventos não gravados ao sair, o monitor informa a quantidade.

## Interface Dracula

A interface utiliza a paleta existente em `src/utils/colors.py`, sem substituir suas cores:

| Elemento | Chave da paleta |
| --- | --- |
| Fundo da aplicação | `background` |
| Cabeçalho e rodapé | `surface` |
| Texto principal e secundário | `foreground` e `comment` |
| CPU em estado normal | `purple` |
| RAM em estado normal | `green` |
| Disco em estado normal | `orange` |
| Rede | `cyan` |
| Aviso e crítico | `yellow` e `red` |

Os nomes, barras e percentuais acompanham a cor do componente ou do alerta ativo.
As setas mantêm as cores de direção: **↓ verde** para recebido e **↑ vermelho** para enviado.

Em terminais largos, Status e Alertas aparecem lado a lado, com Histórico abaixo.
Em terminais menores, as regiões ficam empilhadas e o histórico reduz as colunas.
O tamanho mínimo é 40 colunas por 12 linhas; abaixo disso, a tela solicita ampliar o terminal.
Um terminal com suporte a cores de 24 bits reproduz os códigos hexadecimais com maior fidelidade.

## Significado das métricas

- **CPU:** percentual global informado pelo psutil.
- **RAM:** percentual de utilização calculado pelo psutil a partir da memória disponível.
- **Disco:** espaço ocupado no sistema de arquivos `/`, não atividade de leitura e escrita.
- **Rede:** taxas de recebimento e envio da interface escolhida, incluindo tráfego local.
  Não representa teste de velocidade nem percentual do plano contratado.

As taxas de rede usam a diferença entre contadores e o tempo real entre as leituras.
As unidades são `B/s`, `KiB/s`, `MiB/s` e `GiB/s` (base 1024).
`MiB/s` significa mebibytes por segundo, não megabits por segundo.
A primeira leitura, troca de interface ou reinício dos contadores aparece como `—`.

A seleção automática prefere a rota IPv4 padrão ativa com menor métrica.
Sem essa informação, utiliza uma única interface ativa não loopback, preferindo a que acumulou mais tráfego.
Não soma interfaces Docker, VPN e físicas; o nome medido aparece ao lado de NETWORK.
Em redes com VPN ou roteamento especial, selecione a interface explicitamente:

```bash
python run.py monitor --interface wlo1
```

Se a interface escolhida estiver indisponível, o monitor informa isso em vez de mudar silenciosamente.

## Alertas

Os limites iniciais são iguais para CPU, RAM e disco:

| Estado | Entrada | Confirmação |
| --- | --- | --- |
| Aviso | Uso maior ou igual a 80% | 5 segundos |
| Crítico | Uso maior ou igual a 90% | 5 segundos |

Picos mais curtos não geram eventos. Um componente continuamente em uso elevado não produz
uma nova mensagem a cada atualização. A transição pode ir diretamente de normal para crítico.

A recuperação também exige 5 segundos estáveis e usa margem de 5 pontos percentuais:

- De crítico para aviso: abaixo de 85%.
- De aviso para normal: abaixo de 75%.
- De crítico diretamente para normal: abaixo de 75%.

Essa margem evita mensagens repetidas quando o valor oscila ao redor do limite.
Falha na leitura do disco não é tratada como recuperação.
O estado confirmado é recuperado do banco quando o monitor reinicia, mas os tempos de confirmação reiniciam.
Não há alerta percentual da rede, pois não foi definida uma capacidade de referência.

Os parâmetros podem ser configurados no comando:

```bash
python run.py monitor \
  --aviso-cpu 85 --critico-cpu 95 \
  --aviso-ram 80 --critico-ram 90 \
  --aviso-disco 85 --critico-disco 95 \
  --confirmacao 5 \
  --margem-recuperacao 5
```

Os limites devem respeitar `0 <= margem < aviso < crítico <= 100`.
A confirmação pode ser zero para mudança imediata.

## Histórico

O banco padrão fica em `data/systemmonitor.db`; consulte a
[configuração do banco](database.md) para trocar a URL.
Uma amostra salva horário UTC, CPU, RAM, disco, taxas de rede e interface.
Nenhum dado antigo é excluído automaticamente.

O intervalo padrão é 5 segundos. A primeira amostra é salva imediatamente:

```bash
python run.py monitor --intervalo-historico 10
```

A taxa de atualização da interface é independente da gravação.
A mesma coleta alimenta tela, alertas e histórico, evitando leituras duplicadas.
As taxas de rede salvas representam o intervalo de medição mais recente,
não uma média de todo o intervalo de persistência.

Consulte as amostras mais recentes sem iniciar a coleta:

```bash
python run.py historico --limite 20
python run.py historico --inicio 2026-12-08T00:00:00Z --fim 2026-12-09T00:00:00Z
```

O limite pode variar entre 1 e 1000. Os registros aparecem do mais recente para o mais antigo.
Datas ISO sem offset são interpretadas como UTC; offsets explícitos são convertidos para UTC.
O início do período é incluído e o fim é excluído.

## Relatórios

Gere CSV ou HTML a partir do histórico persistido, inclusive de sessões anteriores:

```bash
python run.py relatorio --formato csv
python run.py relatorio --formato html
python run.py relatorio --formato html \
  --inicio 2026-12-08T00:00:00Z --fim 2026-12-09T00:00:00Z \
  --saida reports/relatorio-diario.html
```

Sem `--saida`, o arquivo recebe um nome com horário UTC dentro de `reports/`.
Arquivos existentes não são sobrescritos. `reports/` é ignorada pelo Git, pois os relatórios
podem conter informações locais.

O formato padrão é HTML e pode ser aberto no navegador:

- Tema Dracula, mínimos, médias, máximos e quantidade de amostras válidas.
- Contagem de avisos, críticos e recuperações.
- Os 200 eventos e as 12 amostras mais recentes do período.

O CSV utiliza UTF-8 com BOM e contém:

- Uma linha de identificação do período (`tipo=periodo`).
- Resumos por métrica (`tipo=resumo`).
- Contagem de avisos, críticos e recuperações (`tipo=contagem_alertas`).
- Todas as amostras (`tipo=amostra`) e transições (`tipo=alerta`) do período.

A coluna `tipo` permite filtrar os dados no Excel ou LibreOffice.
Taxas no CSV são números em bytes por segundo, sem conversão visual de unidade.
As médias são aritméticas das amostras salvas, não integrais de tráfego ou médias ponderadas no tempo.
Valores não medidos ficam vazios e não entram nos cálculos; zero medido entra normalmente.
Para períodos longos, a exportação CSV lê os registros em lotes.
O HTML contém conteúdo escapado e o CSV protege nomes de interface que poderiam ser tratados como fórmulas.

## Organização e testes

| Arquivo | Responsabilidade |
| --- | --- |
| `src/services/collector.py` | Uma amostra compartilhada de todos os recursos. |
| `src/services/alerts.py` | Limites, confirmação, recuperação e mudanças de estado. |
| `src/services/monitor.py` | Coordenação da coleta e das gravações periódicas. |
| `src/storage/history.py` | Consultas e gravações transacionais. |
| `src/services/reports.py` | Exportações CSV e HTML. |
| `src/components/dashboard.py` | Layout adaptativo e integração visual. |
| `src/utils/utils.py` | Construção dos comandos e conversão dos argumentos da CLI. |
| `src/utils/theme.py` | Tema Rich e tema do relatório HTML. |

Execute a suíte:

```bash
python -m unittest discover -s tests -v
```

Os testes de persistência usam bancos temporários, sem alterar seu banco local.
