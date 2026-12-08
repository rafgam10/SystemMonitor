# Guia completo de logging

O módulo **`logging`** registra eventos com níveis, origem, destino e formatação configuráveis.
Ele faz parte da biblioteca padrão e não exige Rich nem outra dependência externa.

**Referência:** Python 3.13. Exemplos de aplicações fictícias, independentes do SystemMonitor.
Veja as [orientações gerais](stdlib.md).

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
python -c "import logging; print('logging disponível')"
```

Use `print()` para a saída funcional de uma CLI e `logging` para eventos e diagnóstico.
Uma saída JSON de stdout não deve ser misturada com mensagens de log destinadas a pessoas.
Por padrão, `StreamHandler` usa stderr; alguns exemplos passam stdout explicitamente para mostrar uma captura única.

Não salve o arquivo como `logging.py`.
Não registre tokens, senhas, documentos completos de usuários ou informações pessoais.
Um log não é um sistema de auditoria inviolável.

## 2. Fundamentos e APIs principais

### Níveis

| Nível | Valor | Uso típico |
| --- | --- | --- |
| `DEBUG` | 10 | Detalhes de diagnóstico |
| `INFO` | 20 | Eventos normais relevantes |
| `WARNING` | 30 | Situação inesperada que ainda permite continuar |
| `ERROR` | 40 | Falha em uma operação |
| `CRITICAL` | 50 | Falha grave que compromete o serviço |

O nível padrão do logger raiz é `WARNING`.
Definir o nível de um logger e o nível de um handler são decisões separadas.
Um evento descartado pelo logger não reaparece por causa de um handler mais permissivo.

### Componentes

| Componente | Responsabilidade |
| --- | --- |
| `Logger` | Recebe eventos e aplica o nível e filtros associados |
| `Handler` | Envia o evento a um destino |
| `Formatter` | Converte um registro em texto |
| `Filter` | Seleciona ou acrescenta informações a registros |
| `LogRecord` | Representa o evento com mensagem e metadados |
| `logging.getLogger(nome)` | Obtém um logger, normalmente com `__name__` |
| `logging.basicConfig(...)` | Configura uma aplicação simples |
| `logging.config.dictConfig(...)` | Configuração estruturada de loggers, handlers e formatters |
| `StreamHandler` | Escreve em um fluxo |
| `FileHandler` | Escreve em arquivo |
| `RotatingFileHandler` | Limita tamanho e mantém arquivos de rotação |
| `TimedRotatingFileHandler` | Rotaciona conforme períodos |
| `QueueHandler` e `QueueListener` | Desacoplam emissão e escrita usando uma fila |

`getLogger("loja.pagamentos")` participa da hierarquia de `loja`.
A propagação pode encaminhar registros a handlers de ancestrais.
Handlers instalados em vários pontos podem produzir mensagens duplicadas.

## 3. Operações essenciais

### Configurar níveis e mensagens

```python
# arquivo: logging_niveis.py
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("catalogo")
logger.debug("Detalhe não exibido no nível INFO")
logger.info("Catálogo carregado: %s livros", 12)
logger.warning("Livro %s sem capa", "L-02")
logger.error("Não foi possível importar o registro %s", "L-09")
```

```bash
python logging_niveis.py
```

![Mensagens INFO, WARNING e ERROR do catálogo, sem exibir o detalhe DEBUG](images/logging/niveis.svg)

Use placeholders como `%s` e passe os valores como argumentos.
Isso evita montar o texto por interpolação antes de saber se o evento será emitido.
Argumentos que chamam funções caras ainda são avaliados pelo Python; use `isEnabledFor()` quando necessário.

### Registrar a exceção ativa

```python
# arquivo: logging_excecao.py
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("importador")

try:
    quantidade = int("valor fictício inválido")
except ValueError:
    logger.exception("Registro rejeitado durante a conversão")

logger.info("Demonstração encerrada; a falha foi tratada.")
```

```bash
python logging_excecao.py
```

![Erro de conversão com traceback e log de encerramento da demonstração](images/logging/excecao.svg)

A imagem usa um nome de arquivo relativo para não divulgar caminhos privados.
`logger.exception()` equivale a um evento `ERROR` com a exceção ativa incluída.
Use-o dentro de `except`; não presuma que registrar uma falha substitua propagá-la ou retornar um estado de erro.

## 4. Recursos avançados e limitações

### Formato, contexto e horários

Campos comuns incluem `%(asctime)s`, `%(levelname)s`, `%(name)s`, `%(message)s`,
`%(filename)s`, `%(lineno)d` e `%(process)d`.
Escolha somente os necessários: caminhos e identificadores também podem ser sensíveis.

`extra` adiciona campos ao registro; não sobrescreva atributos reservados de `LogRecord`.
Um formatter que exige um campo ausente pode falhar na emissão.
`LoggerAdapter` ajuda a fornecer um contexto comum, como um identificador de operação fictício.

`Formatter` usa horário local por padrão.
Para UTC, é possível configurar `formatter.converter = time.gmtime`.
Na demonstração abaixo, o relógio é fixado explicitamente no início da época, apenas para a imagem reproduzível:

```python
# arquivo: logging_contexto.py
import logging
import sys
import time

logger = logging.getLogger("pedidos")
logger.setLevel(logging.INFO)
logger.propagate = False
handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter(
    "%(asctime)sZ | %(levelname)s | pedido=%(pedido)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
formatter.converter = lambda segundos: time.gmtime(0)  # Relógio fictício fixo.
handler.setFormatter(formatter)
logger.addHandler(handler)

try:
    contextual = logging.LoggerAdapter(logger, {"pedido": "P-1042"})
    contextual.info("Pagamento fictício confirmado")
    contextual.warning("Entrega aguarda revisão")
finally:
    logger.removeHandler(handler)
    handler.close()
```

```bash
python logging_contexto.py
```

![Dois eventos de um pedido com contexto e horário UTC fictício fixo em 1970](images/logging/contexto.svg)

Em uma aplicação real, use `time.gmtime` sem substituir o valor recebido por zero.
O sufixo `Z` só é correto quando os campos de data e hora realmente estão em UTC.

### Configuração e ciclo de vida

- `basicConfig()` normalmente não faz nada quando o logger raiz já possui handlers.
- `force=True` substitui handlers existentes; use apenas quando a aplicação for responsável por essa configuração.
- Bibliotecas devem obter seu logger e deixar a aplicação escolher destinos e níveis.
- `NullHandler` pode ser apropriado em bibliotecas; não impede propagação por si só.
- Ao usar `dictConfig`, revise `disable_existing_loggers` para não silenciar componentes sem intenção.
- Não carregue configurações de logging não confiáveis com fábricas de objetos arbitrárias.

### Arquivos e múltiplos processos

Defina codificação, rotação, retenção e permissões.
Não faça vários processos rotacionarem o mesmo arquivo sem um mecanismo de coordenação.
Uma fila com um escritor central pode ser mais adequada.
Para uma fila limitada, defina o comportamento quando ela ficar cheia.

Logs podem falhar quando o disco acaba ou o destino fica indisponível.
Uma aplicação que precisa de auditoria deve planejar integridade, retenção e tratamento dessas falhas.
Texto de log também pode conter injeção de quebras de linha; valide ou normalize valores externos.

## 5. Projetos independentes

### Importador de estoque

**Objetivo:** registrar entradas válidas e rejeitadas sem imprimir todo o documento recebido.

```python
# arquivo: logging_importador.py
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("estoque")
linhas = [("A-01", "12"), ("A-02", "invalido"), ("A-03", "5")]
aceitos = 0

for codigo, texto in linhas:
    try:
        quantidade = int(texto)
        if quantidade < 0:
            raise ValueError("quantidade negativa")
    except ValueError:
        logger.warning("Registro %s rejeitado: quantidade inválida", codigo)
        continue
    aceitos += 1
    logger.info("Registro %s aceito: quantidade %s", codigo, quantidade)

logger.info("Resumo: aceitos=%s | rejeitados=%s", aceitos, len(linhas) - aceitos)
```

```bash
python logging_importador.py
```

![Importação fictícia de três registros com dois aceitos, um rejeitado e resumo](images/logging/importador.svg)

**Para adaptar:** associe um identificador de lote e defina se rejeições parciais devem encerrar a operação.
Não transforme todo erro previsível de validação em um traceback extenso.

### Logs com rotação em uma ferramenta local

**Objetivo:** limitar o tamanho de arquivos fictícios, mantendo até dois backups.
Toda escrita acontece em uma pasta temporária.

```python
# arquivo: logging_rotacao.py
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory(prefix="logs-") as pasta:
    caminho = Path(pasta) / "eventos.log"
    logger = logging.getLogger("ferramenta-local")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = RotatingFileHandler(
        caminho, maxBytes=90, backupCount=2, encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
    logger.addHandler(handler)
    try:
        for numero in range(1, 9):
            logger.info("Evento demonstrativo %02d", numero)
    finally:
        logger.removeHandler(handler)
        handler.close()

    print("Arquivos temporários gerados:")
    for arquivo in sorted(Path(pasta).iterdir()):
        print(f"- {arquivo.name}")
    print("Conteúdo do arquivo atual:")
    print(caminho.read_text(encoding="utf-8"), end="")
```

```bash
python logging_rotacao.py
```

![Arquivo atual de eventos e dois backups de rotação criados em pasta temporária](images/logging/rotacao.svg)

**Para adaptar:** dimensione volume e retenção antes de escolher limites.
Backups de rotação antigos são substituídos; não use essa política quando os registros precisarem ser preservados
indefinidamente. O contexto temporário remove somente os dados fictícios deste exemplo.

## 6. Boas práticas

- Configure logging na entrada da aplicação, não em cada importação.
- Use nomes de logger coerentes, normalmente `__name__`.
- Escolha níveis por significado, não por cor ou aparência.
- Não registre exceções repetidamente em várias camadas sem agregar contexto.
- Mantenha mensagens operacionais separadas da saída funcional de comandos.
- Não registre senhas, tokens, dados de cartão ou corpos completos de requisições.
- Defina rotação e política de retenção.
- Planeje compatibilidade com múltiplas threads e processos.
- Não capture todos os erros e continue como se houvesse sucesso.

## 7. Testes

Salve como `logging_testes.py`. Os handlers criados pelos testes são removidos:

```python
# arquivo: logging_testes.py
import logging
import unittest
from io import StringIO

class TestLogging(unittest.TestCase):
    def setUp(self):
        self.logger = logging.getLogger("guia-teste")
        self.nivel_anterior = self.logger.level
        self.propagacao_anterior = self.logger.propagate
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False
        self.destino = StringIO()
        self.handler = logging.StreamHandler(self.destino)
        self.handler.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
        self.logger.addHandler(self.handler)

    def tearDown(self):
        self.logger.removeHandler(self.handler)
        self.handler.close()
        self.logger.setLevel(self.nivel_anterior)
        self.logger.propagate = self.propagacao_anterior

    def test_interpolacao(self):
        self.logger.info("Importados: %s", 3)
        self.assertEqual(self.destino.getvalue(), "INFO | Importados: 3\n")

    def test_nivel_do_handler(self):
        self.handler.setLevel(logging.WARNING)
        self.logger.info("Não deve aparecer")
        self.logger.warning("Atenção")
        self.assertEqual(self.destino.getvalue(), "WARNING | Atenção\n")

    def test_captura_com_assertlogs(self):
        with self.assertLogs(self.logger, level="ERROR") as captura:
            self.logger.error("Falha fictícia")
        self.assertIn("Falha fictícia", captura.output[0])

if __name__ == "__main__":
    unittest.main()
```

```bash
python logging_testes.py -v
```

Prefira testar nível, mensagem e contexto, sem comparar datas atuais ou caminhos completos.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| INFO não aparece | Nível efetivo WARNING ou superior | Confira logger e handler |
| Mensagem duplicada | Handlers repetidos ou propagação | Configure uma vez e revise a hierarquia |
| `basicConfig()` ignorado | Já existem handlers no raiz | Respeite a configuração existente ou substitua de forma intencional |
| Erro de formatação | Campo de `extra` ausente ou formato incompatível | Garanta um contrato de contexto |
| Arquivo cresce sem limite | Ausência de rotação e retenção | Configure uma política adequada |
| Log vazou um segredo | Conteúdo sensível no evento ou traceback | Remova na origem e revise artefatos compartilhados |

- [logging](https://docs.python.org/3.13/library/logging.html)
- [Tutorial de logging](https://docs.python.org/3.13/howto/logging.html)
- [Logging cookbook](https://docs.python.org/3.13/howto/logging-cookbook.html)
- [Handlers](https://docs.python.org/3.13/library/logging.handlers.html)
- [Configuração](https://docs.python.org/3.13/library/logging.config.html)
- [Apresentação opcional com Rich](rich.md#integração-com-logging)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
