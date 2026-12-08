# Guia completo de csv

O módulo **`csv`** lê e escreve dados tabulares delimitados.
Ele integra a biblioteca padrão, não exige instalação e trata corretamente aspas, delimitadores dentro de campos
e registros que podem ocupar mais de uma linha física.

**Referência:** Python 3.13. Exemplos independentes do SystemMonitor.
Consulte as [orientações gerais](stdlib.md).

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
python -c "import csv; print('csv disponível')"
```

CSV não é um arquivo de planilha com tipos, fórmulas e estilos definidos.
O delimitador pode ser vírgula, ponto e vírgula ou outro caractere combinado com o produtor.
O consumidor pode interpretar valores de formas diferentes.

Não leia CSV com `linha.split(",")`: uma vírgula pode fazer parte de um campo entre aspas.
Não salve seu programa como `csv.py`.
Os exemplos em arquivo usam diretórios temporários.

## 2. Fundamentos e APIs principais

| API ou opção | Finalidade |
| --- | --- |
| `csv.reader(fluxo)` | Lê cada registro como uma lista |
| `csv.writer(fluxo)` | Escreve registros a partir de sequências |
| `csv.DictReader(fluxo)` | Associa campos aos nomes do cabeçalho |
| `csv.DictWriter(fluxo, fieldnames=...)` | Escreve dicionários com colunas em ordem explícita |
| `writerow(registro)` | Escreve um registro |
| `writerows(registros)` | Escreve vários registros |
| `writeheader()` | Escreve o cabeçalho de um `DictWriter` |
| `delimiter=";"` | Define o separador |
| `quotechar='"'` | Define o caractere de aspas |
| `quoting=csv.QUOTE_MINIMAL` | Coloca aspas quando necessário |
| `lineterminator="\n"` | Define a terminação de registro na escrita |
| `strict=True` | Rejeita alguns problemas de estrutura CSV |
| `csv.Sniffer` | Tenta inferir dialeto e presença de cabeçalho por heurística |
| `csv.field_size_limit(...)` | Consulta ou modifica o limite de tamanho de campo do parser |
| `csv.Error` | Erro de processamento CSV |

Abra arquivos CSV de texto com **`newline=""`**.
Isso permite ao módulo tratar os finais de linha adequadamente, inclusive em campos que contêm quebras.
Defina `encoding="utf-8"` ou a codificação combinada com o fornecedor.

Por padrão, os valores lidos são strings.
Converta tipos explicitamente; `QUOTE_NONNUMERIC` usa `float` para campos não delimitados por aspas e
não é uma solução geral de validação nem de valores financeiros exatos.

## 3. Operações essenciais

### Ler campos que contêm vírgulas

```python
# arquivo: csv_leitura.py
import csv
from io import StringIO

texto = 'codigo,produto,quantidade\nL1,"Livro, edição especial",2\nL2,Caderno,5\n'
leitor = csv.DictReader(StringIO(texto, newline=""))
print("Registros interpretados:")
for linha in leitor:
    quantidade = int(linha["quantidade"])
    print(f"- {linha['codigo']} | {linha['produto']} | {quantidade} unidades")
```

```bash
python csv_leitura.py
```

![Dois registros interpretados, preservando a vírgula dentro do nome de um livro](images/csv/leitura.svg)

As aspas são parte da sintaxe de transporte e não aparecem como parte do valor recuperado.
Uma conversão inválida de quantidade gera `ValueError`, não `csv.Error`.

### Escrever com cabeçalho e delimitador explícito

```python
# arquivo: csv_escrita.py
import csv
from io import StringIO

destino = StringIO(newline="")
escritor = csv.DictWriter(
    destino,
    fieldnames=["produto", "quantidade", "observacao"],
    delimiter=";",
    lineterminator="\n",
)
escritor.writeheader()
escritor.writerows([
    {"produto": "Caderno", "quantidade": 3, "observacao": "capa azul"},
    {"produto": "Kit", "quantidade": 1, "observacao": "livro; marcador"},
])
print(destino.getvalue(), end="")
```

```bash
python csv_escrita.py
```

![CSV com ponto e vírgula e aspas no campo que contém o próprio delimitador](images/csv/escrita.svg)

`fieldnames` define a ordem das colunas.
Por padrão, `DictWriter` rejeita chaves extras; isso ajuda a detectar dados inesperados.
Campos ausentes usam `restval`, cuja configuração padrão é uma string vazia.

## 4. Recursos avançados e limitações

### Validação de estrutura

`DictReader` não comprova que o cabeçalho seja correto ou único.
Se houver colunas extras, elas são associadas à chave `restkey`, por padrão `None`.
Se faltarem colunas, o valor padrão de `restval` é `None`.
Valide nomes, duplicatas e quantidade de campos antes de aceitar um registro.

`reader.line_num` conta linhas físicas consumidas, não necessariamente registros.
Um único registro com um campo multilinha pode ocupar várias linhas.
`strict=True` ajuda com a sintaxe, mas não verifica tipos nem regras de negócio.

`Sniffer` utiliza heurísticas e pode errar com amostras pequenas ou dados incomuns.
Quando o contrato do arquivo for conhecido, configure o dialeto explicitamente.

### Tipos, codificação e interoperabilidade

- `None` é escrito como campo vazio; a distinção pode se perder na leitura.
- Datas devem ter um formato documentado, como ISO.
- Valores monetários devem ter separador e precisão definidos; use `Decimal` para cálculos.
- UTF-8 não é inferido pelo módulo `csv`.
- `utf-8-sig` pode ser útil para arquivos com BOM, conforme o contrato do consumidor.
- Limite tamanho de arquivo, quantidade de registros e tamanho de campos em entradas não confiáveis.

### Fórmulas em planilhas

Aspas de CSV não neutralizam fórmulas.
Alguns programas de planilha interpretam campos que começam com `=`, `+`, `-` ou `@` como expressões.
Controles e espaços também podem influenciar a interpretação.
Não existe um escape universal que preserve todos os dados para todos os consumidores.

O exemplo seguinte **rejeita** um campo textual suspeito em vez de fingir que as aspas são proteção:

```python
# arquivo: csv_seguranca.py
import csv
from io import StringIO

def validar_texto_para_planilha(valor):
    if any(controle in valor for controle in "\t\r\n"):
        raise ValueError("Controle não permitido no campo textual")
    if valor.lstrip().startswith(("=", "+", "-", "@")):
        raise ValueError("Possível fórmula em campo textual")
    return valor

destino = StringIO(newline="")
escritor = csv.writer(destino, lineterminator="\n")
try:
    nome = validar_texto_para_planilha("=1+1")
    escritor.writerow([nome, 2])
except ValueError as erro:
    print(f"Exportação cancelada: {erro}")
print(f"Nenhuma linha exportada: {destino.getvalue() == ''}")
```

```bash
python csv_seguranca.py
```

![Exportação cancelada ao detectar possível fórmula, sem gravar uma linha](images/csv/seguranca.svg)

Essa é uma política restritiva de demonstração para um campo textual, não um sanitizador universal.
Para produção, avalie o consumidor, tipos das colunas e ameaças; rejeitar `-` indiscriminadamente em colunas
numéricas impediria valores negativos legítimos.

## 5. Projetos independentes

### Relatório de vendas de uma papelaria

**Objetivo:** interpretar registros e calcular totais exatos com `Decimal`.

```python
# arquivo: csv_vendas.py
import csv
from decimal import Decimal
from io import StringIO

conteudo = (
    "produto;quantidade;preco_unitario\n"
    "Caderno;3;12.50\n"
    "Caneta;4;2.25\n"
)
total = Decimal("0")
print("Relatório fictício de vendas:")
for linha in csv.DictReader(StringIO(conteudo, newline=""), delimiter=";"):
    quantidade = int(linha["quantidade"])
    preco = Decimal(linha["preco_unitario"])
    if quantidade < 0 or not preco.is_finite() or preco < 0:
        raise ValueError("Quantidade e preço devem ser válidos e não negativos")
    subtotal = quantidade * preco
    total += subtotal
    print(f"- {linha['produto']}: {quantidade} x {preco:.2f} = {subtotal:.2f}")
print(f"Total: {total:.2f}")
```

```bash
python csv_vendas.py
```

![Vendas de cadernos e canetas com subtotais e total de 46,50](images/csv/vendas.svg)

**Para adaptar:** valide cabeçalho, limites e política de arredondamento.
Não troque vírgulas e pontos indiscriminadamente em preços recebidos de fontes com formatos diferentes.

### Exportação de inscrições de um curso

**Objetivo:** gravar e reler uma lista em arquivo temporário, preservando acentos e delimitadores.

```python
# arquivo: csv_inscricoes.py
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

inscricoes = [
    {"nome": "Ana", "curso": "Python inicial"},
    {"nome": "João", "curso": "Dados, análise e gráficos"},
]
with TemporaryDirectory(prefix="inscricoes-") as pasta:
    caminho = Path(pasta) / "inscricoes.csv"
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=["nome", "curso"], lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(inscricoes)
    print("Conteúdo fictício de inscricoes.csv:")
    print(caminho.read_text(encoding="utf-8"), end="")
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        recuperadas = list(csv.DictReader(arquivo))
    print(f"Registros recuperados: {len(recuperadas)}")
```

```bash
python csv_inscricoes.py
```

![Arquivo CSV de duas inscrições com acentos e campo com vírgula entre aspas](images/csv/inscricoes.svg)

**Para adaptar:** defina retenção e privacidade; listas de participantes reais podem conter dados pessoais.
Os nomes deste exemplo são fictícios e o arquivo desaparece ao sair do contexto temporário.

## 6. Boas práticas

- Utilize o parser CSV em vez de separar strings manualmente.
- Abra arquivos com `newline=""` e codificação explícita.
- Valide cabeçalhos únicos, tipos e número de colunas.
- Não confunda CSV com uma planilha tipada.
- Trate riscos de fórmulas quando o destino for um programa de planilha.
- Defina formatos para datas, decimais e valores ausentes.
- Processe registros em fluxo quando possível, sem converter arquivos enormes inteiros em listas.
- Não publique relatórios com dados pessoais sem revisão.

## 7. Testes

Salve como `csv_testes.py`:

```python
# arquivo: csv_testes.py
import csv
import unittest
from io import StringIO

class TestCsv(unittest.TestCase):
    def test_virgula_dentro_de_campo(self):
        registros = list(csv.reader(StringIO('nome,curso\nAna,"Dados, análise"\n', newline="")))
        self.assertEqual(registros[1], ["Ana", "Dados, análise"])

    def test_campo_multilinha(self):
        texto = 'id,nota\n1,"primeira linha\nsegunda linha"\n'
        registros = list(csv.DictReader(StringIO(texto, newline="")))
        self.assertEqual(len(registros), 1)
        self.assertEqual(registros[0]["nota"], "primeira linha\nsegunda linha")

    def test_ciclo_completo(self):
        destino = StringIO(newline="")
        csv.writer(destino).writerow(["João", "curso; avançado", 'texto "citado"'])
        destino.seek(0)
        self.assertEqual(next(csv.reader(destino)), ["João", "curso; avançado", 'texto "citado"'])

    def test_coluna_extra_rejeitada_na_escrita(self):
        escritor = csv.DictWriter(StringIO(), fieldnames=["nome"])
        with self.assertRaises(ValueError):
            escritor.writerow({"nome": "Ana", "segredo": "não exportar"})

if __name__ == "__main__":
    unittest.main()
```

```bash
python csv_testes.py -v
```

Adicione testes do contrato da aplicação: cabeçalhos duplicados, campo vazio, linhas extras e fórmulas.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| Linhas em branco inesperadas | Tratamento inadequado de finais de linha | Use `newline=""` |
| Colunas deslocadas | Delimitador incorreto ou divisão manual | Configure o dialeto e use `csv.reader` |
| Acentos corrompidos | Codificação divergente | Combine a codificação com o produtor |
| Número continua sendo texto | Comportamento padrão | Converta e valide explicitamente |
| Fórmula executada na planilha | Entrada externa interpretada pelo consumidor | Aplique uma política específica para esse destino |
| Cabeçalho repetido perdeu valor | Nomes duplicados em `DictReader` | Valide unicidade antes de processar |

- [csv](https://docs.python.org/3.13/library/csv.html)
- [decimal](https://docs.python.org/3.13/library/decimal.html)
- [io.StringIO](https://docs.python.org/3.13/library/io.html#io.StringIO)
- [Datas e horários](datetime.md)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
