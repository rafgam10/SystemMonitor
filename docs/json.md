# Guia completo de json

O módulo **`json`** converte dados Python para JSON e interpreta documentos JSON.
É distribuído com o Python e não exige instalação.
JSON é um formato de dados, não código executável nem um banco de dados.

**Referência:** Python 3.13. Exemplos independentes do SystemMonitor.
Leia as [orientações gerais](stdlib.md).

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
python -c "import json; print('json disponível')"
```

JSON é útil em configurações, APIs, exportações e intercâmbio entre processos.
Não salve o exemplo como `json.py`, pois ele pode ocultar o módulo padrão.

Arquivos são abertos com UTF-8 explícito.
Os exemplos com escrita utilizam diretórios temporários e não alteram configurações reais.
Não utilize `eval()` ou `exec()` para ler JSON.

## 2. Fundamentos e APIs principais

| API ou opção | Finalidade |
| --- | --- |
| `json.dumps(objeto)` | Retorna uma string JSON |
| `json.loads(texto)` | Interpreta uma string, `bytes` ou `bytearray` com JSON |
| `json.dump(objeto, arquivo)` | Escreve JSON em um fluxo de texto |
| `json.load(arquivo)` | Lê um documento de um arquivo |
| `indent=2` | Formata com indentação |
| `ensure_ascii=False` | Preserva caracteres Unicode legíveis no texto produzido |
| `sort_keys=True` | Ordena chaves para uma saída previsível |
| `allow_nan=False` | Rejeita NaN e infinitos na serialização |
| `default=funcao` | Define conversão de tipos não suportados |
| `object_hook=funcao` | Transforma objetos durante a leitura |
| `object_pairs_hook=funcao` | Recebe pares e permite detectar chaves repetidas |
| `parse_float=Decimal` | Interpreta números decimais com `Decimal` |
| `parse_constant=funcao` | Controla constantes não padronizadas como NaN |
| `json.JSONDecodeError` | Erro de sintaxe com posição, linha e coluna |

### Correspondência de tipos

| JSON | Python |
| --- | --- |
| Objeto | `dict` |
| Array | `list` |
| String | `str` |
| Número inteiro | `int` |
| Número fracionário | `float` por padrão |
| `true` e `false` | `True` e `False` |
| `null` | `None` |

Tuplas são serializadas como arrays e retornam como listas.
Chaves de objetos JSON são strings; um ciclo completo não preserva automaticamente todas as estruturas Python.
`set`, `datetime` e `Decimal` não são serializados pelo encoder padrão.

## 3. Operações essenciais

### Converter e apresentar um documento

```python
# arquivo: json_basico.py
import json

produto = {"nome": "Caderno", "estoque": 12, "ativo": True, "observacao": None}
texto = json.dumps(produto, ensure_ascii=False, indent=2, allow_nan=False)
print(texto)
restaurado = json.loads(texto)
print(f"Nome recuperado: {restaurado['nome']}")
print(f"Estoque é inteiro: {type(restaurado['estoque']) is int}")
```

```bash
python json_basico.py
```

![Produto JSON formatado com estoque, booleano e null, seguido de dados recuperados](images/json/basico.svg)

Use `print(json.dumps(...))` para visualizar JSON, não `print(dicionario)`.
A representação Python pode conter aspas simples, `True` e `None`, que não são JSON válido.

### Tratar sintaxe e rejeitar chaves duplicadas

```python
# arquivo: json_validacao.py
import json

def sem_duplicatas(pares):
    resultado = {}
    for chave, valor in pares:
        if chave in resultado:
            raise ValueError(f"Chave duplicada: {chave}")
        resultado[chave] = valor
    return resultado

for texto in ['{"porta": }', '{"porta": 8000, "porta": 9000}']:
    try:
        json.loads(texto, object_pairs_hook=sem_duplicatas)
    except json.JSONDecodeError as erro:
        print(f"Sintaxe inválida: linha {erro.lineno}, coluna {erro.colno}")
    except ValueError as erro:
        print(f"Documento rejeitado: {erro}")
```

```bash
python json_validacao.py
```

![Documento com sintaxe inválida identificado por linha e coluna e rejeição de chave porta duplicada](images/json/validacao.svg)

Por padrão, chaves repetidas são aceitas e o último valor prevalece.
Interpretar a sintaxe não valida regras de negócio: tipos, faixas e campos obrigatórios precisam de verificações.

## 4. Recursos avançados e limitações

### Números, datas e tipos próprios

Dinheiro geralmente exige `Decimal` ou uma representação inteira na menor unidade.
Serializar `Decimal` como `float` pode reintroduzir imprecisão.
Escolha um contrato, como strings decimais, e valide esse contrato na leitura.

```python
# arquivo: json_tipos.py
import json
from datetime import datetime, timezone
from decimal import Decimal

def converter(valor):
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, datetime):
        if valor.utcoffset() is None:
            raise ValueError("Data deve incluir fuso")
        return valor.isoformat()
    raise TypeError(f"Tipo não suportado: {type(valor).__name__}")

registro = {
    "total": Decimal("129.90"),
    "criado_em": datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc),
}
print(json.dumps(registro, default=converter, ensure_ascii=False, indent=2, allow_nan=False))
valor = json.loads('{"total": 129.90}', parse_float=Decimal)["total"]
print(f"Leitura decimal exata: {valor} ({type(valor).__name__})")
```

```bash
python json_tipos.py
```

![Decimal exportado como string, data com fuso em ISO e número lido como Decimal](images/json/tipos.svg)

Evite `default=str` indiscriminadamente: ele pode esconder tipos inesperados ou expor representações privadas.
Uma string ISO não volta a ser `datetime` automaticamente.

### JSON estrito e volume de entrada

Por compatibilidade histórica, o módulo pode aceitar e produzir `NaN` e infinitos, que não são números JSON padrão.
`allow_nan=False` controla a escrita; na leitura, use `parse_constant` com uma função que levante erro.
O parâmetro `strict` do decoder não é um validador completo de esquema ou de todas as regras JSON.

Limite bytes antes de interpretar conteúdo não confiável.
Um documento grande ou profundamente aninhado pode consumir recursos; `json.load()` não é um parser de streaming.
Não monte arquivos concatenando várias chamadas a `dump()` sem separação e contrato de formato.
JSON Lines é outro formato: cada linha representa um documento e precisa de uma estratégia própria de leitura.

## 5. Projetos independentes

### Configuração de um clube de leitura

**Objetivo:** carregar e validar configurações fictícias com campos permitidos, tipos e faixas.

```python
# arquivo: json_configuracao.py
import json

def validar(configuracao):
    if not isinstance(configuracao, dict):
        raise ValueError("A raiz deve ser um objeto")
    if set(configuracao) != {"nome", "limite"}:
        raise ValueError("Campos esperados: nome e limite")
    nome = configuracao["nome"]
    limite = configuracao["limite"]
    if not isinstance(nome, str) or not nome.strip():
        raise ValueError("nome deve ser um texto não vazio")
    # bool é subclasse de int; a comparação exata evita aceitar True como 1.
    if type(limite) is not int or not 1 <= limite <= 100:
        raise ValueError("limite deve ser um inteiro entre 1 e 100")
    return configuracao

for texto in ['{"nome": "Leituras de sábado", "limite": 24}', '{"nome": "Clube", "limite": true}']:
    try:
        configuracao = validar(json.loads(texto))
        print(f"Configuração aceita: {configuracao['nome']} | limite {configuracao['limite']}")
    except ValueError as erro:
        print(f"Configuração rejeitada: {erro}")
```

```bash
python json_configuracao.py
```

![Configuração de clube aceita e rejeição de booleano no campo limite](images/json/configuracao.svg)

**Para adaptar:** diferencie erros de sintaxe, validação e acesso ao arquivo.
Não imprima uma configuração inteira quando ela puder conter segredos.
A validação é manual; o módulo `json` não inclui um validador JSON Schema.

### Catálogo salvo e recuperado

**Objetivo:** gravar uma exportação em pasta temporária, substituir o destino de forma controlada e reler o conteúdo.

```python
# arquivo: json_catalogo.py
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

catalogo = {"versao": 1, "livros": [{"titulo": "Python inicial", "disponivel": True}]}
with TemporaryDirectory(prefix="catalogo-") as pasta:
    destino = Path(pasta) / "catalogo.json"
    provisoria = destino.with_suffix(".tmp")
    with provisoria.open("w", encoding="utf-8") as arquivo:
        json.dump(catalogo, arquivo, ensure_ascii=False, indent=2, allow_nan=False)
        arquivo.write("\n")
    os.replace(provisoria, destino)
    with destino.open(encoding="utf-8") as arquivo:
        recuperado = json.load(arquivo)
    print("Arquivo temporário de demonstração: catalogo.json")
    print(f"Versão do catálogo: {recuperado['versao']}")
    print(f"Livros recuperados: {len(recuperado['livros'])}")
    print(f"Título: {recuperado['livros'][0]['titulo']}")
```

```bash
python json_catalogo.py
```

![Catálogo JSON salvo e relido com versão e título preservados](images/json/catalogo.svg)

**Para adaptar:** uma escrita de produção deve considerar permissões, concorrência, backup e limpeza em falhas.
O exemplo usa um diretório exclusivo, portanto o nome provisório não colide com arquivos de outras operações.
A substituição atômica não equivale a um protocolo completo de durabilidade ou a um banco transacional.

## 6. Boas práticas

- Valide estrutura, tipos, limites e campos depois da análise de sintaxe.
- Use UTF-8 e `ensure_ascii=False` quando a legibilidade de Unicode for desejada.
- Para valores financeiros, documente uma representação exata.
- Não use `eval()` ou `pickle` como substituto para dados JSON de origem externa.
- Controle duplicatas e números não padronizados quando a interoperabilidade exigir.
- Não acrescente comentários ou vírgulas finais supondo que sejam JSON válido.
- Limite o tamanho de entrada e evite registrar documentos com dados sensíveis.
- Defina uma versão para formatos que precisarão evoluir.

## 7. Testes

Salve como `json_testes.py`:

```python
# arquivo: json_testes.py
import json
import unittest
from decimal import Decimal

class TestJson(unittest.TestCase):
    def test_unicode_e_ciclo_completo(self):
        original = {"titulo": "Programação", "ativo": True}
        texto = json.dumps(original, ensure_ascii=False)
        self.assertIn("Programação", texto)
        self.assertEqual(json.loads(texto), original)

    def test_sintaxe_invalida(self):
        with self.assertRaises(json.JSONDecodeError):
            json.loads('{"valor": }')

    def test_decimal_na_leitura(self):
        resultado = json.loads('{"preco": 0.10}', parse_float=Decimal)
        self.assertEqual(resultado["preco"], Decimal("0.10"))

    def test_nan_rejeitado_na_escrita(self):
        with self.assertRaises(ValueError):
            json.dumps({"valor": float("nan")}, allow_nan=False)

if __name__ == "__main__":
    unittest.main()
```

```bash
python json_testes.py -v
```

Teste também campos ausentes, tipos inesperados e migração entre versões do formato da sua aplicação.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| `JSONDecodeError` | Sintaxe inválida, conteúdo vazio ou documento incompleto | Use linha e coluna para diagnóstico sem expor segredos |
| `TypeError` na escrita | Tipo não suportado | Converta explicitamente e rejeite tipos inesperados |
| Acentos como sequências `\u` | `ensure_ascii=True` | É JSON válido; use falso para apresentação legível |
| Tupla voltou como lista | Correspondência normal de JSON | Não espere preservar tipos Python arbitrários |
| Configuração incorreta foi aceita | Apenas a sintaxe foi validada | Aplique regras de esquema e negócio |
| Arquivo contém vários objetos soltos | Chamadas de `dump()` concatenadas | Grave um documento completo ou defina JSON Lines |

- [json](https://docs.python.org/3.13/library/json.html)
- [decimal](https://docs.python.org/3.13/library/decimal.html)
- [datetime](datetime.md)
- [os e substituição de arquivos](os.md)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
