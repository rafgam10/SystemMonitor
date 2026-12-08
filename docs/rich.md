# Guia completo do Rich

O **Rich** é uma biblioteca Python para apresentar informações no terminal com cores, tabelas, painéis,
árvores, barras de progresso e mensagens de diagnóstico.
Este guia vai da primeira impressão até exemplos completos, testes e exportação de imagens.

**Versão de referência:** `rich==15.0.0`, declarada no [arquivo de dependências](../requirements.txt).
Essa versão exige **Python 3.9 ou superior**. Os exemplos utilizam apenas Rich e a biblioteca padrão do Python.

Ter o Rich como dependência não significa que uma interface já esteja implementada.
Os projetos do módulo 6 são fictícios, independentes e não representam funcionalidades do SystemMonitor.

Os exemplos visuais incluem imagens da saída junto ao código.
Nas seções sobre animações, as prévias são capturas estáticas de um estado durante a execução.
Cores e fontes podem variar conforme o terminal; os textos e a organização correspondem aos exemplos apresentados.

## Sumário

- [1. Introdução e instalação](#1-introdução-e-instalação)
- [2. Fundamentos](#2-fundamentos)
- [3. Componentes visuais](#3-componentes-visuais)
- [4. Atualização dinâmica do terminal](#4-atualização-dinâmica-do-terminal)
- [5. Recursos adicionais](#5-recursos-adicionais)
- [6. Exemplos práticos em outros projetos](#6-exemplos-práticos-em-outros-projetos)
  - [6.1. Dashboard de uma loja virtual](#61-dashboard-de-uma-loja-virtual)
  - [6.2. Gerenciador de downloads](#62-gerenciador-de-downloads)
  - [6.3. Organizador de tarefas](#63-organizador-de-tarefas)
  - [6.4. Explorador de diretórios](#64-explorador-de-diretórios)
  - [6.5. Pipeline de testes e implantação](#65-pipeline-de-testes-e-implantação)
- [7. Boas práticas e problemas comuns](#7-boas-práticas-e-problemas-comuns)
- [8. Testes, exportação e referências](#8-testes-exportação-e-referências)

## 1. Introdução e instalação

### Quando utilizar

O Rich é útil em ferramentas de linha de comando, scripts administrativos, relatórios locais e utilitários
de desenvolvimento. Ele organiza a **apresentação** das informações: não coleta dados, baixa arquivos,
executa testes ou armazena registros por conta própria.

| Necessidade                                 | Recurso indicado                                 |
| ------------------------------------------- | ------------------------------------------------ |
| Destacar uma mensagem                       | `Console` e `Text`                               |
| Comparar registros                          | `Table`                                          |
| Separar informações em blocos               | `Panel`                                          |
| Organizar uma tela                          | `Layout`, `Columns`, `Align` e `Group`           |
| Mostrar hierarquias                         | `Tree`                                           |
| Atualizar uma região do terminal            | `Live`                                           |
| Acompanhar trabalho mensurável              | `Progress`                                       |
| Indicar uma espera sem percentual conhecido | `Status`                                         |
| Solicitar respostas                         | `Prompt`, `IntPrompt`, `FloatPrompt` e `Confirm` |
| Melhorar mensagens de diagnóstico           | `RichHandler`, tracebacks e `inspect`            |

O Rich não substitui um framework web ou um sistema de widgets com navegação por teclado.
Para aplicações de terminal com formulários, foco, eventos e componentes interativos, considere também
o [Textual](https://textual.textualize.io/), um projeto separado.

### Instalar e conferir

Use o interpretador do ambiente em que os exemplos serão executados:

```bash
python --version
python -m pip install "rich==15.0.0"
python -c "from importlib.metadata import version; print(version('rich'))"
```

Se a dependência já estiver instalada no ambiente existente, não é necessário reinstalá-la nem criar outro
ambiente virtual. Usar `python -m pip` ajuda a instalar no mesmo interpretador chamado por `python`.

Para visualizar a demonstração incluída na biblioteca:

```bash
python -m rich
```

Esse comando apresenta recursos do Rich; não inicia a aplicação deste repositório.
O pacote separado `rich-cli` não é necessário para os exemplos deste guia.

### Primeiro programa

Salve como `primeiro_rich.py`:

```python
# arquivo: primeiro_rich.py
from rich.console import Console

console = Console()
console.print("[bold green]Olá, Rich![/]")
console.print("Informações importantes", style="cyan")
console.rule("Primeiro programa")
```

**Saída do exemplo:**

![Saudação verde, mensagem ciano e linha divisória com o título Primeiro programa|700](images/rich/primeiro-programa.svg)

Execute:

```bash
python primeiro_rich.py
```

Em um terminal compatível, a primeira linha aparece verde e em negrito.
Se a saída for redirecionada para um arquivo, o Rich normalmente remove os códigos de controle do terminal.
As palavras continuam disponíveis mesmo quando não há cores.

## 2. Fundamentos

### Console e as formas de imprimir

`Console` coordena a renderização, considera a largura disponível e detecta capacidades do terminal.
Em uma aplicação, normalmente basta compartilhar uma instância entre os componentes da interface.

| Forma | Comportamento |
| --- | --- |
| `print()` do Python | Imprime texto e representações comuns, sem interpretar markup do Rich |
| `rich.print()` | Atalho para imprimir conteúdo formatado usando o console padrão do Rich |
| `console.print()` | Oferece controle explícito sobre console, estilos, largura e destino |
| `console.log()` | Acrescenta informações de diagnóstico, como horário e localização da chamada |
| `console.out()` | Saída mais direta, sem a formatação de estruturas e a quebra de linhas de `print()` |

Evite sobrescrever o nome do `print()` nativo quando isso puder confundir:

```python
# arquivo: formas_de_imprimir.py
from rich import print as rich_print
from rich.console import Console

console = Console()

print("[green]O print nativo não interpreta estas tags.[/green]")
rich_print("[green]O atalho do Rich interpreta as tags.[/green]")
console.print({"produto": "Livro", "quantidade": 3})
console.log("Mensagem de diagnóstico")
```

### Cores, estilos e markup

O markup utiliza tags entre colchetes. `[/]` encerra o estilo aberto mais recentemente.

```python
# arquivo: estilos.py
from rich.console import Console

console = Console()
console.print("[bold]Negrito[/] e [italic]itálico[/]")
console.print("[green]Sucesso[/] | [yellow]Atenção[/] | [red]Falha[/]")
console.print("Texto com fundo", style="bold white on blue")
console.print("Cor RGB", style="#7dd3fc")
console.print("[link=https://rich.readthedocs.io/]Documentação oficial[/link]")
```

**Saída do exemplo:**

![Negrito, itálico, cores de estado, fundo azul, cor RGB e texto de um hyperlink|700](images/rich/estilos.svg)

Você pode combinar estilos como `bold`, `italic`, `underline`, `dim` e cores.
A aparência depende do terminal; hyperlinks só são clicáveis onde houver suporte.
Não dependa apenas de uma cor para comunicar sucesso ou falha: escreva também o significado.

Tags incompatíveis, como `[bold]texto[/red]`, podem causar `MarkupError`.
Prefira encerrar as tags explicitamente em mensagens longas.

### Textos externos e escape

Não monte markup diretamente com nomes, mensagens de APIs ou outros valores externos.
Um valor contendo `[red]` pode ser interpretado como estilo.

```python
# arquivo: texto_seguro.py
from rich.console import Console
from rich.markup import escape
from rich.text import Text

console = Console()
nome = "[red]nome informado pelo usuário[/red]"

# Escape apenas a parte externa quando houver markup intencional ao redor.
console.print(f"Cliente: [bold]{escape(nome)}[/]")

# Sem markup, os colchetes permanecem literais.
console.print(nome, markup=False, highlight=False)

# Text também permite tratar o conteúdo como texto, sem interpretar tags.
console.print(Text(nome, style="cyan"))
```

**Saída do exemplo — os colchetes permanecem literais nas três formas:**

![Conteúdo com tags red preservadas como texto, usando escape, markup desativado e Text|700](images/rich/texto-seguro.svg)

`escape()` protege contra interpretação de **markup**. Ele não remove dados sensíveis nem deve ser tratado
como um sanitizador geral de caracteres de controle de terminal.
Em entradas não confiáveis, normalize também controles e quebras de linha conforme a necessidade da aplicação.

`markup=False` em `console.print()` não deve ser usado como garantia para conteúdo já interpretado por outros
componentes. Para células de tabelas, rótulos de árvores e painéis com dados externos, prefira objetos `Text`.

### Text e estilos por trecho

`Text` permite construir conteúdo formatado sem concatenar tags:

```python
# arquivo: texto_por_trecho.py
from rich.console import Console
from rich.text import Text

console = Console()
mensagem = Text("Pedido: ", style="bold")
mensagem.append("#1042", style="cyan")
mensagem.append(" confirmado", style="green")
mensagem.stylize("underline", 0, 6)

console.print(mensagem)
console.print(Text.from_markup("[yellow]Markup conhecido e controlado[/]"))
```

**Saída do exemplo:**

![Pedido com rótulo sublinhado, número ciano e confirmação verde, seguido de texto amarelo|700](images/rich/texto-por-trecho.svg)

Os índices de `stylize()` funcionam como uma fatia: incluem o início e excluem o fim.
Use `Text.from_markup()` apenas quando realmente desejar interpretar markup.

### Alinhamento e quebra de linhas

```python
# arquivo: alinhamento.py
from rich.console import Console

console = Console(width=36)
console.print("Título centralizado", justify="center", style="bold")
console.print("Valor: R$ 89,90", justify="right")
console.print("identificador-muito-longo-para-a-coluna", overflow="ellipsis", no_wrap=True)
console.print("Uma mensagem longa será quebrada de acordo com a largura disponível.")
```

**Saída do exemplo em 36 colunas:**

![Título centralizado, valor à direita, identificador truncado e mensagem quebrada em linhas|454](images/rich/alinhamento.svg)

| Opção | Efeito |
| --- | --- |
| `justify="left"`, `"center"` ou `"right"` | Define o alinhamento horizontal |
| `overflow="fold"` | Distribui conteúdo excedente por mais linhas |
| `overflow="crop"` | Corta o excesso |
| `overflow="ellipsis"` | Indica o corte com reticências |
| `no_wrap=True` | Desativa a quebra de linhas do texto |
| `soft_wrap=True` | Deixa a quebra para o terminal, em vez de inserir quebras pelo Rich |
| `width=...` em `Console` | Fixa a largura, útil em exportações e testes |

Na interface normal, prefira a largura detectada automaticamente.
Uma largura fixa maior que a janela pode causar cortes ou quebras indesejadas.

## 3. Componentes visuais

### Tabelas com Table

```python
# arquivo: tabela.py
from rich import box
from rich.console import Console
from rich.table import Table
from rich.text import Text

console = Console()
tabela = Table(title="Catálogo", box=box.ROUNDED, header_style="bold cyan")
tabela.add_column("Código", no_wrap=True)
tabela.add_column("Produto", overflow="ellipsis")
tabela.add_column("Estoque", justify="right")
tabela.add_column("Preço", justify="right")

tabela.add_row("L-01", Text("Livro de Python"), "12", "R$ 89,90")
tabela.add_row("L-02", Text("Guia de testes"), "5", "R$ 69,90")

console.print(tabela)
```

**Saída do exemplo:**

![Tabela Catálogo com dois livros, códigos, estoques e preços alinhados à direita|700](images/rich/tabela.svg)

- `add_column()` define a estrutura; `add_row()` acrescenta os dados.
- Use `justify="right"` para facilitar comparações numéricas.
- `no_wrap=True` é útil para identificadores curtos, mas pode apertar as demais colunas.
- `width`, `min_width`, `max_width` e `ratio` ajudam a distribuir espaço entre colunas.
- `expand=True` em `Table` ocupa a largura disponível.
- `show_lines=True` separa as linhas; `show_footer=True` habilita rodapés de colunas.
- `box=box.ASCII` é uma alternativa para ambientes com problemas de caracteres de borda.

Os valores de células devem ser strings ou objetos renderizáveis, como `Text`.
Formate números e datas antes de adicioná-los; a tabela não realiza cálculos.

### Painéis com Panel

```python
# arquivo: painel.py
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()
conteudo = Text("3 pedidos aguardam revisão.\nNenhuma ação foi executada.", style="yellow")

console.print(
    Panel(
        conteudo,
        title="Aviso",
        subtitle="Exemplo fictício",
        border_style="yellow",
        padding=(1, 2),
    )
)
console.print(Panel.fit("Operação concluída", border_style="green"))
```

**Saída do exemplo — painel expandido e painel ajustado ao conteúdo:**

![Aviso amarelo com espaçamento interno e painel verde compacto de operação concluída|700](images/rich/painel.svg)

`Panel` normalmente ocupa a largura disponível. `Panel.fit()` ajusta a largura ao conteúdo.
Em `padding=(1, 2)`, o primeiro valor representa o espaçamento vertical e o segundo, o horizontal.

### Telas com Layout

`Layout` divide o espaço em regiões nomeadas. `split_column()` organiza de cima para baixo;
`split_row()` organiza lado a lado.

```python
# arquivo: layout.py
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel

console = Console(height=14)
layout = Layout(name="raiz")
layout.split_column(
    Layout(name="cabecalho", size=3),
    Layout(name="corpo", ratio=1),
    Layout(name="rodape", size=3),
)
layout["corpo"].split_row(
    Layout(name="menu", ratio=1, minimum_size=18),
    Layout(name="conteudo", ratio=3),
)

layout["cabecalho"].update(Panel("Portal editorial", border_style="cyan"))
layout["menu"].update(Panel("Artigos\nAutores\nRevisões", title="Menu"))
layout["conteudo"].update(Panel("12 artigos aguardam revisão.", title="Resumo"))
layout["rodape"].update(Panel("Dados demonstrativos", border_style="dim"))

console.print(layout)
```

**Saída do exemplo em uma área de 14 linhas:**

![Layout do Portal editorial com cabeçalho, menu lateral, resumo e rodapé|700](images/rich/layout.svg)

`size` reserva uma quantidade fixa de linhas ou colunas; `ratio` distribui o espaço restante.
`minimum_size` define um limite mínimo, mas não cria espaço quando o terminal é pequeno demais.
É possível ocultar uma região com `layout["menu"].visible = False`.

Layouts usam a altura disponível, por isso os exemplos estáticos definem uma altura limitada.
Para uma aplicação dinâmica, combine-os com `Live` e adapte regiões a janelas pequenas.

### Columns, Align e Group

```python
# arquivo: agrupamento.py
from rich.align import Align
from rich.columns import Columns
from rich.console import Console, Group
from rich.panel import Panel
from rich.text import Text

console = Console()
resumo = Group(
    Align.center(Text("Clube de leitura", style="bold cyan")),
    Text("Próximo encontro: sábado, 15h.", justify="center"),
)
cartoes = [
    Panel.fit("24 participantes", title="Comunidade", border_style="cyan"),
    Panel.fit("3 livros em discussão", title="Leituras", border_style="green"),
]

console.print(resumo)
console.print(Columns(cartoes, equal=True, expand=True))
```

**Saída do exemplo:**

![Título e encontro centralizados acima de dois cartões lado a lado sobre comunidade e leituras|700](images/rich/agrupamento.svg)

- `Group` reúne renderizáveis verticalmente, como um único conteúdo.
- `Align` posiciona um renderizável dentro do espaço disponível.
- `Columns` distribui itens em colunas e pode reorganizá-los quando a largura muda.
- `Layout` é mais indicado quando regiões precisam de nomes, tamanhos e atualizações individuais.

### Hierarquias com Tree

```python
# arquivo: arvore.py
from rich.console import Console
from rich.text import Text
from rich.tree import Tree

console = Console()
arvore = Tree("[bold]Cursos[/]")
python = arvore.add("Python")
python.add(Text("Fundamentos"))
python.add(Text("Testes automatizados"))
arvore.add("Banco de dados").add("SQL")

console.print(arvore)
```

**Saída do exemplo:**

![Árvore de cursos com ramificações Python e Banco de dados e seus respectivos conteúdos|700](images/rich/arvore.svg)

`Tree` não consulta pastas ou outras fontes de dados automaticamente.
Cada chamada a `add()` cria um nó e devolve a ramificação que pode receber filhos.

### Temas e nomes semânticos

```python
# arquivo: tema.py
from rich.console import Console
from rich.theme import Theme

tema = Theme(
    {
        "sucesso": "bold green",
        "aviso": "yellow",
        "erro": "bold red",
        "titulo": "bold cyan",
    }
)
console = Console(theme=tema)
console.print("[titulo]Resultado da importação[/]")
console.print("18 registros importados", style="sucesso")
console.print("2 registros precisam de revisão", style="aviso")
```

**Saída do exemplo:**

![Título ciano, mensagem de sucesso verde e aviso amarelo definidos por nomes de estilos|700](images/rich/tema.svg)

Centralizar estilos em um tema evita espalhar escolhas de cores por toda a aplicação.
Isso também facilita oferecer uma alternativa com contraste mais adequado.

## 4. Atualização dinâmica do terminal

### Live: atualizar sem imprimir uma tela inteira a cada passo

```python
# arquivo: live.py
from time import sleep

from rich.console import Console
from rich.live import Live
from rich.panel import Panel

console = Console()

try:
    with Live(console=console, refresh_per_second=4) as live:
        for quantidade in range(1, 6):
            painel = Panel(
                f"[cyan]{quantidade} de 5 documentos analisados[/]",
                title="Análise fictícia",
            )
            live.update(painel)
            sleep(0.2)
except KeyboardInterrupt:
    console.print("[yellow]Análise interrompida pelo usuário.[/]")
```

**Captura estática durante a execução — 3 de 5 documentos analisados:**

![Painel Análise fictícia exibindo o estado intermediário de três documentos analisados|700](images/rich/live.svg)

No terminal, o mesmo painel é atualizado até 5 de 5; a imagem congela apenas um dos estados.

O contexto `with` restaura a apresentação do terminal ao sair, inclusive quando ocorre uma exceção normal
ou `KeyboardInterrupt`. O último quadro permanece por padrão.
O `except` deste exemplo trata apenas a interrupção solicitada pelo usuário.

| Opção de Live | Uso |
| --- | --- |
| `refresh_per_second=4` | Frequência padrão de redesenho; não define a frequência de coleta ou processamento |
| `auto_refresh=False` | Desativa o redesenho automático |
| `live.update(novo, refresh=True)` | Troca o conteúdo e solicita uma atualização imediata |
| `transient=True` | Remove a região dinâmica ao encerrar |
| `screen=True` | Usa a tela alternativa, quando suportada pelo terminal |
| `vertical_overflow="ellipsis"` | Indica com reticências quando o quadro é alto demais |

Se desativar o redesenho automático, chame `live.refresh()` ou use `refresh=True` em `update()`.
Para mensagens durante uma atualização, utilize o mesmo console: `live.console.print()` e
`live.console.log()` posicionam essas mensagens acima da região dinâmica.

No Rich 15, regiões `Live` podem ser aninhadas. Mesmo assim, compartilhar um console e uma composição
principal costuma tornar o comportamento mais previsível.

### Progress: trabalho com total conhecido

Para um laço simples, utilize `track()`:

```python
# arquivo: progresso_simples.py
from time import sleep

from rich.progress import track

for item in track(range(5), description="Preparando miniaturas..."):
    sleep(0.1)  # Representa um trabalho fictício.
```

**Captura estática durante a execução — 60% concluído:**

![Barra de miniaturas parcialmente preenchida, com 60 por cento e estimativa de tempo|700](images/rich/progresso-simples.svg)

A estimativa da captura usa um relógio controlado para ser reproduzível; ela varia em uma execução real.

Para controlar tarefas e colunas, utilize `Progress`:

```python
# arquivo: progresso_personalizado.py
from time import sleep

from rich.console import Console
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn

console = Console()

with Progress(
    TextColumn("{task.description}"),
    BarColumn(),
    TaskProgressColumn(),
    console=console,
) as progresso:
    tarefa = progresso.add_task("Convertendo documentos", total=5)
    for _ in range(5):
        sleep(0.1)
        progresso.update(tarefa, advance=1)
```

**Captura estática durante a execução — 3 de 5 documentos convertidos:**

![Barra personalizada de conversão de documentos com descrição e percentual de 60 por cento|700](images/rich/progresso.svg)

`add_task()` devolve um identificador. Passe esse identificador para `update()` ou `advance()`.
`advance=1` incrementa o trabalho concluído; `completed=3` define o valor absoluto.
A unidade pode ser documentos, bytes, etapas ou outra medida coerente com `total`.

Outras colunas úteis:

| Coluna | Informação |
| --- | --- |
| `SpinnerColumn` | Indicador de atividade |
| `MofNCompleteColumn` | Quantidade concluída em relação ao total |
| `TimeElapsedColumn` | Tempo decorrido |
| `TimeRemainingColumn` | Estimativa de tempo restante |
| `DownloadColumn` | Bytes transferidos e tamanho total |
| `TransferSpeedColumn` | Velocidade estimada de transferência |

Use `total=None` quando o total ainda não for conhecido.
Ao descobrir o total, informe-o com `update(tarefa, total=valor)`.
Se a tarefa tiver sido criada com `start=False`, inicie a contagem com `start_task(tarefa)`.

`Progress` atualiza a exibição 10 vezes por segundo por padrão.
Você pode reduzir `refresh_per_second`, usar `transient=True` ou controlar o redesenho manualmente.
Uma barra não executa o trabalho nem cria concorrência: ela apenas apresenta o avanço informado pelo seu código.

### Status: espera sem percentual

```python
# arquivo: status.py
from time import sleep

from rich.console import Console

console = Console()

with console.status("Preparando o relatório...", spinner="dots") as status:
    sleep(0.2)
    status.update("Finalizando a apresentação...")
    sleep(0.2)

console.print("[green]Relatório preparado.[/]")
```

**Captura estática do indicador ativo, antes do encerramento:**

![Um quadro do spinner dots acompanhado da mensagem Finalizando a apresentação|700](images/rich/status.svg)

O indicador desaparece ao sair do contexto.
Na imagem ele ainda está ativo; a mensagem final `Relatório preparado.` aparece depois, sem o spinner.
Não mantenha um `Status` ativo enquanto aguarda uma resposta interativa: finalize a animação antes do prompt.

### Limites e encerramento

- Redesenhe apenas com a frequência necessária, sem laços ocupados que consumam CPU sem realizar trabalho.
- Separe processamento e apresentação; não coloque operações lentas dentro de funções de renderização.
- Prefira `with` a chamadas manuais de `start()` e `stop()`.
- Não engula todas as exceções para manter uma tela aparentemente funcionando.
- Quando a saída não é um terminal, o Rich normalmente desativa animações e conserva a saída final.
- Uma imagem SVG registra conteúdo estático; ela não reproduz animação nem a passagem do tempo.

## 5. Recursos adicionais

### Entrada de dados

```python
# arquivo: perguntas.py
from rich.console import Console
from rich.prompt import Confirm, IntPrompt, Prompt
from rich.text import Text

console = Console()
nome = Prompt.ask("Nome do projeto", default="Portal", console=console)
ambiente = Prompt.ask(
    "Ambiente",
    choices=["local", "homologacao"],
    default="local",
    console=console,
)
quantidade = IntPrompt.ask("Quantidade de exemplos", default=3, console=console)
confirmado = Confirm.ask("Continuar?", default=False, console=console)

console.print(Text(f"{nome}: {ambiente}, {quantidade} exemplos, confirmado={confirmado}"))
```

**Saída com as respostas fictícias `Portal`, `local`, `3` e `y`:**

![Prompts de projeto, ambiente, quantidade e confirmação, seguidos do resumo das respostas|700](images/rich/perguntas.svg)

`Prompt` retorna uma string, `IntPrompt` um inteiro, `FloatPrompt` um número de ponto flutuante e
`Confirm` um booleano. Respostas inválidas são solicitadas novamente.
Regras de negócio, como uma quantidade obrigatoriamente positiva, precisam de validação adicional.

Por padrão, `Confirm` usa **`y` e `n`**, não `s` e `n`.
Para localizar as escolhas e a mensagem de validação:

```python
# arquivo: confirmacao_em_portugues.py
from rich.console import Console
from rich.prompt import Confirm


class Confirmar(Confirm):
    choices = ["s", "n"]
    validate_error_message = "[prompt.invalid]Digite s ou n."


console = Console()
resposta = Confirmar.ask("Continuar?", default=False, console=console)
console.print(f"Confirmação: {resposta}")
```

**Saída com confirmação em português e resposta `s`:**

![Pergunta Continuar com escolhas s e n e resultado booleano True|700](images/rich/confirmacao.svg)

`default` é utilizado quando a pessoa pressiona Enter sem digitar uma resposta.
`choices` restringe valores de texto; `case_sensitive=False` permite diferenças entre maiúsculas e minúsculas.
`password=True` oculta a digitação, mas não torna seguro registrar ou imprimir a senha depois.

### Integração com logging

`console.log()` é conveniente para diagnóstico local.
Para níveis, handlers, filtros e integração com bibliotecas, utilize `logging` com `RichHandler`.

```python
# arquivo: logging_rich.py
import logging

from rich.console import Console
from rich.logging import RichHandler

console = Console(stderr=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[
        RichHandler(
            console=console,
            markup=False,
            rich_tracebacks=True,
            tracebacks_show_locals=False,
        )
    ],
)
logger = logging.getLogger("importador")

logger.info("Importação iniciada")
logger.warning("Registro %s precisa de revisão", "A-17")

try:
    int("valor inválido")
except ValueError:
    logger.exception("Não foi possível converter o valor fictício")
```

**Saída com horário fixado em `12:00:00` e caminhos relativos para a captura:**

![Logs INFO, WARNING e ERROR com traceback da conversão fictícia que gerou ValueError|700](images/rich/logging.svg)

O exemplo trata uma falha esperada apenas para demonstrar sua apresentação.
Em código real, propague o erro ou retorne um estado de falha quando a operação não puder continuar.

`markup=False` é o padrão do handler e evita interpretar colchetes comuns nas mensagens.
`logger.exception()` inclui a exceção ativa; chame-o dentro de um bloco `except`.

`logging.basicConfig()` não substitui handlers que já estejam configurados.
Configure o logging na entrada da aplicação, não em cada módulo importado.
Quando houver interface dinâmica, passe o mesmo `Console` ao `RichHandler`, `Live` e `Progress`.

### Tracebacks

```python
# arquivo: traceback_rich.py
from rich.console import Console
from rich.traceback import install

console = Console(stderr=True)

# Personaliza exceções não tratadas pelo processo.
install(console=console, show_locals=False)

try:
    resultado = 10 / 0
except ZeroDivisionError:
    # Apresenta a exceção ativa sem encerrar esta demonstração.
    console.print_exception(show_locals=False)
```

**Saída do exemplo, usando o nome relativo do arquivo:**

![Traceback destacando a divisão por zero e a exceção ZeroDivisionError, sem variáveis locais|700](images/rich/traceback.svg)

`install()` altera a apresentação de exceções não tratadas; não corrige o problema nem muda sua natureza.
Uma exceção não tratada continua encerrando o processo com falha.
`console.print_exception()` apresenta a exceção que está sendo tratada.

Evite `show_locals=True` em produção ou em capturas compartilhadas: variáveis locais podem conter
senhas, tokens, dados pessoais e conteúdo de requisições.
Mesmo com essa opção desativada, revise mensagens, caminhos e linhas de código antes de publicar.

### Markdown, JSON e Syntax

```python
# arquivo: formatos.py
from rich.console import Console
from rich.json import JSON
from rich.markdown import Markdown
from rich.syntax import Syntax

console = Console()

console.print(Markdown("# Notas da versão\n\n- Busca por título\n- Correções de validação"))
console.print(JSON.from_data({"versao": "1.2", "publicada": False, "itens": 2}))
console.print_json('{"resultado": "ok", "quantidade": 2}')

codigo = "def saudacao(nome):\n    return f'Olá, {nome}!'\n"
console.print(Syntax(codigo, "python", theme="monokai", line_numbers=True))
```

**Saída do exemplo — Markdown, dois objetos JSON e código Python:**

![Notas da versão, JSON formatado e função Python com destaque de sintaxe e números de linha|700](images/rich/formatos.svg)

- `Markdown` adapta o documento para o terminal; não é um navegador nem executa HTML.
- `JSON.from_data()` recebe dados Python serializáveis em JSON.
- `console.print_json()` também aceita uma string JSON válida; JSON inválido gera erro de análise.
- `Syntax` aplica destaque conforme a linguagem; ele **não executa** o código exibido.
- `line_numbers=True` mostra números de linha; `word_wrap=True` ajuda com linhas longas.

### Pretty e inspect

```python
# arquivo: inspecao.py
from dataclasses import dataclass

from rich import inspect
from rich.console import Console
from rich.pretty import Pretty


@dataclass
class Livro:
    titulo: str
    disponivel: bool


console = Console()
livro = Livro("Introdução ao Python", True)

console.print(Pretty({"livro": livro, "categorias": ["programação", "educação"]}))
inspect(livro, console=console, methods=False)
```

**Saída do exemplo:**

![Estrutura Python formatada por Pretty e inspeção dos atributos de um livro fictício|700](images/rich/inspecao.svg)

`Pretty` melhora a representação de estruturas Python.
`inspect()` apresenta informações de um objeto, com opções como `methods=True` e `help=True`.
Inspecionar objetos reais pode revelar dados privados; use dados fictícios em exemplos públicos.

## 6. Exemplos práticos em outros projetos

Os cinco exemplos abaixo são **projetos fictícios e independentes**, sem relação com o monitor deste repositório.
Todos funcionam com Python, Rich e a biblioteca padrão, sem serviços externos, credenciais ou acesso à rede.
Salve cada bloco com o nome indicado e execute o comando correspondente.

As imagens foram geradas a partir da renderização dos próprios exemplos com Rich 15.0.0, em **100 colunas**,
com tema escuro. As fontes usam alternativas monoespaçadas locais, sem exigir download para visualizar as imagens.
O terminal real pode apresentar pequenas diferenças de cores, fontes e largura.
Nas demonstrações dinâmicas, a imagem mostra a saída final, não uma animação.

### 6.1. Dashboard de uma loja virtual

**Contexto:** uma loja fictícia precisa apresentar pedidos e receita confirmada em um relatório de terminal.
O exemplo combina `Table`, `Panel`, `Align` e `Layout`. Os valores são calculados a partir de uma lista local.

**Imagem da saída:**

![Dashboard da Loja Aurora com indicadores de receita, pedidos pagos e tabela de quatro pedidos|700](images/rich/loja-virtual.svg)

**Código completo — `loja_virtual.py`:**

```python
# arquivo: loja_virtual.py
from decimal import Decimal

from rich import box
from rich.align import Align
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


def moeda(valor):
    numero = f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {numero}"


# Decimal evita imprecisões de ponto flutuante nos valores monetários.
pedidos = [
    ("1042", "Ana", "Teclado", Decimal("249.90"), "Pago"),
    ("1043", "Bruno", "Mochila", Decimal("189.90"), "Pago"),
    ("1044", "Carla", "Caneca", Decimal("39.90"), "Pendente"),
    ("1045", "Davi", "Fone", Decimal("129.90"), "Pago"),
]
pagos = [pedido for pedido in pedidos if pedido[4] == "Pago"]
receita = sum((pedido[3] for pedido in pagos), Decimal("0"))

tabela = Table(title="Últimos pedidos", box=box.SIMPLE_HEAVY, expand=True)
tabela.add_column("Pedido", style="cyan", no_wrap=True)
tabela.add_column("Cliente")
tabela.add_column("Produto")
tabela.add_column("Total", justify="right")
tabela.add_column("Situação")

for numero, cliente, produto, valor, situacao in pedidos:
    cor = "green" if situacao == "Pago" else "yellow"
    tabela.add_row(
        numero,
        Text(cliente),
        Text(produto),
        moeda(valor),
        Text(situacao, style=cor),
    )

layout = Layout()
layout.split_column(
    Layout(name="titulo", size=3),
    Layout(name="indicadores", size=5),
    Layout(name="pedidos", ratio=1),
)
layout["titulo"].update(
    Panel(Align.center("[bold cyan]Loja Aurora | relatório de vendas[/]"), border_style="cyan")
)
layout["indicadores"].split_row(
    Layout(Panel(Align.center(moeda(receita)), title="Receita confirmada", border_style="green")),
    Layout(Panel(Align.center(str(len(pagos))), title="Pedidos pagos", border_style="cyan")),
    Layout(
        Panel(
            Align.center(str(len(pedidos) - len(pagos))),
            title="Aguardando pagamento",
            border_style="yellow",
        )
    ),
)
layout["pedidos"].update(Panel(tabela, subtitle="Dados fictícios; nenhum pagamento foi processado"))

console = Console(height=22)
console.print(layout)
```

**Executar:**

```bash
python loja_virtual.py
```

**Como funciona:** os indicadores consideram somente os pedidos pagos; a tabela mantém todos os pedidos.
O layout reserva espaço para título e indicadores e entrega o restante à listagem.
`Text` mantém nomes e produtos como conteúdo literal.

**Para adaptar:** obtenha pedidos de uma API ou arquivo, filtre por período e calcule totais antes de renderizar.
Mantenha a lógica financeira separada da apresentação. Em terminais estreitos, empilhe os indicadores.

### 6.2. Gerenciador de downloads

**Contexto:** um utilitário precisa apresentar o avanço de vários arquivos.
Aqui, `Progress` recebe tarefas com totais em bytes e usa colunas personalizadas.
O avanço é **simulado e intercalado**: o código não baixa arquivos, cria threads ou escreve no disco.

**Imagem da saída final:**

![Três downloads fictícios concluídos, com barras em 100 por cento e tamanhos em MiB|700](images/rich/downloads.svg)

**Código completo — `downloads.py`:**

```python
# arquivo: downloads.py
from time import sleep

from rich.console import Console
from rich.progress import BarColumn, DownloadColumn, Progress, TaskProgressColumn, TextColumn

console = Console()
console.rule("[bold cyan]Transferências simuladas[/]")

arquivos = [
    ("catalogo.zip", 8 * 1024 * 1024),
    ("fotografias.zip", 5 * 1024 * 1024),
    ("manual.pdf", 2 * 1024 * 1024),
]

with Progress(
    TextColumn("{task.fields[nome]}", style="cyan"),
    BarColumn(bar_width=None),
    TaskProgressColumn(),
    DownloadColumn(binary_units=True),
    TextColumn("{task.fields[estado]}"),
    console=console,
    expand=True,
) as progresso:
    tarefas = []
    for nome, tamanho in arquivos:
        identificador = progresso.add_task(
            "",
            total=tamanho,
            nome=nome,
            estado="Aguardando",
            start=False,
        )
        tarefas.append((identificador, tamanho))

    for identificador, _ in tarefas:
        progresso.start_task(identificador)

    for etapa in range(1, 9):
        for identificador, tamanho in tarefas:
            progresso.update(
                identificador,
                completed=tamanho * etapa // 8,
                estado="Concluído" if etapa == 8 else "Recebendo",
            )
        sleep(0.1)

console.print("[green]3 transferências fictícias concluídas. Nenhum arquivo foi baixado.[/]")
```

**Executar:**

```bash
python downloads.py
```

**Como funciona:** `nome` e `estado` são campos adicionais acessíveis por `task.fields`.
`completed` recebe o total absoluto transferido em cada etapa, na mesma unidade de `total`.
`DownloadColumn(binary_units=True)` apresenta tamanhos em unidades binárias, como MiB.

**Para adaptar:** conecte as atualizações aos blocos realmente recebidos por um cliente HTTP.
Trate falhas, cancelamentos, respostas sem tamanho conhecido e arquivos parciais.
Não avance a barra quando a transferência real ainda não tiver ocorrido.

### 6.3. Organizador de tarefas

**Contexto:** uma ferramenta interativa cria uma tarefa em memória, solicita confirmação e apresenta a lista.
O exemplo usa `Prompt`, uma versão localizada de `Confirm`, `Table` e estilos semânticos de prioridade.

**Imagem da saída:**

![Organizador com perguntas respondidas e tabela de três tarefas, incluindo Revisar documentação|700](images/rich/tarefas.svg)

**Código completo — `tarefas.py`:**

```python
# arquivo: tarefas.py
from dataclasses import dataclass

from rich.console import Console
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text


class Confirmar(Confirm):
    choices = ["s", "n"]
    validate_error_message = "[prompt.invalid]Digite s ou n."


@dataclass
class Tarefa:
    titulo: str
    prioridade: str
    estado: str = "A fazer"


console = Console()
console.rule("[bold cyan]Organizador de tarefas[/]")
tarefas = [
    Tarefa("Implementar busca", "alta", "Em andamento"),
    Tarefa("Preparar release", "media"),
]

titulo = Prompt.ask("Descrição", default="Revisar documentação", console=console)
prioridade = Prompt.ask(
    "Prioridade",
    choices=["baixa", "media", "alta"],
    default="media",
    console=console,
)

if Confirmar.ask("Adicionar à lista?", default=True, console=console):
    nova = Tarefa(titulo, prioridade)
    tarefas.append(nova)
    if Confirmar.ask("Marcar a nova tarefa como concluída?", default=False, console=console):
        nova.estado = "Concluída"
else:
    console.print("[yellow]Inclusão cancelada.[/]")

estilos = {"baixa": "green", "media": "yellow", "alta": "bold red"}
rotulos = {"baixa": "Baixa", "media": "Média", "alta": "Alta"}
tabela = Table(title="Lista atual", expand=True)
tabela.add_column("#", justify="right")
tabela.add_column("Tarefa")
tabela.add_column("Prioridade")
tabela.add_column("Estado")

for numero, tarefa in enumerate(tarefas, start=1):
    tabela.add_row(
        str(numero),
        Text(tarefa.titulo),
        Text(rotulos[tarefa.prioridade], style=estilos[tarefa.prioridade]),
        Text(tarefa.estado),
    )

console.print(tabela)
console.print("[dim]Dados mantidos somente em memória.[/]")
```

**Executar:**

```bash
python tarefas.py
```

Para reproduzir o cenário da imagem, informe, nesta ordem:

1. `Revisar documentação`
2. `alta`
3. `s`
4. `n`

**Como funciona:** os prompts validam a prioridade e as confirmações.
O título é apresentado com `Text`, portanto nomes contendo colchetes não alteram o estilo da tabela.
As tarefas deixam de existir quando o processo termina.

**Para adaptar:** acrescente validação para títulos vazios ou muito longos, edição, filtros e persistência.
Peça confirmações fora de regiões animadas e não apresente cancelamento como sucesso.

### 6.4. Explorador de diretórios

**Contexto:** um utilitário de desenvolvimento apresenta a organização de um projeto fictício chamado
`biblioteca-web` e uma prévia de código. Ele combina `Tree`, `Syntax`, `Columns` e `Panel`.

Os diretórios são definidos no próprio exemplo. **Nenhum arquivo é lido e o código da prévia não é executado.**

**Imagem da saída:**

![Estrutura fictícia de biblioteca-web ao lado de uma prévia Python com destaque e números de linha|700](images/rich/diretorios.svg)

**Código completo — `diretorios.py`:**

```python
# arquivo: diretorios.py
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.tree import Tree

arvore = Tree("[bold cyan]biblioteca-web/[/]")
app = arvore.add("[bold blue]app/[/]")
app.add("main.py")
app.add("modelos.py")
rotas = app.add("[bold blue]rotas/[/]")
rotas.add("livros.py")
testes = arvore.add("[bold blue]tests/[/]")
testes.add("test_livros.py")
arvore.add("README.md")
arvore.add("pyproject.toml")

codigo = (
    "from dataclasses import dataclass\n"
    "\n"
    "\n"
    "@dataclass\n"
    "class Livro:\n"
    "    titulo: str\n"
    "    autor: str\n"
    "    disponivel: bool = True\n"
)
previa = Syntax(codigo, "python", theme="monokai", line_numbers=True, word_wrap=True)

console = Console()
console.rule("[bold cyan]Explorador de projeto[/]")
console.print(
    Columns(
        [
            Panel(arvore, title="Estrutura", border_style="cyan"),
            Panel(previa, title="app/modelos.py", border_style="green"),
        ],
        equal=True,
        expand=True,
    )
)
console.print("[dim]Estrutura fictícia; a prévia não executa código.[/]")
```

**Executar:**

```bash
python diretorios.py
```

**Como funciona:** cada pasta é uma ramificação da árvore; a prévia recebe uma string Python.
`Columns` tenta organizar os painéis lado a lado e pode empilhá-los em janelas menores.

**Para adaptar:** percorra diretórios com `pathlib`, ordene entradas e limite profundidade e tamanho das prévias.
Ignore arquivos sensíveis, trate permissões e evite seguir links simbólicos sem limites.
Use `Text` para nomes obtidos do sistema de arquivos.

### 6.5. Pipeline de testes e implantação

**Contexto:** um painel acompanha verificações de qualidade e impede uma implantação após uma falha.
O exemplo combina `Live`, `Status`, `Table` e `RichHandler`, todos com o mesmo console.

As etapas e a falha são **simuladas**. O programa não executa ferramentas de testes, comandos de shell ou
implantações. A exceção fictícia é tratada para demonstrar o painel; este script não é um executor de CI.

**Imagem da saída final:**

![Pipeline com log de falha, lint concluído, testes com falha e implantação ignorada|700](images/rich/pipeline.svg)

**Código completo — `pipeline.py`:**

```python
# arquivo: pipeline.py
import logging
from time import sleep

from rich.console import Console
from rich.live import Live
from rich.logging import RichHandler
from rich.table import Table
from rich.text import Text

console = Console()
logger = logging.getLogger("pipeline-demonstracao")
logger.setLevel(logging.INFO)
logger.propagate = False
logger.addHandler(
    RichHandler(console=console, show_time=False, show_path=False, markup=False)
)

etapas = {"Lint": "Aguardando", "Testes": "Aguardando", "Implantação": "Aguardando"}
estilos = {
    "Aguardando": "dim",
    "Executando": "cyan",
    "Concluído": "green",
    "Falhou": "bold red",
    "Ignorada": "yellow",
}


def criar_tabela():
    tabela = Table(title="Pipeline de demonstração", expand=True)
    tabela.add_column("Etapa")
    tabela.add_column("Estado")
    for nome, estado in etapas.items():
        tabela.add_row(Text(nome), Text(estado, style=estilos[estado]))
    return tabela


with Live(criar_tabela(), console=console, refresh_per_second=4) as live:
    for nome in etapas:
        etapas[nome] = "Executando"
        live.update(criar_tabela(), refresh=True)
        try:
            with console.status(f"Executando {nome.lower()}...", spinner="dots"):
                sleep(0.3)
                if nome == "Testes":
                    raise RuntimeError("Falha simulada no teste de checkout.")
        except RuntimeError as erro:
            etapas[nome] = "Falhou"
            etapas["Implantação"] = "Ignorada"
            logger.error("%s", erro)
            live.update(criar_tabela(), refresh=True)
            break
        else:
            etapas[nome] = "Concluído"
            logger.info("%s concluído.", nome)
            live.update(criar_tabela(), refresh=True)

# Separa o painel do resumo também quando a saída é redirecionada.
console.line()
console.print("[yellow]Nenhuma implantação foi realizada: os testes fictícios falharam.[/]")
```

**Executar:**

```bash
python pipeline.py
```

**Como funciona:** o estado muda antes e depois de cada etapa.
A falha interrompe o laço, marca a implantação como ignorada e gera um log acima do painel.
O indicador `Status` funciona dentro de `Live` com o suporte a aninhamento da versão de referência.

**Para adaptar:** obtenha resultados reais de ferramentas e represente seus estados sem executar strings
externas como comandos. Um executor real deve propagar o código de saída de falha, por exemplo com
`raise SystemExit(1)`, além de mostrar a mensagem visual.

## 7. Boas práticas e problemas comuns

### Organização e desempenho

- Compartilhe um `Console` por destino de saída e passe-o explicitamente aos componentes.
- Separe obtenção de dados, regras de negócio e renderização.
- Prefira funções que recebem dados e retornam `Table`, `Panel` ou outro renderizável.
- Use nomes semânticos de estilos e mantenha o tema em um lugar central.
- Mostre apenas os registros necessários; pagine ou filtre listagens grandes.
- Atualize a interface quando houver mudanças, sem redesenhar dezenas de vezes por segundo sem necessidade.
- Não confunda a taxa de atualização da tela com a taxa de execução do trabalho.
- Não deixe `record=True` ativo indefinidamente: o histórico de saída consome memória.
- Teste com janelas estreitas e sem cores, não apenas no seu terminal habitual.

### Cores, terminal e redirecionamento

O padrão `color_system="auto"` permite detectar as capacidades disponíveis.
Valores explícitos incluem `"standard"`, `"256"`, `"truecolor"` e `None`, que desativa cores.
Evite forçar recursos que o terminal não suporta.

| Configuração | Efeito ou cuidado |
| --- | --- |
| `NO_COLOR=1` | Remove cores, mas pode preservar estilos como negrito e sublinhado |
| `TERM=dumb` | Desabilita cores e recursos incompatíveis com um terminal simples |
| `Console(color_system=None)` | Desabilita cores explicitamente |
| `Console(force_terminal=False)` | Trata o destino como não sendo um terminal |
| `Console(force_terminal=True)` | Pode emitir códigos de terminal em arquivos; use apenas intencionalmente |
| `TTY_COMPATIBLE=1 TTY_INTERACTIVE=0` | Permite estilos sem animações em ambientes de CI compatíveis |
| `COLUMNS` e `LINES` | Informam dimensões quando elas não são fixadas no construtor |

Exemplo de redirecionamento:

```bash
python loja_virtual.py > relatorio.txt
NO_COLOR=1 python loja_virtual.py
```

Esses comandos pressupõem que você salvou o exemplo da loja.
O redirecionamento cria ou substitui `relatorio.txt` na pasta atual.
Para um arquivo sem códigos ANSI, não force a detecção de terminal.

Em programas consumidos por outras ferramentas, mantenha dados estruturados no `stdout` e mensagens humanas
no `stderr`. Não misture tabelas coloridas com uma saída que deveria conter somente JSON.

```python
# arquivo: saidas_separadas.py
import json

from rich.console import Console

diagnostico = Console(stderr=True)
diagnostico.print("[green]Consulta concluída.[/]")
print(json.dumps({"resultado": "ok", "quantidade": 2}, ensure_ascii=False))
```

### Segurança e privacidade

- Use `escape()` ou `Text` para conteúdo externo; não confie em markup montado por usuários.
- Não imprima tokens, senhas, cookies, credenciais ou dados pessoais.
- Não utilize `show_locals=True` nem `log_locals=True` em capturas públicas sem uma revisão rigorosa.
- Lembre que tracebacks e logs também podem revelar caminhos, código e mensagens com informações privadas.
- Revise imagens e exportações antes de versioná-las; ocultar dados no terminal não limpa arquivos já exportados.
- Trate arquivos HTML e SVG exportados como artefatos que também precisam de revisão antes do compartilhamento.
- Preserve rótulos textuais de estado para quem não distingue cores ou usa tecnologia assistiva.

### Diagnóstico rápido

| Sintoma | Possível causa | Ação recomendada |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'rich'` | Interpretador diferente do utilizado na instalação | Confira `python -m pip show rich` e o ambiente ativo |
| Não há cores | Redirecionamento, `NO_COLOR`, `TERM` ou limitações do terminal | Verifique o destino antes de forçar cores |
| Colchetes desaparecem ou há `MarkupError` | Texto externo interpretado como markup | Use `Text`, `escape()` ou desative markup no ponto correto |
| Tabela apertada | Muitas colunas, largura fixa ou uso excessivo de `no_wrap` | Reduza colunas e permita quebra ou truncamento |
| Bordas desalinhadas | Fonte, Unicode ou terminal incompatível | Experimente fonte monoespaçada e `box.ASCII` |
| Animação não aparece em arquivo ou CI | Destino não interativo | Isso normalmente é esperado; mantenha um resumo final |
| Live mostra reticências na última linha | Conteúdo maior que a altura disponível | Limite linhas, filtre dados ou adapte o layout |
| Tela pisca ou mensagens ficam fora de ordem | Consoles distintos ou atualizações excessivas | Compartilhe o console e reduza redesenhos |
| Confirmação rejeita `s` | `Confirm` padrão espera `y` ou `n` | Use a versão localizada mostrada neste guia |
| Log não aparece ou aparece duplicado | Nível, handlers ou propagação de logging | Configure handlers uma vez e revise `propagate` |
| Exportação fica vazia | Gravação desativada ou buffer já consumido | Use `record=True` e confira o argumento `clear` |

## 8. Testes, exportação e referências

### Capturar saída sem depender do terminal

Use `StringIO` com largura e cores explícitas. Assim, o teste não depende da janela, do tema ou da presença de TTY:

```python
# arquivo: captura.py
from io import StringIO

from rich.console import Console
from rich.panel import Panel

destino = StringIO()
console = Console(file=destino, width=60, force_terminal=False, color_system=None)
console.print(Panel("Operação concluída", title="Resultado"))

saida = destino.getvalue()
assert "Operação concluída" in saida
assert "\x1b[" not in saida
print(saida, end="")
```

Para capturas pontuais, existe também `console.capture()`:

```python
# arquivo: captura_contexto.py
from rich.console import Console

console = Console(force_terminal=False, color_system=None)

with console.capture() as captura:
    console.print("[green]Concluído[/]")

assert captura.get() == "Concluído\n"
```

Teste os dados e os estados da aplicação separadamente da aparência.
Snapshots visuais só são estáveis quando largura, tema, dados, versão e fontes são controlados.
Tempos, estimativas, datas e animações também precisam de controle para evitar testes instáveis.

### Exemplo completo com unittest

Salve como `test_saida_rich.py`. O teste usa entradas simuladas e não aguarda digitação:

```python
# arquivo: test_saida_rich.py
import unittest
from io import StringIO

from rich.console import Console
from rich.markup import escape
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text


class TestSaidaRich(unittest.TestCase):
    def setUp(self):
        self.destino = StringIO()
        self.console = Console(
            file=self.destino,
            width=60,
            force_terminal=False,
            color_system=None,
        )

    def test_mensagem_sem_ansi(self):
        self.console.print("[green]Concluído[/]")
        self.assertEqual(self.destino.getvalue(), "Concluído\n")

    def test_tabela_apresenta_dados(self):
        tabela = Table()
        tabela.add_column("Produto")
        tabela.add_column("Estoque", justify="right")
        tabela.add_row(Text("Livro [edição 2]"), "12")
        self.console.print(tabela)
        saida = self.destino.getvalue()
        self.assertIn("Livro [edição 2]", saida)
        self.assertIn("12", saida)
        self.assertNotIn("\x1b[", saida)

    def test_escape_preserva_colchetes(self):
        valor = "[red]texto literal[/red]"
        self.console.print(escape(valor), highlight=False)
        self.assertEqual(self.destino.getvalue(), valor + "\n")

    def test_prompt_rejeita_opcao_invalida(self):
        resposta = Prompt.ask(
            "Prioridade",
            choices=["baixa", "alta"],
            stream=StringIO("invalida\nalta\n"),
            console=self.console,
        )
        self.assertEqual(resposta, "alta")

    def test_confirmacao_sem_teclado(self):
        confirmado = Confirm.ask(
            "Continuar?",
            stream=StringIO("y\n"),
            console=self.console,
        )
        self.assertTrue(confirmado)


if __name__ == "__main__":
    unittest.main()
```

Execute na pasta em que salvou o arquivo:

```bash
python -m unittest -v test_saida_rich
```

O exemplo não acrescenta testes à aplicação automaticamente.
Ele demonstra como testar uma interface Rich em qualquer projeto.

### Exportar texto, HTML e imagens SVG

Ative `record=True` **antes** de imprimir o conteúdo que deseja exportar:

```python
# arquivo: exportar.py
from rich.console import Console
from rich.panel import Panel
from rich.terminal_theme import MONOKAI

console = Console(record=True, width=100)
console.print(Panel("[bold green]18 documentos processados[/]", title="Relatório fictício"))

# clear=False preserva a gravação para as exportações seguintes.
console.save_text("relatorio.txt", clear=False)
console.save_html("relatorio.html", clear=False)
console.save_svg("relatorio.svg", title="Relatório de exemplo", theme=MONOKAI)
```

**Prévia do arquivo `relatorio.svg` produzido pelo exemplo:**

![Imagem exportada com painel Relatório fictício e mensagem de dezoito documentos processados](images/rich/exportacao.svg)

Esse código cria ou substitui os três arquivos na pasta atual.
Prefira executá-lo em uma pasta de demonstração, sem arquivos importantes com esses nomes.

| Método | Resultado |
| --- | --- |
| `export_text()` | Retorna uma string de texto, sem gravar arquivo |
| `export_html()` | Retorna uma string HTML |
| `export_svg()` | Retorna uma string SVG |
| `save_text(caminho)` | Grava texto; por padrão sem códigos de estilo ANSI |
| `save_html(caminho)` | Grava uma página HTML |
| `save_svg(caminho)` | Grava uma imagem vetorial do conteúdo registrado |

Os métodos de exportação limpam o buffer de gravação por padrão.
Use `clear=False` quando precisar exportar o mesmo conteúdo mais de uma vez.
O argumento `styles=True` em `export_text()` inclui códigos de estilo ANSI; não o use para texto puro.

`Theme` define estilos usados pela aplicação. Já `TerminalTheme`, como `MONOKAI`, define as cores de fundo,
primeiro plano e paleta da **exportação**; não altera a configuração do terminal do usuário.
O SVG padrão do Rich pode referenciar a fonte Fira Code; uma fonte monoespaçada local serve como alternativa.
As imagens versionadas neste guia não contêm referências de download de fontes.

### Como as imagens deste guia foram produzidas

As imagens estão em [`docs/images/rich/`](images/rich/).
Elas não são ilustrações inventadas: são exportações das estruturas renderizadas pelos códigos apresentados.
Todas utilizam tema escuro e fontes monoespaçadas locais, sem referências de download de fontes nos SVGs.
O padrão é de 100 colunas, preservando larguras explícitas, como as 36 colunas do exemplo de alinhamento.
No logging, o horário foi fixado em `12:00:00`; os tracebacks usam nomes relativos de arquivos fictícios.

Para gerar uma captura estática equivalente, substitua a criação do console do exemplo por:

```python
# arquivo: console_para_imagem.py
from io import StringIO

from rich.console import Console
from rich.panel import Panel
from rich.terminal_theme import MONOKAI

console = Console(
    file=StringIO(),
    record=True,
    width=100,
    force_terminal=False,
    color_system="truecolor",
)

# No exemplo escolhido, mantenha aqui sua própria renderização.
console.print(Panel("Conteúdo demonstrativo", title="Prévia"))
console.save_svg("exemplo.svg", title="Saída do exemplo", theme=MONOKAI)
```

Preserve dimensões explícitas: `width=36` no alinhamento, `height=14` no layout e `height=22` na loja.
Para capturar o **resultado final**, finalize os contextos `Live` e `Progress` antes de exportar.
Com um destino não interativo, a captura normalmente mantém o quadro final, sem acumular todos os redesenhos.
Esse é o caso das imagens dos projetos completos do módulo 6.

Para capturar um **estado intermediário**, como no módulo 4, renderize o conteúdo atual em outro console
com gravação habilitada, enquanto a tarefa ainda está ativa. Assim, o histórico de redesenhos não entra na imagem.
Por exemplo, salve como `captura_dinamica.py`:

```python
# arquivo: captura_dinamica.py
from io import StringIO

from rich.console import Console
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn
from rich.terminal_theme import MONOKAI

console = Console(file=StringIO(), width=100, force_terminal=False)
imagem = Console(file=StringIO(), record=True, width=100, force_terminal=False)

with Progress(
    TextColumn("{task.description}"),
    BarColumn(),
    TaskProgressColumn(),
    console=console,
    auto_refresh=False,
) as progresso:
    tarefa = progresso.add_task("Convertendo documentos", total=5)
    progresso.update(tarefa, completed=3)

    # Registra somente o quadro atual, com 60% de progresso.
    imagem.print(progresso.get_renderable())
    imagem.save_svg("progresso-parcial.svg", title="Estado intermediário", theme=MONOKAI)
```

Esse exemplo cria ou substitui `progresso-parcial.svg` na pasta atual.
Para `Live`, utilize `live.renderable`; para um `Status`, utilize `status.renderable`.
Os SVGs continuam sendo imagens estáticas: não animam nem demonstram a duração real da operação.

Nas perguntas do módulo 5, foram usadas as respostas indicadas nas legendas.
No organizador, foram fornecidas as respostas listadas no módulo 6.3.
Entradas simuladas por `StringIO` não são ecoadas automaticamente: para incluí-las em uma imagem como se
fossem digitadas no terminal, registre também o texto das respostas na captura.
O `stream=StringIO(...)` dos testes é apropriado para validar prompts sem teclado.

### Referências oficiais

Os links `stable` acompanham a documentação publicada pelo projeto Rich e podem evoluir.
Ao atualizar a dependência, confira a referência da nova versão e execute novamente seus exemplos.

- [Documentação principal](https://rich.readthedocs.io/en/stable/)
- [Repositório e exemplos oficiais](https://github.com/Textualize/rich)
- [Introdução e requisitos](https://rich.readthedocs.io/en/stable/introduction.html)
- [Console e exportação](https://rich.readthedocs.io/en/stable/console.html)
- [Markup](https://rich.readthedocs.io/en/stable/markup.html)
- [Estilos](https://rich.readthedocs.io/en/stable/style.html)
- [Text](https://rich.readthedocs.io/en/stable/text.html)
- [Tabelas](https://rich.readthedocs.io/en/stable/tables.html)
- [Painéis](https://rich.readthedocs.io/en/stable/panel.html)
- [Layout](https://rich.readthedocs.io/en/stable/layout.html)
- [Columns](https://rich.readthedocs.io/en/stable/columns.html)
- [Árvores](https://rich.readthedocs.io/en/stable/tree.html)
- [Live](https://rich.readthedocs.io/en/stable/live.html)
- [Progresso](https://rich.readthedocs.io/en/stable/progress.html)
- [Prompts](https://rich.readthedocs.io/en/stable/prompt.html)
- [Logging](https://rich.readthedocs.io/en/stable/logging.html)
- [Tracebacks](https://rich.readthedocs.io/en/stable/traceback.html)
- [Markdown](https://rich.readthedocs.io/en/stable/markdown.html)
- [Syntax](https://rich.readthedocs.io/en/stable/syntax.html)
- [Pretty printing](https://rich.readthedocs.io/en/stable/pretty.html)
- [Inspeção de objetos](https://rich.readthedocs.io/en/stable/reference/init.html#rich.inspect)
- [Referência completa da API](https://rich.readthedocs.io/en/stable/reference.html)

Voltar ao [README](../README.md).
