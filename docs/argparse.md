# Guia completo de argparse

O módulo **`argparse`** transforma argumentos da linha de comando em valores e gera ajuda e mensagens de erro.
É distribuído com o Python e não precisa ser instalado.
Ele interpreta argumentos; não executa comandos de shell nem implementa regras de negócio automaticamente.

**Referência:** Python 3.13. Os exemplos são ferramentas fictícias, independentes do SystemMonitor.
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
python -c "import argparse; print('argparse disponível')"
```

O terminal entrega uma lista de strings ao processo.
O shell, quando utilizado pela pessoa, já fez a interpretação de aspas antes de o `argparse` receber os valores.
O parser não precisa separar novamente um argumento pelo espaço.

`parse_args()` lê `sys.argv[1:]` por padrão.
Para testes, você pode fornecer uma lista diretamente.
Não salve o exemplo como `argparse.py`.
Os comandos abaixo não gravam arquivos nem acessam a rede.

## 2. Fundamentos e APIs principais

| API ou opção | Finalidade |
| --- | --- |
| `ArgumentParser(...)` | Cria o parser e define apresentação e comportamento |
| `add_argument("nome")` | Adiciona um argumento posicional |
| `add_argument("--opcao")` | Adiciona uma opção |
| `type=int` | Converte e valida um valor |
| `choices=[...]` | Restringe os valores aceitos |
| `default=...` | Define um valor padrão |
| `required=True` | Exige uma opção; use com critério para não tornar a CLI confusa |
| `action="store_true"` | Cria uma flag que ativa um booleano |
| `BooleanOptionalAction` | Oferece formas como `--cache` e `--no-cache` |
| `nargs="+"` | Recebe um ou mais valores |
| `nargs="*"` | Recebe zero ou mais valores |
| `dest=...` | Escolhe o atributo no resultado |
| `metavar=...` | Define o nome mostrado na ajuda |
| `add_mutually_exclusive_group()` | Define opções incompatíveis |
| `add_subparsers()` | Organiza subcomandos |
| `set_defaults(func=...)` | Associa valores, como a função de um subcomando |
| `parse_args(lista)` | Interpreta argumentos e devolve um `Namespace` |
| `parse_known_args(lista)` | Separa argumentos reconhecidos e restantes |
| `parser.error(mensagem)` | Apresenta erro de uso e encerra com status 2 |

### Posicionais, opções e flags

- Um **posicional** é identificado pela posição, como o título de uma tarefa.
- Uma **opção** recebe um nome e geralmente um valor, como `--prioridade alta`.
- Uma **flag** ativa ou desativa comportamento, como `--concluida`.
- `--help` ou `-h` apresenta ajuda e normalmente encerra com status 0.
- Argumentos inválidos normalmente geram mensagem em stderr e status 2.

## 3. Operações essenciais

### Uma saudação configurável

```python
# arquivo: argparse_basico.py
import argparse

parser = argparse.ArgumentParser(
    prog="saudacao",
    description="Cria uma saudação fictícia.",
    allow_abbrev=False,
)
parser.add_argument("nome", help="nome usado na saudação")
parser.add_argument("--vezes", type=int, choices=range(1, 4), default=1, help="repetições: de 1 a 3")
parser.add_argument("--maiusculas", action="store_true", help="converte a mensagem para maiúsculas")
args = parser.parse_args()

mensagem = f"Olá, {args.nome}!"
if args.maiusculas:
    mensagem = mensagem.upper()
for _ in range(args.vezes):
    print(mensagem)
```

```bash
python argparse_basico.py "Clube de leitura" --vezes 2 --maiusculas
```

![Saudação em maiúsculas repetida duas vezes para Clube de leitura](images/argparse/basico.svg)

As aspas no terminal mantêm o nome como um único argumento.
`allow_abbrev=False` evita aceitar automaticamente prefixos abreviados de opções longas.

### Ajuda automática

O mesmo arquivo já possui ajuda:

```bash
python argparse_basico.py --help
```

![Ajuda gerada para a saudação com argumento nome, opção vezes e flag maiusculas](images/argparse/ajuda.svg)

A imagem usa a largura padrão controlada para a captura.
Palavras como `usage`, `options` e mensagens internas podem variar conforme versão e tradução.
O campo `help` de cada argumento é escrito pela aplicação.

### Validação de domínio

Evite `type=bool`: `bool("false")` é verdadeiro porque a string não está vazia.
Use flags ou uma conversão explícita apropriada.
Uma função de tipo pode levantar `ArgumentTypeError` para explicar uma faixa inválida:

```python
# arquivo: argparse_validacao.py
import argparse

def inteiro_positivo(texto):
    try:
        valor = int(texto)
    except ValueError as erro:
        raise argparse.ArgumentTypeError("informe um inteiro") from erro
    if valor <= 0:
        raise argparse.ArgumentTypeError("o valor deve ser maior que zero")
    return valor

parser = argparse.ArgumentParser(prog="lotes", allow_abbrev=False)
parser.add_argument("--tamanho", type=inteiro_positivo, default=10)
grupo = parser.add_mutually_exclusive_group()
grupo.add_argument("--silencioso", action="store_true")
grupo.add_argument("--detalhado", action="store_true")
args = parser.parse_args()
print(f"Tamanho do lote: {args.tamanho}")
print(f"Saída detalhada: {args.detalhado}")
```

```bash
python argparse_validacao.py --tamanho 25 --detalhado
```

![Tamanho de lote válido de vinte e cinco e modo detalhado ativado](images/argparse/validacao.svg)

Para observar um erro esperado, execute:

```bash
python argparse_validacao.py --tamanho 0
```

![Erro de uso indicando que tamanho deve ser maior que zero](images/argparse/erro.svg)

Esse último comando termina com **status 2**, intencionalmente.
Não confunda erro de uso com uma exceção não tratada da aplicação.

## 4. Recursos avançados e limitações

### Subcomandos e despacho

`add_subparsers(dest="comando", required=True)` exige a escolha de um subcomando.
Cada subparser possui seus próprios argumentos.
`set_defaults(func=...)` permite selecionar uma função de execução sem um grande bloco de comparações.

Coloque a criação do parser em uma função e evite executar `parse_args()` no momento da importação
de um módulo reutilizável.
Utilize uma função `main(argv=None)` e a guarda `if __name__ == "__main__":`.

### Arquivos e valores externos

Converter um argumento para `Path` não comprova existência, permissões ou tipo do arquivo.
Verifique essas condições no momento da operação e trate erros.
`argparse.FileType` pode abrir arquivos durante a análise; um modo de escrita pode truncar um arquivo
antes de outros argumentos serem validados. Para operações sensíveis, abra somente depois de validar tudo.

Evite senhas e tokens na linha de comando, pois podem aparecer no histórico e em listas de processos.
O parser não carrega `.env` nem configurações JSON automaticamente.
Se combinar padrões, arquivo, ambiente e CLI, documente a ordem de precedência.

### Argumentos desconhecidos e versões

`parse_known_args()` é útil para encaminhamento deliberado a outro parser.
Não o use apenas para ignorar erros de digitação.
O marcador `--` encerra a interpretação de opções para vários cenários, mas sua posição deve ser compatível
com a gramática escolhida e com os subcomandos.

Opções de apresentação introduzidas após Python 3.13 não são utilizadas neste guia.
Não presuma que exemplos de versões mais novas funcionem em um interpretador antigo.
`exit_on_error=False` não deve ser tratado como garantia de que nenhum caminho do parser chamará `SystemExit`.

## 5. Projetos independentes

### Gerenciador de tarefas em memória

**Objetivo:** demonstrar subcomandos de listagem e inclusão, sem prometer persistência.
Cada execução começa com a mesma lista fictícia.

```python
# arquivo: argparse_tarefas.py
import argparse

def listar(args):
    for numero, titulo in enumerate(["Revisar capítulo", "Preparar encontro"], start=1):
        print(f"{numero}. {titulo}")

def adicionar(args):
    print(f"Tarefa fictícia adicionada nesta execução: {args.titulo}")
    print(f"Prioridade: {args.prioridade}")
    print("Nenhum arquivo foi alterado; não há persistência.")

def criar_parser():
    parser = argparse.ArgumentParser(prog="tarefas", allow_abbrev=False)
    comandos = parser.add_subparsers(dest="comando", required=True)
    consulta = comandos.add_parser("listar", help="lista tarefas fictícias", allow_abbrev=False)
    consulta.set_defaults(func=listar)
    inclusao = comandos.add_parser("adicionar", help="simula uma inclusão", allow_abbrev=False)
    inclusao.add_argument("titulo")
    inclusao.add_argument("--prioridade", choices=["baixa", "media", "alta"], default="media")
    inclusao.set_defaults(func=adicionar)
    return parser

def main(argv=None):
    args = criar_parser().parse_args(argv)
    args.func(args)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
```

```bash
python argparse_tarefas.py listar
python argparse_tarefas.py adicionar "Revisar documentação" --prioridade alta
```

![Subcomando adicionar com título, prioridade alta e aviso de ausência de persistência](images/argparse/tarefas.svg)

**Para adaptar:** conecte as operações a uma camada de armazenamento e retorne códigos de falha adequados.
Confirme ações destrutivas e mantenha efeitos colaterais fora da criação do parser.

### Exportador fictício de catálogo

**Objetivo:** escolher JSON ou CSV pela CLI sem gravar arquivos.
A saída funcional vai para stdout, permitindo que quem executa decida se deseja redirecioná-la.

```python
# arquivo: argparse_exportador.py
import argparse
import csv
import json
import sys

def main(argv=None):
    parser = argparse.ArgumentParser(prog="catalogo", allow_abbrev=False)
    parser.add_argument("--formato", choices=["json", "csv"], default="json")
    parser.add_argument("--limite", type=int, choices=[1, 2], default=2)
    args = parser.parse_args(argv)
    livros = [
        {"titulo": "Python inicial", "estoque": 12},
        {"titulo": "Testes práticos", "estoque": 5},
    ][:args.limite]
    if args.formato == "json":
        print(json.dumps(livros, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        escritor = csv.DictWriter(sys.stdout, fieldnames=["titulo", "estoque"], lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(livros)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
```

```bash
python argparse_exportador.py --formato json --limite 1
```

![Um livro exportado como JSON após escolher formato e limite na linha de comando](images/argparse/exportador.svg)

**Para adaptar:** mantenha mensagens de diagnóstico em stderr para não invalidar a saída estruturada.
Redirecionar com `>` pode substituir um arquivo existente; revise o destino antes de fazê-lo.
Para CSV portátil em arquivos, abra o destino com `newline=""`, conforme o [guia de csv](csv.md).

## 6. Boas práticas

- Use nomes previsíveis e ajuda objetiva.
- Separe criação do parser, validação e execução.
- Valide faixas e combinações de argumentos antes de efeitos colaterais.
- Use códigos de saída para distinguir sucesso e falha.
- Não ignore opções desconhecidas sem uma finalidade explícita.
- Não passe valores de argumentos para um shell sem um projeto de segurança adequado.
- Evite prompts obrigatórios em ferramentas destinadas a automação.
- Não exponha segredos no histórico de comandos.
- Teste ajuda, argumentos válidos, ausência de obrigatórios e erros.

## 7. Testes

Salve como `argparse_testes.py`. Nenhum teste depende dos argumentos usados para iniciar o próprio teste:

```python
# arquivo: argparse_testes.py
import argparse
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import unittest

def criar_parser():
    parser = argparse.ArgumentParser(prog="exemplo", allow_abbrev=False)
    parser.add_argument("nome")
    parser.add_argument("--quantidade", type=int, choices=[1, 2, 3], default=1)
    parser.add_argument("--ativo", action="store_true")
    return parser

class TestArgparse(unittest.TestCase):
    def test_padrao(self):
        args = criar_parser().parse_args(["Ana"])
        self.assertEqual(args.quantidade, 1)
        self.assertFalse(args.ativo)

    def test_valores_validos(self):
        args = criar_parser().parse_args(["Ana", "--quantidade", "3", "--ativo"])
        self.assertEqual(args.quantidade, 3)
        self.assertTrue(args.ativo)

    def test_erro_de_uso(self):
        destino = StringIO()
        with redirect_stderr(destino), self.assertRaises(SystemExit) as contexto:
            criar_parser().parse_args(["Ana", "--quantidade", "9"])
        self.assertEqual(contexto.exception.code, 2)
        self.assertIn("--quantidade", destino.getvalue())

    def test_ajuda(self):
        destino = StringIO()
        with redirect_stdout(destino), self.assertRaises(SystemExit) as contexto:
            criar_parser().parse_args(["--help"])
        self.assertEqual(contexto.exception.code, 0)
        self.assertIn("--ativo", destino.getvalue())

if __name__ == "__main__":
    unittest.main()
```

```bash
python argparse_testes.py -v
```

Teste as funções de negócio sem parser e depois acrescente testes de integração da CLI.
Evite exigir correspondência literal com toda uma mensagem interna que pode mudar entre versões.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| `unrecognized arguments` | Opção errada ou argumentos no subcomando incorreto | Consulte `--help` no nível adequado |
| `SystemExit: 2` em um teste | Entrada inválida para o parser | Capture e verifique o código quando for esperado |
| `--ativo false` não funciona | Flag não recebe valor de texto | Use a flag apropriada ou conversão explícita |
| `bool("false")` virou verdadeiro | `type=bool` | Use `store_true` ou uma política de booleanos |
| Arquivo foi aberto cedo demais | Uso de `FileType` na análise | Abra após concluir a validação |
| Importar módulo executa a CLI | `parse_args()` no topo de um módulo reutilizável | Use `main()` e a guarda de execução |

- [argparse](https://docs.python.org/3.13/library/argparse.html)
- [Tutorial de argparse](https://docs.python.org/3.13/howto/argparse.html)
- [sys.argv](https://docs.python.org/3.13/library/sys.html#sys.argv)
- [Execução de processos](subprocess.md)
- [Logs separados da saída funcional](logging.md)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
