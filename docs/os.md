# Guia completo de os

O módulo **`os`** fornece interfaces para o sistema operacional: diretórios, arquivos, variáveis de ambiente,
metadados e processos. Faz parte da biblioteca padrão e não exige instalação.

**Referência:** Python 3.13. Exemplos independentes do SystemMonitor, sem bibliotecas externas.
Leia as [orientações de execução e segurança](stdlib.md) antes de começar.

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

Utilize `os` quando precisar interagir com recursos oferecidos pelo sistema.
Ele não fornece uma abstração idêntica para todos os sistemas: permissões, sinais e algumas funções são específicos.

Confira a disponibilidade:

```bash
python -c "import os; print('os disponível')"
```

`os.name` identifica uma família de interfaces, como `posix` ou `nt`; não identifica uma distribuição Linux.
Para detalhes do sistema, utilize [platform](platform.md).

Os exemplos de escrita criam somente dados fictícios em diretórios temporários.
Não substitua os caminhos por pastas importantes antes de revisar as operações.

## 2. Fundamentos e APIs principais

| API | Finalidade |
| --- | --- |
| `os.getcwd()` | Retorna o diretório de trabalho atual |
| `os.chdir(caminho)` | Altera o diretório de trabalho do processo |
| `os.fspath(objeto)` | Converte um objeto compatível com caminhos para `str` ou `bytes` |
| `os.path.join(...)` | Monta caminhos de acordo com a plataforma |
| `os.path.abspath(caminho)` | Produz um caminho absoluto em relação ao diretório atual |
| `os.path.realpath(caminho)` | Resolve componentes de caminho, incluindo links simbólicos |
| `os.path.exists(caminho)` | Consulta existência; pode retornar falso para um link quebrado |
| `os.makedirs(caminho, exist_ok=True)` | Cria uma hierarquia de diretórios |
| `os.scandir(caminho)` | Itera entradas com acesso a metadados |
| `os.walk(caminho)` | Percorre uma árvore de diretórios |
| `os.stat(caminho)` | Consulta tamanho, horários e outros metadados |
| `os.getenv(nome, padrao)` | Lê uma variável de ambiente |
| `os.environ` | Mapeamento de variáveis de ambiente do processo |
| `os.rename(origem, destino)` | Renomeia ou move dentro das possibilidades do sistema de arquivos |
| `os.replace(origem, destino)` | Substitui o destino; pode sobrescrever dados existentes |
| `os.remove(caminho)` | Remove um arquivo |
| `os.rmdir(caminho)` | Remove um diretório vazio |

`os.path` trabalha com caminhos, não com o conteúdo dos arquivos.
`pathlib` oferece uma alternativa orientada a objetos; `shutil` inclui cópia de arquivos e operações de nível mais alto.
Para executar programas externos, prefira [subprocess](subprocess.md) a `os.system()`.

## 3. Operações essenciais

### Criar e listar uma pasta

Salve como `os_diretorios.py`:

```python
# arquivo: os_diretorios.py
import os
from tempfile import TemporaryDirectory

with TemporaryDirectory(prefix="guia-os-") as temporario:
    pasta = os.path.join(temporario, "documentos")
    os.makedirs(pasta, exist_ok=True)
    for nome, conteudo in [("ata.txt", "Reunião"), ("guia.txt", "Instruções")]:
        with open(os.path.join(pasta, nome), "w", encoding="utf-8") as arquivo:
            arquivo.write(conteudo)

    print("Pasta criada: documentos")
    with os.scandir(pasta) as entradas:
        for entrada in sorted(entradas, key=lambda item: item.name):
            tipo = "arquivo" if entrada.is_file(follow_symlinks=False) else "outro"
            print(f"- {entrada.name}: {tipo}")
```

```bash
python os_diretorios.py
```

![Pasta documentos criada com os arquivos ata.txt e guia.txt listados em ordem|700](images/os/diretorios.svg)

O contexto fecha o iterador de `scandir`. A ordenação explícita evita depender da ordem do sistema de arquivos.
`follow_symlinks=False` consulta a entrada sem tratar o alvo de um link como arquivo comum.

### Ler configurações do ambiente sem expor segredos

Salve como `os_ambiente.py`:

```python
# arquivo: os_ambiente.py
import os
from unittest.mock import patch

def ler_tentativas():
    valor = os.getenv("GUIA_TENTATIVAS", "3")
    try:
        quantidade = int(valor)
    except ValueError as erro:
        raise ValueError("GUIA_TENTATIVAS deve ser um inteiro") from erro
    if not 1 <= quantidade <= 10:
        raise ValueError("GUIA_TENTATIVAS deve estar entre 1 e 10")
    return quantidade

# O ambiente controlado é exclusivo da demonstração e é restaurado ao sair.
with patch.dict(os.environ, {"GUIA_TENTATIVAS": "4"}):
    print(f"Tentativas configuradas: {ler_tentativas()}")

with patch.dict(os.environ, {"GUIA_TENTATIVAS": "quatro"}):
    try:
        ler_tentativas()
    except ValueError as erro:
        print(f"Configuração rejeitada: {erro}")
```

```bash
python os_ambiente.py
```

![Configuração válida de quatro tentativas e rejeição de um valor que não é inteiro|700](images/os/ambiente.svg)

Variáveis de ambiente são strings. Definir um valor padrão não substitui validação de tipo e faixa.
Um arquivo `.env` não é carregado automaticamente por `os`.
`patch.dict` pertence à biblioteca padrão e é usado aqui apenas para tornar o cenário reproduzível.

## 4. Recursos avançados e limitações

### Caminhos, diretório atual e links

- Um caminho relativo depende de `os.getcwd()`, não da pasta do arquivo Python.
- `os.chdir()` afeta o processo inteiro, podendo interferir com outras tarefas ou threads.
- `os.path.join(base, parte)` descarta componentes anteriores se `parte` for um caminho absoluto.
- `abspath()` e `normpath()` não garantem que um caminho esteja dentro de uma pasta autorizada.
- `realpath()` resolve links, mas uma verificação seguida de uso ainda pode sofrer alteração concorrente.
- Para percursos reais, escolha uma política para links simbólicos; `os.walk()` não segue diretórios-link por padrão.
- Uma comparação ingênua com `startswith()` não valida pertencimento: `/dados2` também começa com `/dados`.

### Metadados e permissões

`os.stat().st_size` mede bytes, não quantidade de caracteres.
`st_mtime` representa a última modificação; `st_ctime` não deve ser tratado como data de criação portátil.
Use `os.lstat()` para consultar o próprio link simbólico.

`os.chmod()` altera permissões, com diferenças entre POSIX e Windows.
A `umask` pode restringir permissões durante a criação.
Não altere a `umask` global de uma aplicação concorrente sem planejar os efeitos.

Evite consultar `os.access()` e assumir que a operação seguinte terá sucesso.
Tente a operação e trate `PermissionError`, `FileNotFoundError` e outros `OSError`.
O estado do sistema pode mudar entre uma consulta e o uso do arquivo.

### Movimentação e exclusão

`rename()` e `replace()` não são uma cópia entre qualquer par de discos.
O comportamento de sobrescrita de `rename()` varia; `replace()` expressa a intenção de substituir.
Uma substituição atômica bem-sucedida não significa, por si só, durabilidade após queda de energia.

`os.remove()` e `os.rmdir()` não enviam itens para uma lixeira.
Este guia não executa exclusões em arquivos preexistentes do usuário.

## 5. Projetos independentes

### Organizador de materiais de um curso

**Objetivo:** mover arquivos fictícios para pastas por extensão.
A lista de nomes é controlada, e os destinos não contêm arquivos anteriores.

```python
# arquivo: os_organizador.py
import os
from tempfile import TemporaryDirectory

categorias = {".txt": "textos", ".csv": "planilhas", ".png": "imagens"}
nomes = ["aula.txt", "notas.csv", "capa.png"]

with TemporaryDirectory(prefix="curso-") as raiz:
    for nome in nomes:
        with open(os.path.join(raiz, nome), "w", encoding="utf-8") as arquivo:
            arquivo.write("conteúdo fictício")

    print("Organização de materiais:")
    for nome in sorted(nomes):
        extensao = os.path.splitext(nome)[1].lower()
        categoria = categorias.get(extensao, "outros")
        pasta = os.path.join(raiz, categoria)
        os.makedirs(pasta, exist_ok=True)
        os.rename(os.path.join(raiz, nome), os.path.join(pasta, nome))
        print(f"- {nome} -> {categoria}/{nome}")
```

```bash
python os_organizador.py
```

![Três materiais fictícios organizados em pastas de textos, imagens e planilhas|700](images/os/organizador.svg)

**Como funciona:** `splitext()` separa a extensão e `rename()` movimenta o item.
O exemplo não depende de comandos de shell.

**Para adaptar:** faça uma prévia antes de mover, valide nomes e defina uma política para colisões.
Não aplique o laço a uma pasta real sem confirmação e backup.

### Inventário de uma biblioteca digital

**Objetivo:** percorrer uma árvore fictícia e apresentar tamanhos de arquivos, sem divulgar caminhos absolutos.

```python
# arquivo: os_inventario.py
import os
from tempfile import TemporaryDirectory

with TemporaryDirectory(prefix="biblioteca-") as raiz:
    arquivos = {"ficcao/conto.txt": b"Era uma vez", "tecnicos/python.txt": b"Python"}
    for relativo, conteudo in arquivos.items():
        caminho = os.path.join(raiz, *relativo.split("/"))
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "wb") as arquivo:
            arquivo.write(conteudo)

    total = 0
    print("Inventário:")
    for pasta, diretorios, nomes in os.walk(raiz, followlinks=False):
        diretorios.sort()
        for nome in sorted(nomes):
            caminho = os.path.join(pasta, nome)
            tamanho = os.stat(caminho).st_size
            relativo = os.path.relpath(caminho, raiz).replace(os.sep, "/")
            print(f"- {relativo}: {tamanho} bytes")
            total += tamanho
    print(f"Total: {total} bytes")
```

```bash
python os_inventario.py
```

![Inventário de dois arquivos de uma biblioteca digital, totalizando dezessete bytes|700](images/os/inventario.svg)

**Para adaptar:** trate arquivos removidos durante a consulta, erros de permissão e links simbólicos.
Para uma árvore não confiável, não basta configurar `followlinks=False`: nomes de arquivos também podem ser links.
Não leia alvos sensíveis sem uma política explícita.

## 6. Boas práticas

- Utilize nomes e caminhos controlados nas demonstrações.
- Não imprima `os.environ` completo: ele pode conter tokens e credenciais.
- Use `with open(...)` e codificação explícita para arquivos de texto.
- Não suponha que uma extensão comprove o formato real do arquivo.
- Diferencie operações de consulta de operações que movem, sobrescrevem ou apagam.
- Não use `os.system()` com entrada externa; veja [subprocess](subprocess.md).
- Trate erros perto da operação; evite `except OSError: pass`.
- `pathlib` costuma simplificar código de caminhos; não misture bytes e strings sem necessidade.

## 7. Testes

Salve como `os_testes.py`. Todos os dados de arquivo são temporários:

```python
# arquivo: os_testes.py
import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

class TestOs(unittest.TestCase):
    def test_criacao_e_listagem(self):
        with TemporaryDirectory() as raiz:
            pasta = os.path.join(raiz, "materiais")
            os.makedirs(pasta)
            self.assertTrue(os.path.isdir(pasta))
            self.assertEqual(os.listdir(pasta), [])

    def test_ambiente_controlado(self):
        with patch.dict(os.environ, {"GUIA_AMBIENTE": "teste"}, clear=True):
            self.assertEqual(os.getenv("GUIA_AMBIENTE"), "teste")
            self.assertEqual(os.getenv("AUSENTE", "padrao"), "padrao")

    def test_substituicao_apenas_em_pasta_temporaria(self):
        with TemporaryDirectory() as raiz:
            origem = os.path.join(raiz, "novo.txt")
            destino = os.path.join(raiz, "final.txt")
            for caminho, texto in [(origem, "novo"), (destino, "antigo")]:
                with open(caminho, "w", encoding="utf-8") as arquivo:
                    arquivo.write(texto)
            os.replace(origem, destino)
            with open(destino, encoding="utf-8") as arquivo:
                self.assertEqual(arquivo.read(), "novo")
            self.assertFalse(os.path.exists(origem))

if __name__ == "__main__":
    unittest.main()
```

```bash
python os_testes.py -v
```

Teste regras de categorização separadamente da movimentação.
Simule permissões com mocks quando o ambiente de testes não puder reproduzi-las de forma confiável.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| `FileNotFoundError` | Origem ausente ou caminho relativo incorreto | Confira a base e trate desaparecimentos |
| `PermissionError` | Operação não permitida | Não execute como administrador apenas para ocultar o problema |
| `FileExistsError` | Criação de algo que já existe | Defina se o caso é aceitável ou uma colisão |
| `NotADirectoryError` | Parte do caminho é um arquivo | Verifique a estrutura esperada |
| `OSError` ao mover | Sistemas de arquivos distintos ou outra restrição | Consulte o erro e escolha cópia controlada quando apropriado |
| Importação estranha | Arquivo local chamado `os.py` ou outro nome conflitante | Use os nomes de exemplo recomendados |

- [os](https://docs.python.org/3.13/library/os.html)
- [os.path](https://docs.python.org/3.13/library/os.path.html)
- [pathlib](https://docs.python.org/3.13/library/pathlib.html)
- [shutil](https://docs.python.org/3.13/library/shutil.html)
- [tempfile](https://docs.python.org/3.13/library/tempfile.html)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
