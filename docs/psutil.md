# Guia completo de psutil

O **psutil** consulta processos e utilização de recursos: CPU, memória, discos, rede e sensores.
Também oferece operações de administração de processos, que precisam de mais cuidado que uma consulta.
Este guia apresenta as APIs, exemplos executáveis, imagens das saídas, projetos independentes e testes.

**Versão de referência:** `psutil==7.2.2`, declarada no [arquivo de dependências](../requirements.txt).
**Ambiente de validação dos exemplos:** CPython 3.13.7 no Linux.
O psutil é uma dependência externa, não um módulo da biblioteca padrão.

Os projetos demonstrativos são fictícios e independentes do SystemMonitor.
Eles não alteram a implementação do monitor, não precisam de banco de dados e não coletam dados pela rede.
O Rich é utilizado somente em um exemplo opcional, identificado como tal.

## Sumário

- [1. Introdução e instalação](#1-introdução-e-instalação)
- [2. Fundamentos e APIs principais](#2-fundamentos-e-apis-principais)
- [3. CPU e memória](#3-cpu-e-memória)
- [4. Discos, rede e sensores](#4-discos-rede-e-sensores)
- [5. Processos, exceções e desempenho](#5-processos-exceções-e-desempenho)
- [6. Exemplos práticos em outros projetos](#6-exemplos-práticos-em-outros-projetos)
  - [6.1. Verificador para um renderizador](#61-verificador-para-um-renderizador)
  - [6.2. Executor de um lote próprio](#62-executor-de-um-lote-próprio)
  - [6.3. Exportador de amostras JSON e CSV](#63-exportador-de-amostras-json-e-csv)
  - [6.4. Apresentação opcional com Rich e COLORS](#64-apresentação-opcional-com-rich-e-colors)
- [7. Boas práticas e problemas comuns](#7-boas-práticas-e-problemas-comuns)
- [8. Testes, imagens e referências](#8-testes-imagens-e-referências)

## 1. Introdução e instalação

### Quando utilizar

Use psutil para consultar recursos do sistema ou investigar o comportamento de uma aplicação.
A biblioteca apresenta dados do sistema operacional: ela não explica sozinha a causa de lentidão,
não mantém um histórico e não desenha uma interface de terminal.

| Necessidade | Recurso |
| --- | --- |
| Uso percentual de CPU | `cpu_percent()` |
| CPUs lógicas e núcleos físicos | `cpu_count()` |
| Memória disponível e percentual | `virtual_memory()` |
| Utilização de swap | `swap_memory()` |
| Espaço do volume que contém um caminho | `disk_usage()` |
| Contadores de leitura e escrita de disco | `disk_io_counters()` |
| Tráfego acumulado de rede | `net_io_counters()` |
| Interfaces e estado de conexão local | `net_if_stats()` e `net_if_addrs()` |
| Temperatura, ventoinhas e bateria | APIs `sensors_*`, quando disponíveis |
| Consultar o próprio processo | `Process()` |
| Percorrer processos | `process_iter()` |
| Executar um filho e consultar seus recursos | `psutil.Popen()` |
| Exibir dados no terminal | `print()` ou, opcionalmente, [Rich](rich.md) |

### Instalar e conferir

Use o interpretador do ambiente em que os exemplos serão executados:

```bash
python --version
python -m pip install "psutil==7.2.2"
python -c "import psutil; print(psutil.__version__)"
```

Se a versão já estiver instalada no ambiente existente, não é necessário reinstalar nem criar outro ambiente.
A disponibilidade de um wheel depende de plataforma, arquitetura e versão do Python.
Uma instalação a partir do código-fonte pode precisar de compilador e cabeçalhos de desenvolvimento.

Não salve seus exemplos como `psutil.py`: esse nome pode fazer o Python importar seu arquivo em vez da biblioteca.
Cada bloco abaixo indica um nome sem esse conflito.

### Consultas reais e capturas simuladas

As imagens ilustradas como **simulação** vêm da execução dos próprios exemplos com respostas controladas
por `unittest.mock.patch`. Os valores não representam esta máquina.
Os dublês `SimpleNamespace` contêm somente os campos consumidos no exemplo; não são tipos retornados pelo psutil.

Os patches são restaurados ao sair dos contextos.
Eles não acrescentam suporte de hardware e não devem ser mantidos em um coletor real.
Para consultar dados reais, use as mesmas chamadas fora dos patches, com tratamento de erros.
O primeiro programa e as consultas ao próprio processo já demonstram esse uso sem simulação.

Não publique nomes de processos, argumentos, variáveis de ambiente, IPs, MACs, usuários ou caminhos
sem revisão. Escritas demonstrativas ocorrem somente em pastas temporárias.
Nenhum exemplo procura processos de terceiros para encerrar ou alterar.

### Primeiro programa com leituras reais

Salve como `psutil_primeiro.py`:

```python
# arquivo: psutil_primeiro.py
import psutil

try:
    cpu = psutil.cpu_percent(interval=0.1)
    memoria = psutil.virtual_memory()
    processo = psutil.Process()
    rss = processo.memory_info().rss
except (psutil.Error, OSError) as erro:
    print(f"Não foi possível consultar: {type(erro).__name__}")
else:
    print(f"CPU do sistema: {cpu:.1f}%")
    print(f"Memória disponível: {memoria.available / 1024**3:.2f} GiB")
    print(f"Memória utilizada: {memoria.percent:.1f}%")
    print(f"RSS do próprio programa: {rss / 1024**2:.2f} MiB")
```

```bash
python psutil_primeiro.py
```

Esse programa consulta dados reais e aguarda pelo menos o intervalo pedido para medir CPU.
Sua saída varia entre execuções; não há uma imagem com valores fixos para ele.
É uma consulta pontual, não um monitor contínuo.

## 2. Fundamentos e APIs principais

### Valores, unidades e estruturas

Muitas funções retornam **named tuples**: estruturas com campos nomeados, como `memoria.available`.
A disponibilidade de alguns campos depende do sistema operacional.
Quando precisar exportar dados, escolha campos explícitos em vez de assumir a mesma estrutura em todas as máquinas.

| Métrica | Unidade ou significado |
| --- | --- |
| `rss`, `available`, `free`, `read_bytes`, `bytes_recv` | Bytes |
| MiB e GiB | Divisão por `1024**2` e `1024**3`, respectivamente |
| MB e GB | Unidades decimais; não são sinônimos exatos de MiB e GiB |
| `cpu_freq().current` | MHz, quando disponível |
| `net_if_stats()[nome].speed` | Velocidade nominal em megabits por segundo |
| `sensors_temperatures().current` | Celsius por padrão |
| `sensors_fans().current` | RPM |
| `boot_time()` e `Process.create_time()` | Segundos desde a época Unix |
| `cpu_times()` e `Process.cpu_times()` | Tempo acumulado de CPU em segundos |
| `disk_io_counters().read_time` | Milissegundos, quando o campo estiver disponível |

Um contador acumulado de bytes **não é uma taxa**.
Para obter bytes por segundo, calcule uma diferença entre duas amostras e divida pelo intervalo medido.
Para medir esse intervalo, use [time.monotonic()](time.md).

### Consultas do sistema e de um processo

| API | Escopo | Observação |
| --- | --- | --- |
| `psutil.cpu_percent()` | Sistema | Percentual global, ou um valor por CPU com `percpu=True` |
| `psutil.Process().cpu_percent()` | Um processo | Pode superar 100% ao utilizar vários núcleos |
| `psutil.virtual_memory()` | Sistema | `available` e `percent` são referências úteis de disponibilidade |
| `processo.memory_info()` | Um processo | Inclui RSS e VMS; não são equivalentes |
| `processo.memory_full_info()` | Um processo | Pode fornecer USS e PSS; costuma ser mais caro e exigir mais permissões |
| `processo.memory_percent()` | Um processo | Percentual relativo à memória física, com tipo de métrica selecionável |
| `psutil.net_io_counters()` | Sistema ou interface | Não representa tráfego de uma aplicação específica |
| `processo.io_counters()` | Um processo | Disponibilidade e campos variam conforme a plataforma |

Nenhuma sequência de consultas é uma fotografia global perfeitamente atômica.
Os valores podem mudar entre duas chamadas, mesmo dentro da mesma função da aplicação.

## 3. CPU e memória

### CPU global, por núcleo e quantidade de CPUs

```python
# arquivo: psutil_cpu.py
import psutil
from unittest.mock import patch

with (
    patch.object(psutil, "cpu_count", side_effect=[4, 2]),
    patch.object(psutil, "cpu_percent", side_effect=[25.0, [10.0, 20.0, 30.0, 40.0]]),
):
    print("CPU | dados simulados")
    print(f"CPUs lógicas: {psutil.cpu_count(logical=True)}")
    print(f"Núcleos físicos: {psutil.cpu_count(logical=False)}")
    print(f"Utilização global: {psutil.cpu_percent(interval=0.1):.1f}%")
    for indice, percentual in enumerate(psutil.cpu_percent(interval=0.1, percpu=True)):
        print(f"- CPU lógica {indice}: {percentual:.1f}%")
```

```bash
python psutil_cpu.py
```

![Quatro CPUs lógicas, dois núcleos físicos e percentuais simulados de utilização|700](images/psutil/cpu.svg)

Com `interval > 0`, a função mede entre dois momentos e bloqueia durante o intervalo.
O patch desta demonstração devolve valores prontos e não faz a espera.
As consultas global e por CPU reais ocorrem em janelas diferentes; seus números não precisam coincidir exatamente.

`cpu_count()` e `cpu_count(logical=False)` podem retornar `None`.
Não use o resultado como divisor sem verificar se ele é válido e maior que zero.
CPUs visíveis, afinidade do processo e quota de CPU em contêineres também não são a mesma coisa.

### Primeira amostra e consultas sem bloqueio

Com `interval=None` ou `0`, o percentual é calculado em relação à chamada anterior.
**Descarte a primeira leitura**, que não constitui uma amostra útil.
A documentação recomenda pelo menos 0,1 segundo entre consultas desse tipo.

```python
# arquivo: psutil_amostragem.py
import time
from unittest.mock import patch

import psutil

with (
    patch.object(psutil, "cpu_percent", side_effect=[0.0, 12.5, 27.5, 18.0]),
    patch.object(time, "sleep"),
):
    psutil.cpu_percent(interval=None)  # Inicializa a referência; não exibe o valor.
    print("Amostragem simulada | primeira leitura descartada")
    for numero in range(1, 4):
        time.sleep(0.2)
        percentual = psutil.cpu_percent(interval=None)
        print(f"- amostra {numero}: {percentual:.1f}%")
```

```bash
python psutil_amostragem.py
```

![Três amostras simuladas de CPU após descartar a leitura inicial de referência|700](images/psutil/amostragem.svg)

Aqui, a pausa também foi simulada; o programa não demora 0,6 segundo.
No coletor real, mantenha a inicialização e as amostras na mesma thread.
Chamadas adicionais no mesmo fluxo podem modificar a referência usada pelo próximo percentual.
Para uma interface assíncrona, não execute uma chamada bloqueante diretamente no event loop.

`cpu_times_percent()` apresenta percentuais por modo, como usuário e sistema, com o mesmo cuidado de amostragem.
`getloadavg()` indica carga média de 1, 5 e 15 minutos: **não é percentual de CPU**.
No Linux, a carga pode incluir tarefas esperando I/O.
Frequência em MHz também não é uma medida direta de utilização.

### Memória física e swap

```python
# arquivo: psutil_memoria.py
from types import SimpleNamespace
from unittest.mock import patch

import psutil

GIB = 1024**3
memoria_demo = SimpleNamespace(total=16 * GIB, available=10 * GIB, percent=37.5)
swap_demo = SimpleNamespace(total=2 * GIB, used=GIB // 2, percent=25.0)

with (
    patch.object(psutil, "virtual_memory", return_value=memoria_demo),
    patch.object(psutil, "swap_memory", return_value=swap_demo),
):
    memoria = psutil.virtual_memory()
    swap = psutil.swap_memory()
    print("Memória | dados simulados")
    print(f"RAM total: {memoria.total / GIB:.1f} GiB")
    print(f"RAM disponível: {memoria.available / GIB:.1f} GiB")
    print(f"RAM utilizada: {memoria.percent:.1f}%")
    print(f"Swap: {swap.used / GIB:.1f} de {swap.total / GIB:.1f} GiB ({swap.percent:.1f}%)")
```

```bash
python psutil_memoria.py
```

![Memória simulada com dezesseis GiB de RAM, dez disponíveis e swap parcialmente utilizada|700](images/psutil/memoria.svg)

`available` estima quanto pode ser disponibilizado sem recorrer a swap, conforme a plataforma.
`free` representa uma medida diferente; memória em cache não significa automaticamente falta de RAM.
O percentual de `virtual_memory()` é baseado em `total` e `available`.
Não recalcule esse valor usando `used / total` esperando resultado idêntico em todos os sistemas.

Swap pode ter tamanho zero.
Contadores `sin` e `sout` representam volume acumulado de movimentação, não uma velocidade instantânea.

## 4. Discos, rede e sensores

### Espaço disponível e contadores de disco

```python
# arquivo: psutil_discos.py
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import psutil

GIB = 1024**3
uso_demo = SimpleNamespace(total=100 * GIB, used=70 * GIB, free=30 * GIB, percent=70.0)
io_demo = SimpleNamespace(read_bytes=2 * GIB, write_bytes=GIB)

with TemporaryDirectory(prefix="disco-demo-") as pasta:
    with (
        patch.object(psutil, "disk_usage", return_value=uso_demo),
        patch.object(psutil, "disk_io_counters", return_value=io_demo),
    ):
        uso = psutil.disk_usage(pasta)
        contadores = psutil.disk_io_counters()
        print("Volume e I/O | dados simulados")
        print(f"Capacidade: {uso.total / GIB:.0f} GiB")
        print(f"Disponível: {uso.free / GIB:.0f} GiB")
        print(f"Utilização: {uso.percent:.1f}%")
        if contadores is not None:
            print(f"Leitura acumulada: {contadores.read_bytes / GIB:.1f} GiB")
            print(f"Escrita acumulada: {contadores.write_bytes / GIB:.1f} GiB")
```

```bash
python psutil_discos.py
```

![Volume fictício de cem GiB com setenta por cento utilizados e contadores acumulados de I/O|700](images/psutil/discos.svg)

`disk_usage(caminho)` consulta o sistema de arquivos que contém o caminho, não o tamanho da pasta.
Mesmo sem o patch, a pasta temporária do exemplo seria um caminho válido de consulta.
Em sistemas Unix, blocos reservados podem fazer o percentual divergir de uma divisão ingênua por `total`.

`disk_partitions()` consulta volumes montados.
Uma montagem pode desaparecer ou ficar inacessível antes de `disk_usage()`; trate `OSError`.
Opções `all=False` não garantem uma classificação perfeita de todos os volumes.

`disk_io_counters(perdisk=True)` devolve dados por dispositivo.
Sem discos ou contadores disponíveis, o resultado pode ser `None` ou um dicionário vazio.
Não some dispositivos e partições indiscriminadamente: camadas de armazenamento podem gerar dupla contagem.

### Interfaces e tráfego acumulado de rede

```python
# arquivo: psutil_rede.py
from types import SimpleNamespace
from unittest.mock import patch

import psutil

MIB = 1024**2
estado_demo = {"rede-demo": SimpleNamespace(isup=True, speed=1000, mtu=1500)}
io_demo = {"rede-demo": SimpleNamespace(bytes_sent=2 * MIB, bytes_recv=10 * MIB)}

with (
    patch.object(psutil, "net_if_stats", return_value=estado_demo),
    patch.object(psutil, "net_io_counters", return_value=io_demo),
):
    estados = psutil.net_if_stats()
    contadores = psutil.net_io_counters(pernic=True)
    print("Rede | interface e dados simulados")
    for nome, estado in sorted(estados.items()):
        print(f"- {nome}: {'ativa' if estado.isup else 'inativa'}")
        print(f"  velocidade nominal: {estado.speed} Mbit/s | MTU: {estado.mtu} bytes")
        io = contadores.get(nome)
        if io is not None:
            print(f"  recebido: {io.bytes_recv / MIB:.1f} MiB")
            print(f"  enviado: {io.bytes_sent / MIB:.1f} MiB")
```

```bash
python psutil_rede.py
```

![Interface fictícia ativa com velocidade nominal e totais enviados e recebidos|700](images/psutil/rede.svg)

Uma interface ativa **não comprova acesso à Internet**, DNS funcional ou disponibilidade de um serviço.
Velocidade nominal não é a taxa de transferência atual.
`net_if_addrs()` pode revelar IPs e MACs; o exemplo não os consulta.

`net_connections(kind="inet")` enumera conexões, não o conteúdo dos pacotes.
O resultado pode ser incompleto sem privilégios e pode gerar `AccessDenied` em algumas plataformas.
No Linux, algumas conexões podem simplesmente ser omitidas.
Não conclua que uma conexão inexiste apenas porque ela não apareceu na lista.
Endpoints remotos podem estar vazios e o PID associado pode ser `None`.

### Calcular taxas com duas amostras

```python
# arquivo: psutil_taxas.py
import math
import time
from types import SimpleNamespace
from unittest.mock import patch

import psutil

def taxa(anterior, atual, segundos):
    if anterior is None or atual is None:
        return None
    if not math.isfinite(segundos) or segundos <= 0 or atual < anterior:
        return None
    return (atual - anterior) / segundos

MIB = 1024**2
amostras = [
    {"rede-demo": SimpleNamespace(bytes_recv=MIB, bytes_sent=MIB)},
    {"rede-demo": SimpleNamespace(bytes_recv=2 * MIB, bytes_sent=MIB + MIB // 2)},
]
with (
    patch.object(psutil, "net_io_counters", side_effect=amostras),
    patch.object(time, "monotonic", side_effect=[10.0, 10.5]),
    patch.object(time, "sleep"),
):
    inicio = time.monotonic()
    antes = psutil.net_io_counters(pernic=True, nowrap=True)
    time.sleep(0.5)
    depois = psutil.net_io_counters(pernic=True, nowrap=True)
    intervalo = time.monotonic() - inicio

    print(f"Taxas simuladas | intervalo medido: {intervalo:.1f} s")
    for nome in sorted(antes.keys() & depois.keys()):
        recebida = taxa(antes[nome].bytes_recv, depois[nome].bytes_recv, intervalo)
        enviada = taxa(antes[nome].bytes_sent, depois[nome].bytes_sent, intervalo)
        if recebida is None or enviada is None:
            print(f"- {nome}: amostra indisponível; refaça a referência")
        else:
            print(f"- {nome}: recebimento {recebida / MIB:.1f} MiB/s | envio {enviada / MIB:.1f} MiB/s")
```

```bash
python psutil_taxas.py
```

![Taxas simuladas de dois MiB por segundo recebidos e um MiB por segundo enviado|700](images/psutil/taxas.svg)

O relógio e a espera são simulados, mas o cálculo utiliza o intervalo medido, não uma duração presumida.
Uma interface que apareceu, desapareceu ou teve sua identidade alterada precisa de uma referência nova.
Um contador que diminuiu não deve gerar taxa negativa nem ser apresentado automaticamente como tráfego zero.

`nowrap=True` aplica correções de estouro entre chamadas com cache do psutil.
Isso não substitui a identificação de reinícios, substituição de dispositivos e alteração do conjunto de interfaces.
O mesmo princípio de diferença e intervalo se aplica a bytes de I/O de disco.
Uma taxa em MiB/s não é um percentual de CPU nem uma taxa de aplicação específica.

### Temperatura, bateria e ausência de suporte

```python
# arquivo: psutil_sensores.py
from types import SimpleNamespace
from unittest.mock import patch

import psutil

def consultar_opcional(nome):
    funcao = getattr(psutil, nome, None)
    return funcao() if funcao is not None else None

temperaturas_demo = {
    "sensor-demo": [SimpleNamespace(label="CPU fictícia", current=55.0, high=None, critical=90.0)]
}
bateria_demo = SimpleNamespace(percent=76.0, secsleft=psutil.POWER_TIME_UNKNOWN, power_plugged=False)

with (
    patch.object(psutil, "sensors_temperatures", return_value=temperaturas_demo, create=True),
    patch.object(psutil, "sensors_battery", return_value=bateria_demo, create=True),
):
    print("Sensores | dados simulados")
    temperaturas = consultar_opcional("sensors_temperatures")
    if not temperaturas:
        print("Temperaturas: sem leituras disponíveis")
    else:
        for sensores in temperaturas.values():
            for sensor in sensores:
                limite = "não informado" if sensor.high is None else f"{sensor.high:.1f} °C"
                print(f"- {sensor.label}: {sensor.current:.1f} °C | limite alto: {limite}")

    bateria = consultar_opcional("sensors_battery")
    if bateria is None:
        print("Bateria: não disponível")
    else:
        print(f"Bateria: {bateria.percent:.1f}%")
        if bateria.secsleft == psutil.POWER_TIME_UNKNOWN:
            print("Autonomia: desconhecida")
        elif bateria.secsleft == psutil.POWER_TIME_UNLIMITED:
            print("Autonomia: sem contagem de descarga")
        else:
            print(f"Autonomia estimada: {bateria.secsleft / 60:.0f} minutos")
```

```bash
python psutil_sensores.py
```

![Temperatura e bateria simuladas com limite alto ausente e autonomia desconhecida|700](images/psutil/sensores.svg)

`create=True` é usado somente para permitir o cenário simulado onde a API não existe.
Isso não oferece suporte de sensores em um sistema real.
Fora da demonstração, consulte disponibilidade e trate `psutil.Error`, `OSError` ou `NotImplementedError`
conforme a API e a plataforma.

Temperaturas e ventoinhas dependem de sistema, drivers e hardware.
Um dicionário vazio não significa temperatura de zero grau.
`sensors_battery()` pode retornar `None`; `power_plugged` também pode ser `None`.
Não transforme esse estado desconhecido em “desconectado”.
Constantes de autonomia como `POWER_TIME_UNKNOWN` não devem ser convertidas diretamente em minutos.

## 5. Processos, exceções e desempenho

### Consultar o próprio processo com oneshot

```python
# arquivo: psutil_proprio_processo.py
import psutil

try:
    processo = psutil.Process()
    with processo.oneshot():
        rss = processo.memory_info().rss
        threads = processo.num_threads()
except (psutil.NoSuchProcess, psutil.AccessDenied) as erro:
    print(f"Consulta indisponível: {type(erro).__name__}")
else:
    print("Consulta real: somente o próprio programa")
    print(f"RSS retornado em bytes: {isinstance(rss, int) and rss >= 0}")
    print(f"Pelo menos uma thread consultada: {threads >= 1}")
    print("PID, nome, caminhos e argumentos não foram exibidos.")
```

```bash
python psutil_proprio_processo.py
```

![Consulta real ao próprio processo confirmando RSS e threads sem divulgar identificadores|700](images/psutil/proprio-processo.svg)

A imagem mostra validações de estrutura, não os números particulares da máquina.
No seu programa, use `rss / 1024**2` para exibir MiB quando apropriado.
`oneshot()` reaproveita leituras internas compartilhadas por algumas APIs.
Ele não congela o processo, não cria uma transação e não elimina erros de concorrência.

### Principais métodos de Process

| Método | Uso | Cuidado |
| --- | --- | --- |
| `name()`, `exe()`, `cmdline()` | Identificação | Nomes, caminhos e argumentos podem ser sensíveis |
| `create_time()` | Horário de criação | Ajuda a distinguir identidades quando um PID é reutilizado |
| `status()` | Estado do processo | Use constantes como `STATUS_RUNNING`, não traduções para lógica |
| `cpu_percent(interval=...)` | Utilização de CPU do processo | Referência da amostra e valores acima de 100% |
| `memory_info()` | RSS, VMS e campos da plataforma | RSS não é memória exclusivamente pertencente ao processo |
| `memory_full_info()` | Métricas adicionais, como USS e PSS | Custo e permissões superiores |
| `memory_percent(memtype="rss")` | Relação com a memória física | Pode não refletir o limite de um contêiner |
| `num_threads()` e `threads()` | Threads | Detalhes e disponibilidade variam |
| `io_counters()` | I/O acumulado | Não é velocidade instantânea |
| `open_files()` e `net_connections()` | Recursos abertos | Dados privados, permissões e resultados potencialmente incompletos |
| `parent()` e `children()` | Relações de processos | A árvore pode mudar durante a consulta |
| `as_dict(attrs=..., ad_value=None)` | Seleciona atributos | Não peça tudo sem necessidade |
| `is_running()` | Verifica identidade e existência | Não impede desaparecimento imediatamente depois |
| `wait(timeout=...)` | Aguarda término | Pode levantar `psutil.TimeoutExpired` |
| `terminate()`, `kill()`, `suspend()`, `resume()` | Controla execução | Operações com efeito real; não são consultas |
| `nice()`, `ionice()`, `cpu_affinity()`, `rlimit()` | Consulta ou altera recursos, conforme argumentos | Nem todas existem em todas as plataformas; setters exigem cuidado |

Na utilização por processo, **100% corresponde aproximadamente a uma CPU lógica totalmente ocupada**.
Um processo com múltiplas threads pode superar 100%.
Não limite esse valor a 100% nem o compare diretamente com o percentual global sem definir a normalização.
Também descarte a primeira leitura não bloqueante de uma nova instância `Process`.
Recriar a instância a cada amostra prejudica essa referência.

RSS é memória residente; VMS mede espaço de endereço virtual e não RAM física efetivamente utilizada.
Somar RSS de vários processos pode contar páginas compartilhadas mais de uma vez.
USS representa memória exclusiva quando disponível; PSS distribui proporcionalmente memória compartilhada.

### Percorrer somente os atributos necessários

O exemplo seguinte usa processos inteiramente fictícios e não enumera os processos desta máquina:

```python
# arquivo: psutil_listagem.py
from types import SimpleNamespace
from unittest.mock import patch

import psutil

MIB = 1024**2
processos_demo = [
    SimpleNamespace(info={"pid": 4101, "name": "editor-demo", "memory_info": SimpleNamespace(rss=120 * MIB)}),
    SimpleNamespace(info={"pid": 4102, "name": "render-demo", "memory_info": SimpleNamespace(rss=300 * MIB)}),
    SimpleNamespace(info={"pid": 4103, "name": None, "memory_info": None}),
]

with patch.object(psutil, "process_iter", return_value=iter(processos_demo)):
    registros = []
    for processo in psutil.process_iter(attrs=["pid", "name", "memory_info"], ad_value=None):
        try:
            dados = processo.info
            memoria = dados.get("memory_info")
            registros.append({
                "pid": dados["pid"],
                "nome": dados.get("name") or "indisponível",
                "rss": None if memoria is None else memoria.rss,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

print("Processos fictícios | ordem por RSS")
for dados in sorted(registros, key=lambda item: item["rss"] if item["rss"] is not None else -1, reverse=True):
    rss = "indisponível" if dados["rss"] is None else f"{dados['rss'] / MIB:.1f} MiB"
    print(f"- PID {dados['pid']} | {dados['nome']} | RSS: {rss}")
```

```bash
python psutil_listagem.py
```

![Três processos fictícios ordenados por RSS, preservando uma leitura indisponível como tal|700](images/psutil/listagem.svg)

`process_iter(attrs=[...])` deve ser preferido a obter todos os PIDs e construir objetos manualmente.
Com `attrs`, os dados selecionados ficam em `processo.info`.
`ad_value=None` substitui atributos que não puderam ser lidos por permissão ou estado zumbi.
Isso não significa “o processo usa zero memória”.

Na versão 7.2.2, `attrs=[]` solicita todos os atributos disponíveis, podendo ser lento.
`process_iter()` mantém cache de instâncias; desde a versão 6.0, não verifica a reutilização de cada PID
antes de entregar todas as instâncias. Existe `process_iter.cache_clear()` para invalidar esse cache.
Limpar tudo a cada amostra também afeta a reutilização e referências de medição: escolha uma estratégia explícita.

Um PID existente não garante identidade permanente.
Para acompanhar um alvo ao longo do tempo, considere PID e horário de criação, lide com trocas e não presuma
que uma consulta anterior autoriza uma ação administrativa posterior.

### Exceções esperadas

| Exceção | Significado |
| --- | --- |
| `psutil.NoSuchProcess` | O processo não existe mais ou não foi encontrado |
| `psutil.ZombieProcess` | Algumas informações de um processo zumbi não podem ser obtidas |
| `psutil.AccessDenied` | Permissão insuficiente |
| `psutil.TimeoutExpired` | Uma espera do psutil atingiu o limite |
| `OSError` e subclasses | Falha de sistema ou recurso, conforme a chamada |
| `NotImplementedError` ou API ausente | Recurso não implementado ou indisponível na plataforma |

`ZombieProcess` é subclasse de `NoSuchProcess`.
Se quiser diferenciar as duas, capture `ZombieProcess` primeiro.
Permissão insuficiente, processo desaparecido e API sem suporte são estados diferentes.

```python
# arquivo: psutil_erros.py
from unittest.mock import patch

import psutil

cenarios = [
    ("Processo removido", psutil.NoSuchProcess(pid=9991)),
    ("Permissão insuficiente", psutil.AccessDenied(pid=9992)),
]
print("Falhas simuladas | nenhum processo real foi consultado")
for descricao, falha in cenarios:
    with patch.object(psutil, "Process", side_effect=falha):
        try:
            psutil.Process(9991)
        except psutil.NoSuchProcess:
            print(f"- {descricao}: descarte a amostra antiga")
        except psutil.AccessDenied:
            print(f"- {descricao}: informe indisponibilidade, não zero")
```

```bash
python psutil_erros.py
```

![Processo removido e permissão insuficiente tratados como estados distintos na simulação|700](images/psutil/erros.svg)

`pid_exists()` e `is_running()` são consultas, não bloqueios contra mudanças futuras.
Não execute o coletor como administrador apenas para esconder uma falta de permissão.
Evite `except Exception: pass`, pois ele pode encobrir erros de programação.

### Horário de inicialização e portabilidade

`boot_time()` retorna um timestamp; converta-o com [datetime](datetime.md) e fuso explícito.
Ele se baseia no relógio civil e não substitui `monotonic()` para medir duração.
`users()` pode expor identidades e origens de sessão, por isso não é utilizado nas capturas.

No Linux, cgroups, quotas e namespaces podem alterar o significado das métricas.
Não presuma que RAM e CPU globais descrevam exatamente o limite do contêiner.
Afinidade de CPU também não representa, sozinha, uma quota fracionária.
Consulte informações específicas de limites quando isso fizer parte do contrato da aplicação.

Escolha as APIs da versão fixada no projeto.
Documentações de desenvolvimento ou de versões futuras podem utilizar nomes e comportamentos diferentes.
Este guia usa `virtual_memory()`, `swap_memory()` e os demais nomes da versão **7.2.2**.

## 6. Exemplos práticos em outros projetos

Os exemplos abaixo demonstram aplicações fictícias, não funcionalidades do SystemMonitor.
Todas as simulações são identificadas; o executor de lote cria somente um filho próprio e curto.

### 6.1. Verificador para um renderizador

**Objetivo:** avaliar regras fictícias de RAM e disco antes de iniciar uma renderização.
O programa apenas decide e apresenta justificativas; nenhum vídeo é renderizado.

```python
# arquivo: psutil_renderizador.py
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import psutil

GIB = 1024**3

def verificar(pasta):
    memoria = psutil.virtual_memory()
    disco = psutil.disk_usage(pasta)
    motivos = []
    if memoria.available < 2 * GIB:
        motivos.append("menos de 2 GiB de RAM disponível")
    if disco.free < 10 * GIB:
        motivos.append("menos de 10 GiB livres no volume")
    return motivos

cenarios = [("Projeto curto", 3 * GIB, 20 * GIB), ("Projeto amplo", GIB, 8 * GIB)]
with TemporaryDirectory(prefix="render-demo-") as pasta:
    print("Prévia do renderizador | recursos simulados")
    for nome, disponivel, livre in cenarios:
        with (
            patch.object(psutil, "virtual_memory", return_value=SimpleNamespace(available=disponivel)),
            patch.object(psutil, "disk_usage", return_value=SimpleNamespace(free=livre)),
        ):
            motivos = verificar(pasta)
        estado = "APTO" if not motivos else "ADIAR"
        print(f"- {nome}: {estado}")
        for motivo in motivos:
            print(f"  motivo: {motivo}")
```

```bash
python psutil_renderizador.py
```

![Dois cenários fictícios de renderização, um apto e outro adiado por falta de RAM e disco|700](images/psutil/renderizador.svg)

**Como funciona:** as regras recebem somente os campos necessários e não confundem memória livre com disponível.
Os limites são didáticos, não requisitos universais para renderização.

**Para adaptar:** considere tamanho dos dados, picos de uso, concorrência e permissões no destino.
Uma prévia favorável não reserva recursos e não garante que a renderização poderá ser concluída com sucesso.

### 6.2. Executor de um lote próprio

**Objetivo:** criar um pequeno processo Python e consultar sua memória antes de liberar seu trabalho.
O filho espera uma linha de entrada, evitando terminar antes da consulta.
Nenhum PID externo é recebido nem procurado.

```python
# arquivo: psutil_lote.py
import subprocess
import sys

import psutil

codigo = (
    "import sys; "
    "sys.stdin.readline(); "
    "print('Lote fictício concluído: 3 registros')"
)
with psutil.Popen(
    [sys.executable, "-X", "utf8", "-c", codigo],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    encoding="utf-8",
) as filho:
    try:
        rss = filho.memory_info().rss
        print(f"RSS do filho consultado em bytes: {isinstance(rss, int) and rss >= 0}")
        saida, erros = filho.communicate(input="continuar\n", timeout=5)
    except subprocess.TimeoutExpired:
        # Somente o filho criado acima pode ser encerrado por esta limpeza.
        try:
            filho.kill()
        except psutil.NoSuchProcess:
            pass
        filho.communicate(timeout=5)
        raise
    print(saida.strip())
    print(f"Código de saída: {filho.returncode}")
    print(f"stderr vazio: {erros == ''}")
```

```bash
python psutil_lote.py
```

![Filho Python próprio consultado, lote fictício concluído e código de saída zero|700](images/psutil/lote.svg)

**Como funciona:** `psutil.Popen` combina recursos de `subprocess.Popen` e de `Process`.
O programa utiliza o interpretador atual, uma lista de argumentos, código fixo e nenhum shell.
O contexto fecha os fluxos e aguarda o filho.

**Para adaptar:** planeje timeout, código de saída, falhas de leitura e limites de saída.
`communicate()` utiliza `subprocess.TimeoutExpired`; `Process.wait()` utiliza `psutil.TimeoutExpired`.
Encerrar um processo não encerra necessariamente todos os seus descendentes.
Não adapte o exemplo para terminar processos de terceiros sem autorização e uma política explícita.

### 6.3. Exportador de amostras JSON e CSV

**Objetivo:** produzir duas amostras fictícias em UTC, gravar em uma pasta temporária e mostrar o resultado.
Cada percentual de CPU é solicitado com intervalo positivo, sem depender de uma primeira amostra não bloqueante.

```python
# arquivo: psutil_exportacao.py
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import psutil

referencia = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
registros = []
with (
    patch.object(psutil, "cpu_percent", side_effect=[25.0, 40.0]),
    patch.object(psutil, "virtual_memory", side_effect=[
        SimpleNamespace(percent=37.5), SimpleNamespace(percent=50.0),
    ]),
):
    for numero in range(2):
        registros.append({
            "instante_utc": (referencia + timedelta(seconds=numero)).isoformat(),
            "cpu_sistema_percent": psutil.cpu_percent(interval=0.1),
            "memoria_percent": psutil.virtual_memory().percent,
        })

with TemporaryDirectory(prefix="amostras-demo-") as pasta:
    arquivo_json = Path(pasta) / "amostras.json"
    arquivo_csv = Path(pasta) / "amostras.csv"
    with arquivo_json.open("w", encoding="utf-8") as arquivo:
        json.dump(registros, arquivo, ensure_ascii=False, indent=2, allow_nan=False)
    with arquivo_csv.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(registros[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(registros)
    print("Exportação simulada | arquivos temporários")
    print("JSON:")
    print(arquivo_json.read_text(encoding="utf-8"))
    print("CSV:")
    print(arquivo_csv.read_text(encoding="utf-8"), end="")
```

```bash
python psutil_exportacao.py
```

![Duas amostras fictícias com horários UTC exportadas em JSON e CSV|700](images/psutil/exportacao.svg)

**Para adaptar:** utilize timestamps reais com fuso, versão do formato, unidades claras e retenção de histórico.
Os horários aqui são fixos e a espera não acontece porque as leituras estão simuladas.
Os arquivos demonstrativos desaparecem ao sair do contexto.
Veja os guias de [JSON](json.md), [CSV](csv.md), [datetime](datetime.md) e [time](time.md).

### 6.4. Apresentação opcional com Rich e COLORS

**Objetivo:** separar coleta e apresentação, usando um dicionário local de cores.
Este exemplo adicional exige **Rich** e não importa componentes nem a paleta do SystemMonitor.
Os demais exemplos deste guia não dependem dele.

```python
# arquivo: psutil_painel_rich.py
from types import SimpleNamespace
from unittest.mock import patch

import psutil
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

COLORS = {
    "background": "#10151D",
    "foreground": "#F8F8F2",
    "cyan": "#8BE9FD",
    "green": "#50FA7B",
}

with (
    patch.object(psutil, "cpu_percent", return_value=25.0),
    patch.object(psutil, "virtual_memory", return_value=SimpleNamespace(percent=37.5)),
):
    dados = {"CPU do sistema": psutil.cpu_percent(interval=0.1),
             "Memória utilizada": psutil.virtual_memory().percent}

tabela = Table(expand=True, header_style=f"bold {COLORS['cyan']}")
tabela.add_column("Recurso")
tabela.add_column("Utilização", justify="right")
for nome, percentual in dados.items():
    tabela.add_row(Text(nome), Text(f"{percentual:.1f}%", style=COLORS["green"]))

console = Console()
console.print(
    Panel(
        tabela,
        title="Recursos fictícios | psutil + Rich",
        subtitle="Dados simulados",
        border_style=COLORS["cyan"],
        style=f"{COLORS['foreground']} on {COLORS['background']}",
    )
)
```

```bash
python psutil_painel_rich.py
```

![Painel Rich com paleta hexadecimal local e percentuais simulados de CPU e memória|700](images/psutil/painel-rich.svg)

**Como funciona:** o psutil fornece dados; Rich, `Panel`, `Table` e `Text` cuidam da visualização.
As cores de `COLORS` são strings; passe uma chave específica para `style`, não o dicionário inteiro.
Para estilos semânticos reutilizáveis, combine a paleta com `Theme`, conforme o [guia do Rich](rich.md).

## 7. Boas práticas e problemas comuns

### Coleta e desempenho

- Selecione somente os atributos necessários, especialmente ao percorrer muitos processos.
- Utilize `oneshot()` para consultas relacionadas, sem supor consistência transacional.
- Evite `memory_full_info()`, mapas de memória ou conexões completas em toda atualização rápida.
- Não coloque `interval=1` dentro de um laço de cem processos: isso pode adicionar cerca de cem segundos de espera.
- Para CPU de vários processos, inicialize referências, aguarde uma janela comum e mantenha identidades válidas.
- Não use pausas ocupadas; planeje cadência, cancelamento e tratamento de atraso.
- Separe falha de coleta, regra de negócio e apresentação.
- Diferencie valor zero, amostra inicial, ausência de suporte e falta de permissão.
- Não trate um único pico como prova de vazamento de memória ou travamento.
- Planeje limites e retenção antes de armazenar métricas continuamente.

### Segurança e portabilidade

- Comece com permissões comuns e colete o mínimo necessário.
- Não registre `cmdline()`, `environ()`, usuários, arquivos abertos ou endereços sem justificativa.
- Não use uma lista de nomes como autorização para encerrar processos.
- Teste no sistema de destino; APIs, campos, privilégios e significado dos valores podem variar.
- Uma medição de CPU de processo acima de 100% não é necessariamente um erro.
- Não suponha que todo `Process` continue existindo entre duas chamadas.
- Em contêineres, valide explicitamente se você precisa de métricas do host, do namespace ou da quota.
- Não use uma captura simulada como evidência de desempenho real.

### Diagnóstico rápido

| Sintoma | Causa provável | Orientação |
| --- | --- | --- |
| `ModuleNotFoundError: psutil` | Dependência ausente no interpretador em uso | Confira `python -m pip show psutil` |
| Instalação pede compilador | Wheel indisponível para o ambiente | Consulte requisitos oficiais de build |
| CPU inicial em 0% | Primeira leitura não bloqueante sem referência útil | Inicialize e aguarde antes de exibir |
| CPU do processo acima de 100% | Trabalho em mais de uma CPU lógica | Preserve a métrica e explique a escala |
| Uso de RAM parece diferente de outro utilitário | Campos ou definições diferentes | Compare `available`, RSS, cache e escopo |
| Disco de uma pasta parece grande demais | Consulta mede o volume, não a árvore de arquivos | Use inventário de arquivos para tamanho de pasta |
| Rede mostra números enormes | Contadores acumulados confundidos com taxa | Calcule deltas e intervalo monotônico |
| Processo desaparece durante a coleta | Término ou reutilização de PID | Trate exceções e atualize a identidade |
| Dados de processo retornam `None` | Atributo indisponível com `ad_value=None` | Não converta para uso zero |
| Sensores ausentes | Falta de API, driver, hardware ou suporte | Use estados de indisponibilidade |
| Lista de conexões incompleta | Restrições do sistema e privilégios | Não assuma que ausência é prova de inexistência |
| Valor não cabe em um limite do banco | CPU global e CPU por processo usam escalas diferentes | Revise o contrato da métrica, não corte o dado silenciosamente |

## 8. Testes, imagens e referências

### Testes reproduzíveis com dados controlados

Salve como `psutil_testes.py`. Os testes simulam consultas e não dependem da carga do computador:

```python
# arquivo: psutil_testes.py
import math
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import psutil

def coletar_resumo():
    return {
        "cpu": psutil.cpu_percent(interval=0.1),
        "disponivel": psutil.virtual_memory().available,
    }

def calcular_taxa(anterior, atual, segundos):
    if anterior is None or atual is None:
        return None
    if not math.isfinite(segundos) or segundos <= 0 or atual < anterior:
        return None
    return (atual - anterior) / segundos

def ler_rss(pid):
    try:
        return psutil.Process(pid).memory_info().rss
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None

class TestPsutil(unittest.TestCase):
    def test_coleta_seleciona_campos(self):
        with (
            patch.object(psutil, "cpu_percent", return_value=25.0) as cpu,
            patch.object(psutil, "virtual_memory", return_value=SimpleNamespace(available=4096)),
        ):
            self.assertEqual(coletar_resumo(), {"cpu": 25.0, "disponivel": 4096})
            cpu.assert_called_once_with(interval=0.1)

    def test_taxa_valida(self):
        self.assertEqual(calcular_taxa(100, 300, 2), 100)

    def test_taxa_zero_legitima(self):
        self.assertEqual(calcular_taxa(100, 100, 2), 0)

    def test_intervalo_invalido(self):
        for intervalo in [0, -1, float("nan"), float("inf")]:
            with self.subTest(intervalo=intervalo):
                self.assertIsNone(calcular_taxa(100, 300, intervalo))

    def test_contador_reiniciado(self):
        self.assertIsNone(calcular_taxa(300, 100, 2))

    def test_amostra_ausente(self):
        self.assertIsNone(calcular_taxa(None, 100, 2))

    def test_processo_sem_permissao(self):
        with patch.object(psutil, "Process", side_effect=psutil.AccessDenied(pid=9001)):
            self.assertIsNone(ler_rss(9001))

    def test_processo_desaparecido(self):
        with patch.object(psutil, "Process", side_effect=psutil.NoSuchProcess(pid=9001)):
            self.assertIsNone(ler_rss(9001))

    def test_rss_zero_nao_e_ausencia(self):
        with patch.object(psutil, "Process") as fabrica:
            fabrica.return_value.memory_info.return_value = SimpleNamespace(rss=0)
            self.assertEqual(ler_rss(9001), 0)

    def test_cpu_de_processo_preserva_escala(self):
        with patch.object(psutil, "Process") as fabrica:
            fabrica.return_value.cpu_percent.return_value = 175.0
            processo = psutil.Process(9001)
            self.assertEqual(processo.cpu_percent(interval=0.1), 175.0)

if __name__ == "__main__":
    unittest.main()
```

```bash
python psutil_testes.py -v
```

Esses testes validam o comportamento do código nos cenários escolhidos.
Eles não comprovam disponibilidade de sensores nem a compatibilidade com um sistema operacional diferente.

### Testes de integração limitados e sem dados privados

O arquivo seguinte consulta recursos reais, sem listar processos, usuários ou conexões:

```python
# arquivo: psutil_integracao.py
import math
import unittest

import psutil

class TestPsutilReal(unittest.TestCase):
    def test_memoria_tem_total_positivo(self):
        memoria = psutil.virtual_memory()
        self.assertGreater(memoria.total, 0)
        self.assertGreaterEqual(memoria.available, 0)

    def test_rss_do_proprio_programa(self):
        rss = psutil.Process().memory_info().rss
        self.assertIsInstance(rss, int)
        self.assertGreaterEqual(rss, 0)

    def test_percentual_de_cpu_global(self):
        percentual = psutil.cpu_percent(interval=0.1)
        self.assertTrue(math.isfinite(percentual))
        self.assertGreaterEqual(percentual, 0)
        self.assertLessEqual(percentual, 100)

if __name__ == "__main__":
    unittest.main()
```

```bash
python psutil_integracao.py -v
```

Esses testes esperam um ambiente com as consultas básicas disponíveis.
Uma falha por permissão ou suporte precisa ser investigada, não ocultada.
Não compare percentuais reais, PIDs, quantidades de processos ou RSS com um valor fixo em testes.
Os testes demonstrativos não são adicionados automaticamente à suíte da aplicação.

### Como as imagens foram produzidas

As imagens ficam em [`docs/images/psutil/`](images/psutil/).
São capturas estáticas da saída dos scripts, com moldura e título de apresentação.
Os exemplos comuns preservam o texto sem acrescentar cores que o programa não produz.
O exemplo opcional com Rich utiliza a renderização real de seus componentes e da paleta local.

- As simulações são controladas no próprio código, não por substituição manual dos números nas imagens.
- A consulta ao próprio processo e o executor de lote mostram validações sem expor valores identificadores.
- Os arquivos SVG usam fontes locais, sem scripts ou downloads de fontes.
- Datas e dados de exportação são fictícios.
- Nenhum endereço real, lista de processos do computador ou nome de usuário aparece nas capturas.

Para reproduzir o texto, salve o bloco com o nome indicado e execute seu comando.
O programa com leituras reais apresenta valores variáveis e não deve ser confundido com as simulações.
Para exportar um painel Rich em SVG, consulte a [seção de exportação](rich.md#exportar-texto-html-e-imagens-svg).

### Referências oficiais

As referências `stable` podem mudar com novas versões.
Para conferir a implementação e os nomes correspondentes ao projeto, utilize também a referência fixada em 7.2.2.

- [Documentação estável do psutil](https://psutil.readthedocs.io/en/stable/)
- [Documentação na tag release-7.2.2](https://github.com/giampaolo/psutil/blob/release-7.2.2/docs/index.rst)
- [Instalação na tag release-7.2.2](https://github.com/giampaolo/psutil/blob/release-7.2.2/INSTALL.rst)
- [CPU e amostragem](https://psutil.readthedocs.io/en/stable/#psutil.cpu_percent)
- [Memória física](https://psutil.readthedocs.io/en/stable/#psutil.virtual_memory)
- [Uso de disco](https://psutil.readthedocs.io/en/stable/#psutil.disk_usage)
- [Contadores de rede](https://psutil.readthedocs.io/en/stable/#psutil.net_io_counters)
- [Sensores](https://psutil.readthedocs.io/en/stable/#sensors)
- [Processos e atributos](https://psutil.readthedocs.io/en/stable/#psutil.process_iter)
- [Process.oneshot](https://psutil.readthedocs.io/en/stable/#psutil.Process.oneshot)
- [Exceções](https://psutil.readthedocs.io/en/stable/#exceptions)
- [psutil.Popen](https://psutil.readthedocs.io/en/stable/#psutil.Popen)
- [Exemplos oficiais da versão 7.2.2](https://github.com/giampaolo/psutil/tree/release-7.2.2/scripts)
- [Histórico de mudanças da versão 7.2.2](https://github.com/giampaolo/psutil/blob/release-7.2.2/HISTORY.rst)

Veja também os guias de [time](time.md), [datetime](datetime.md), [subprocess](subprocess.md),
[logging](logging.md), [JSON](json.md), [CSV](csv.md) e [Rich](rich.md).

Voltar ao [README](../README.md).
