# Guia completo de time

O módulo **`time`** oferece relógios, pausas e conversões relacionadas ao tempo.
Ele integra a biblioteca padrão e não exige instalação.
Este guia diferencia horário do mundo real, duração, tempo de CPU e intervalos periódicos.

**Referência:** Python 3.13. Exemplos independentes do SystemMonitor.
Confira as [orientações gerais](stdlib.md).

## Sumário

- [1. Introdução e requisitos](#1-introdução-e-requisitos)
- [2. Fundamentos e APIs principais](#2-fundamentos-e-apis-principais)
- [3. Operações essenciais](#3-operações-essenciais)
- [4. Recursos avançados e limitações](#4-recursos-avançados-e-limitações)
- [5. Projetos independentes](#5-projetos-independentes)
- [6. Boas práticas](#6-boas-práticas)
- [7. Testes](#7-testes)
- [8. Problemas comuns e referências](#8-problemas-comuns-e-referências)

## 1. Introdução e requisitos

```bash
python -c "import time; print('time disponível')"
```

Use `time` para medir duração ou aguardar entre operações.
Para representar datas, fusos e períodos de calendário, veja [datetime](datetime.md).

Escolher o relógio errado pode produzir duração negativa ou agendamento incorreto depois de uma correção
do horário do sistema. Os relógios monotônicos evitam esse problema para intervalos.
Eles não fornecem uma data que possa ser salva como horário de uma medição.

Os exemplos têm quantidade finita de etapas.
Quando um relógio é simulado, isso é indicado no código e na legenda da imagem.

## 2. Fundamentos e APIs principais

| API | Uso principal | Observação |
| --- | --- | --- |
| `time.time()` | Horário em segundos desde a época | Pode ser ajustado pelo sistema |
| `time.time_ns()` | Horário desde a época em nanossegundos inteiros | Unidade não equivale a precisão real |
| `time.monotonic()` | Prazos e intervalos | Não retrocede; sua origem é indefinida |
| `time.monotonic_ns()` | Intervalos com inteiros | Evita perda de precisão de ponto flutuante |
| `time.perf_counter()` | Medição de duração curta | Inclui o tempo de espera |
| `time.perf_counter_ns()` | Medição com resultado inteiro | Subtraia duas leituras do mesmo relógio |
| `time.process_time()` | Tempo de CPU do processo | Não inclui tempo de espera |
| `time.thread_time()` | Tempo de CPU da thread atual | Disponibilidade depende da plataforma |
| `time.sleep(segundos)` | Suspende a thread chamadora | Pode aguardar mais que o solicitado |
| `time.get_clock_info(nome)` | Consulta propriedades de um relógio | Nomes incluem `monotonic` e `perf_counter` |
| `time.gmtime(timestamp)` | Converte para campos em UTC | Retorna `struct_time` |
| `time.localtime(timestamp)` | Converte conforme o fuso local | Depende da configuração do sistema |
| `time.strftime(formato, campos)` | Formata uma estrutura de tempo | Alguns formatos variam por plataforma |
| `time.strptime(texto, formato)` | Interpreta texto | Para datas de aplicação, `datetime` costuma ser mais conveniente |

Na referência CPython 3.13, `perf_counter()` usa o mesmo relógio de `monotonic()`.
Ainda assim, escolha a API pela intenção e não combine leituras de relógios diferentes em uma subtração.
Valores monotônicos não devem ser persistidos como timestamps compartilháveis entre máquinas.

## 3. Operações essenciais

### Medir uma operação

```python
# arquivo: time_medicao.py
import time

inicio = time.perf_counter_ns()
resultado = sum(numero * numero for numero in range(1000))
duracao_ns = time.perf_counter_ns() - inicio

print(f"Resultado do cálculo: {resultado}")
print(f"Duração não negativa: {duracao_ns >= 0}")
print("Conversão: segundos = nanossegundos / 1_000_000_000")
print(f"Relógio monotônico: {time.get_clock_info('perf_counter').monotonic}")
```

```bash
python time_medicao.py
```

![Resultado de um cálculo e verificação de duração não negativa usando perf_counter_ns](images/time/medicao.svg)

A duração foi medida de verdade, mas seu valor numérico não é fixado na imagem.
Para visualizá-la, imprima `duracao_ns / 1_000_000_000` com a quantidade de casas desejada.
Uma única execução não é um benchmark confiável; use `timeit` e repetições para comparações.

### UTC, horário local e formatação

```python
# arquivo: time_formatacao.py
import time

timestamp = 0
campos = time.gmtime(timestamp)
print("Timestamp demonstrativo: 0")
print("UTC:", time.strftime("%Y-%m-%d %H:%M:%S", campos))
print(f"Dia do ano: {campos.tm_yday}")
print("O horário local depende da configuração da máquina.")
```

```bash
python time_formatacao.py
```

![Timestamp zero convertido para primeiro de janeiro de 1970 em UTC](images/time/formatacao.svg)

Não confunda UTC com o fuso local.
`time.mktime()` interpreta campos como horário local; para converter UTC, use uma API apropriada como
`calendar.timegm()` ou um `datetime` com fuso explícito.

## 4. Recursos avançados e limitações

### Intervalo depois da tarefa ou prazo fixo

Um laço que faz trabalho e depois `sleep(intervalo)` tem período aproximado de **trabalho + intervalo**.
Se a intenção é iniciar a cada 500 ms, calcule o próximo prazo usando um relógio monotônico.

Também é necessário escolher o que fazer quando a tarefa atrasa:

- Executar as etapas pendentes imediatamente.
- Pular prazos antigos e voltar à cadência.
- Interromper e informar o atraso.

Não existe uma única política correta para todas as aplicações.
O exemplo seguinte ignora prazos antigos, sem gerar uma sequência de execuções de compensação.

### Agendador com relógio controlado

```python
# arquivo: time_intervalos.py
import time
from unittest.mock import patch

class RelogioSimulado:
    def __init__(self):
        self.agora = 0.0

    def ler(self):
        return self.agora

    def aguardar(self, segundos):
        self.agora += segundos

relogio = RelogioSimulado()
intervalo = 0.5
with (
    patch.object(time, "monotonic", relogio.ler),
    patch.object(time, "sleep", relogio.aguardar),
):
    prazo = time.monotonic()
    print("Execuções com relógio simulado:")
    for numero in range(1, 5):
        time.sleep(max(0, prazo - time.monotonic()))
        print(f"- etapa {numero}: início em {time.monotonic():.1f} s")
        time.sleep(0.2)  # Simula a duração do trabalho.
        prazo += intervalo
        agora = time.monotonic()
        if prazo < agora:
            prazo += (int((agora - prazo) // intervalo) + 1) * intervalo
```

```bash
python time_intervalos.py
```

![Quatro etapas iniciadas nos instantes simulados zero, meio, um e um e meio segundo](images/time/intervalos.svg)

O relógio é simulado: o programa não aguarda os intervalos reais.
Em uma adaptação, valide se o intervalo é numérico, finito e maior que zero.
Planeje cancelamento e falhas da tarefa antes de usar um laço contínuo.

### Limites de precisão e bloqueio

`sleep(0)` não é uma garantia de pausa com duração mínima específica.
`sleep()` suspende a thread, mas o escalonador pode retomá-la depois do prazo.
Essas funções não oferecem garantias de tempo real.

Em código `asyncio`, utilize `await asyncio.sleep(...)` para não bloquear o event loop.
Quando uma thread precisa de cancelamento, `threading.Event.wait(timeout)` pode ser mais adequado que uma pausa cega.
Nunca substitua uma espera por um laço que consulta o relógio continuamente sem necessidade.

## 5. Projetos independentes

### Preparador de uma apresentação

**Objetivo:** executar etapas curtas com uma pausa explícita entre elas.
A espera é de 10 ms apenas para a demonstração, não de vários segundos.

```python
# arquivo: time_apresentacao.py
import time

etapas = ["Carregar slides", "Conferir fontes", "Preparar apresentação"]
print("Pausa demonstrativa entre etapas: 0,01 segundo")
for numero, etapa in enumerate(etapas, start=1):
    print(f"{numero}/{len(etapas)} - {etapa}")
    if numero < len(etapas):
        time.sleep(0.01)
print("Apresentação pronta.")
```

```bash
python time_apresentacao.py
```

![Três etapas de preparação de apresentação com indicação de pausa de dez milissegundos](images/time/apresentacao.svg)

**Para adaptar:** substitua mensagens por trabalho real e mostre o avanço apenas após cada conclusão.
Não use pausas artificiais para esconder a falta de processamento.

### Política de espera progressiva

**Objetivo:** simular tentativas de uma tarefa que falha duas vezes e depois funciona.
O exemplo não acessa uma rede e não aguarda segundos reais.

```python
# arquivo: time_tentativas.py
import time
from unittest.mock import patch

resultados = iter([False, False, True])
esperas = []

def tarefa_ficticia():
    return next(resultados)

print("Tentativas simuladas:")
with patch.object(time, "sleep", side_effect=esperas.append):
    for tentativa in range(1, 4):
        if tarefa_ficticia():
            print(f"- tentativa {tentativa}: sucesso")
            break
        print(f"- tentativa {tentativa}: falha temporária")
        if tentativa < 3:
            espera = min(2 ** (tentativa - 1), 4)
            print(f"  espera planejada: {espera} s")
            time.sleep(espera)

print("Esperas registradas:", esperas)
```

```bash
python time_tentativas.py
```

![Duas falhas temporárias, esperas simuladas de um e dois segundos e sucesso na terceira tentativa](images/time/tentativas.svg)

**Para adaptar:** tente novamente apenas erros transitórios, limite a quantidade total e considere um prazo global.
Em sistemas distribuídos, jitter reduz tentativas sincronizadas; repetir uma operação exige avaliar sua idempotência.

## 6. Boas práticas

- Use `monotonic()` para prazos e `perf_counter()` para medir duração.
- Use `process_time()` apenas quando o objetivo for tempo de CPU.
- Registre horário de eventos separadamente, com [datetime](datetime.md) e fuso explícito.
- Não compare duração medida com igualdade exata em testes.
- Evite pausas longas em testes; injete relógio e função de espera.
- Defina o tratamento de atraso, cancelamento e encerramento.
- Não use nanossegundos como promessa de precisão física.
- Separe métricas de tempo da lógica que precisa ser testada.

## 7. Testes

Salve como `time_testes.py`:

```python
# arquivo: time_testes.py
import time
import unittest
from unittest.mock import patch

def duracao(operacao, relogio=time.perf_counter):
    inicio = relogio()
    operacao()
    return relogio() - inicio

class TestTime(unittest.TestCase):
    def test_duracao_com_relogio_injetado(self):
        leituras = iter([10.0, 10.25])
        self.assertEqual(duracao(lambda: None, lambda: next(leituras)), 0.25)

    def test_espera_sem_atrasar_teste(self):
        with patch.object(time, "sleep") as pausa:
            time.sleep(2)
        pausa.assert_called_once_with(2)

    def test_epoca_em_utc(self):
        campos = time.gmtime(0)
        self.assertEqual((campos.tm_year, campos.tm_mon, campos.tm_mday), (1970, 1, 1))

if __name__ == "__main__":
    unittest.main()
```

```bash
python time_testes.py -v
```

Não altere o relógio real do computador para testar correções de horário.
Um relógio falso permite cobrir atrasos e limites sem deixar o teste lento ou instável.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| Duração negativa | Uso de horário ajustável | Use um relógio monotônico |
| Execução vai ficando atrasada | Soma de trabalho e pausa fixa | Calcule prazos e escolha uma política de atraso |
| CPU alta durante espera | Laço ocupado | Use uma espera bloqueante apropriada |
| Interface assíncrona congela | `time.sleep()` no event loop | Use a API assíncrona de espera |
| Testes demorados | Pausas reais | Injete ou simule a espera |
| Data errada ao converter | UTC e horário local misturados | Defina explicitamente o significado dos campos |

- [time](https://docs.python.org/3.13/library/time.html)
- [timeit](https://docs.python.org/3.13/library/timeit.html)
- [asyncio.sleep](https://docs.python.org/3.13/library/asyncio-task.html#asyncio.sleep)
- [threading.Event](https://docs.python.org/3.13/library/threading.html#event-objects)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
