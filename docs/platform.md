# Guia completo de platform

O módulo **`platform`** consulta informações sobre o sistema e o interpretador Python.
Ele integra a biblioteca padrão e não precisa ser instalado.
É útil para diagnóstico e adaptação de ferramentas, mas não substitui detecção de funcionalidades.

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

Importe diretamente:

```bash
python -c "import platform; print('platform disponível')"
```

Os dados retornados dependem da máquina, do sistema operacional e do ambiente, incluindo contêineres.
Hostname, versão de kernel e outros campos podem identificar uma infraestrutura.
Não publique um relatório completo sem revisão.

Para manter as imagens reproduzíveis e privadas, os exemplos ilustrados usam **respostas simuladas**
com `unittest.mock.patch`. As funções chamadas são reais, mas os valores são fictícios.
Para consultar seu computador, execute apenas as chamadas indicadas na tabela abaixo, sem os patches,
e revise a saída antes de compartilhá-la.

## 2. Fundamentos e APIs principais

| API | Resultado típico | Cuidado |
| --- | --- | --- |
| `platform.system()` | `Linux`, `Windows`, `Darwin` | Identifica o sistema, não uma capacidade específica |
| `platform.release()` | Versão do sistema ou kernel | Formato varia; não compare como texto para ordenar versões |
| `platform.version()` | Informação adicional de versão | Pode incluir detalhes da compilação do sistema |
| `platform.machine()` | `x86_64`, `AMD64`, `aarch64` | Nomenclatura varia entre ambientes |
| `platform.processor()` | Descrição do processador | Pode retornar uma string vazia |
| `platform.node()` | Nome da máquina | Pode revelar identificação interna |
| `platform.platform()` | Descrição composta | É voltada a pessoas, não a análise automática de campos |
| `platform.uname()` | Estrutura com campos de identificação | Evite publicar o campo `node` sem necessidade |
| `platform.python_version()` | Versão Python como string | Para decisões programáticas, prefira `sys.version_info` |
| `platform.python_implementation()` | `CPython`, `PyPy`, etc. | Não confunda implementação e versão |
| `platform.python_build()` | Identificador e data de build | Pode variar entre distribuições do mesmo Python |
| `platform.architecture()` | Tupla sobre um executável | Não é uma descrição universal do hardware |
| `platform.freedesktop_os_release()` | Dados de identificação de distribuição | Depende da disponibilidade de arquivos `os-release` |

`os.name` agrupa interfaces como POSIX e Windows; `sys.platform` fornece um identificador da plataforma.
Esses valores respondem a perguntas diferentes.

## 3. Operações essenciais

### Relatório mínimo com campos escolhidos

Salve como `platform_resumo.py`:

```python
# arquivo: platform_resumo.py
import platform
from unittest.mock import patch

def resumo():
    return {
        "Sistema": platform.system(),
        "Arquitetura": platform.machine(),
        "Implementação": platform.python_implementation(),
        "Python": platform.python_version(),
    }

with (
    patch.object(platform, "system", return_value="Linux"),
    patch.object(platform, "machine", return_value="x86_64"),
    patch.object(platform, "python_implementation", return_value="CPython"),
    patch.object(platform, "python_version", return_value="3.13.7"),
):
    print("Relatório demonstrativo (dados simulados):")
    for campo, valor in resumo().items():
        print(f"{campo}: {valor}")
```

```bash
python platform_resumo.py
```

![Relatório simulado de Linux, arquitetura x86_64, implementação CPython e Python 3.13.7|700](images/platform/resumo.svg)

O relatório não inclui hostname nem outros campos desnecessários.
Os patches são restaurados ao sair do contexto.

### Tratar campos ausentes

Salve como `platform_campos.py`:

```python
# arquivo: platform_campos.py
import platform
from unittest.mock import patch

def processador_descritivo():
    return platform.processor().strip() or "não informado"

with patch.object(platform, "processor", return_value=""):
    print(f"Processador: {processador_descritivo()}")

with patch.object(platform, "machine", return_value="AMD64"):
    identificador = platform.machine()
    aliases = {"amd64": "x86_64", "x86_64": "x86_64", "arm64": "aarch64", "aarch64": "aarch64"}
    normalizado = aliases.get(identificador.casefold(), "desconhecida")
    print(f"Arquitetura informada: {identificador}")
    print(f"Arquitetura normalizada: {normalizado}")
```

```bash
python platform_campos.py
```

![Processador não informado e normalização do identificador AMD64 para x86_64|700](images/platform/campos.svg)

Esse mapa de aliases atende somente ao cenário didático.
Desconhecer um identificador não significa que o computador seja defeituoso ou incapaz de executar Python.

## 4. Recursos avançados e limitações

### Versão de Python e arquitetura do processo

Para verificar uma versão mínima, compare tuplas com `sys.version_info`, por exemplo `(3, 13)`.
Não compare strings como `"3.9"` e `"3.13"`: a ordem textual não corresponde à ordem numérica.
Uma string também pode conter informações que não cabem em uma conversão ingênua para inteiro.

Para conhecer o tamanho de ponteiro do processo atual, `struct.calcsize("P") * 8` é uma opção.
Isso não determina toda a arquitetura do sistema nem todas as características da CPU.
Um processo de 32 bits pode existir em um sistema de 64 bits.

`platform.architecture()` pode consultar um executável e depender de ferramentas do sistema.
Não a use como prova definitiva de compatibilidade de um pacote binário.
Compatibilidade envolve também ABI, implementação, sistema e formato do pacote.

### Linux, macOS e Windows

No macOS, `platform.system()` normalmente retorna `Darwin`, não `macOS`.
`platform.mac_ver()` fornece detalhes adicionais quando disponíveis.
No Windows, há APIs específicas como `win32_ver()`.
Evite chamá-las assumindo o mesmo significado em todos os sistemas.

`platform.freedesktop_os_release()` lê informações de distribuição conforme o padrão `os-release`.
Pode levantar `OSError` quando esses dados não estão disponíveis.
Use campos como `ID`, `VERSION_ID` e `PRETTY_NAME` com valores padrão quando forem opcionais.
Ela não é uma forma portátil de identificar qualquer sistema operacional.

### Contêineres e limites do diagnóstico

Um contêiner pode compartilhar o kernel do host e possuir uma distribuição diferente no espaço de usuário.
Por isso, versão do kernel e nome da distribuição não são equivalentes.
Informações de plataforma não comprovam disponibilidade de rede, permissões, recursos ou segurança.

Prefira verificar a capacidade necessária: existência de uma API, importação de um recurso ou resultado
da operação real. Identificar `Linux` não garante que um comando específico esteja instalado.

## 5. Projetos independentes

### Verificador de compatibilidade de um editor

**Objetivo:** avaliar regras fictícias e produzir justificativas legíveis.
O cenário é simulado; não representa requisitos do SystemMonitor.

```python
# arquivo: platform_compatibilidade.py
import platform
from unittest.mock import patch

def avaliar(sistema, versao_python):
    motivos = []
    if sistema not in {"Linux", "Windows", "Darwin"}:
        motivos.append("sistema não homologado")
    if versao_python < (3, 11):
        motivos.append("Python anterior a 3.11")
    return motivos

cenarios = [("Linux", (3, 13)), ("Windows", (3, 10)), ("OutroSO", (3, 13))]
print("Compatibilidade do Editor Aurora (simulação):")
for sistema, versao in cenarios:
    with patch.object(platform, "system", return_value=sistema):
        motivos = avaliar(platform.system(), versao)
    estado = "APTO" if not motivos else "REVISAR"
    detalhes = "; ".join(motivos) or "requisitos demonstrativos atendidos"
    print(f"- {sistema}, Python {versao[0]}.{versao[1]}: {estado} - {detalhes}")
```

```bash
python platform_compatibilidade.py
```

![Três cenários simulados de compatibilidade com versões e sistemas aceitos ou pendentes de revisão|700](images/platform/compatibilidade.svg)

**Para adaptar:** obtenha a versão real por `sys.version_info[:2]`, mantenha regras explícitas e teste as combinações.
Não trate esse relatório como substituto de testes de instalação e execução.

### Gerador de metadados para um pacote de suporte

**Objetivo:** montar JSON com uma lista permitida de campos, sem hostname e sem ler variáveis de ambiente.

```python
# arquivo: platform_suporte.py
import json
import platform
from unittest.mock import patch

with (
    patch.object(platform, "system", return_value="Darwin"),
    patch.object(platform, "machine", return_value="arm64"),
    patch.object(platform, "python_implementation", return_value="CPython"),
):
    relatorio = {
        "origem": "cenário fictício",
        "aplicacao": "Biblioteca Digital",
        "sistema": platform.system(),
        "maquina": platform.machine(),
        "python_implementacao": platform.python_implementation(),
    }

print(json.dumps(relatorio, ensure_ascii=False, indent=2))
```

```bash
python platform_suporte.py
```

![Metadados JSON fictícios de uma aplicação, sem hostname nem caminhos privados|700](images/platform/suporte.svg)

**Para adaptar:** peça consentimento para coletar dados e ofereça uma prévia antes de enviá-los.
O exemplo apenas imprime o JSON; não cria arquivo nem envia dados pela rede.

## 6. Boas práticas

- Colete somente os campos necessários para a decisão ou diagnóstico.
- Diferencie dados reais, dados simulados e valores indisponíveis.
- Não analise o texto de `platform.platform()` para extrair campos.
- Não escolha comandos de shell somente a partir do nome do sistema.
- Não trate a versão do kernel como versão da distribuição.
- Considere nomes alternativos de arquitetura e mantenha uma resposta para valores desconhecidos.
- Use detecção de capacidades quando for mais robusta que uma lista de sistemas.
- Revise relatórios antes de publicá-los em issues.

## 7. Testes

Os testes não consultam informações privadas da máquina.
Salve como `platform_testes.py`:

```python
# arquivo: platform_testes.py
import platform
import unittest
from unittest.mock import patch

def identificacao():
    return {
        "sistema": platform.system(),
        "processador": platform.processor().strip() or "não informado",
    }

class TestPlatform(unittest.TestCase):
    def test_campos_simulados(self):
        with (
            patch.object(platform, "system", return_value="Linux"),
            patch.object(platform, "processor", return_value="CPU fictícia"),
        ):
            self.assertEqual(identificacao()["sistema"], "Linux")

    def test_campo_vazio(self):
        with (
            patch.object(platform, "system", return_value="Windows"),
            patch.object(platform, "processor", return_value=""),
        ):
            self.assertEqual(identificacao()["processador"], "não informado")

    def test_versoes_comparadas_numericamente(self):
        self.assertGreater((3, 13), (3, 9))
        self.assertLess("3.13", "3.9")

if __name__ == "__main__":
    unittest.main()
```

```bash
python platform_testes.py -v
```

Mocks verificam o comportamento do código diante dos cenários escolhidos.
Eles não comprovam que a aplicação funciona em um sistema operacional que não foi testado.

## 8. Problemas comuns e referências

| Sintoma | Explicação | Orientação |
| --- | --- | --- |
| Processador vazio | Campo pode não estar disponível | Apresente “não informado” |
| macOS identificado como Darwin | É o identificador retornado pela API | Separe nome técnico e nome de apresentação |
| Hostname apareceu em captura | Uso de `node()`, `uname()` ou relatório amplo | Remova campos desnecessários |
| Versão comparada incorretamente | Comparação textual | Use `sys.version_info` para Python |
| Distribuição Linux ausente | Arquivos `os-release` indisponíveis | Trate `OSError` e não invente uma distribuição |
| `AttributeError` inesperado | Arquivo local chamado `platform.py` | Renomeie seu exemplo sem sobrescrever trabalho alheio |

- [platform](https://docs.python.org/3.13/library/platform.html)
- [sys.version_info](https://docs.python.org/3.13/library/sys.html#sys.version_info)
- [struct.calcsize](https://docs.python.org/3.13/library/struct.html#struct.calcsize)
- [unittest.mock](https://docs.python.org/3.13/library/unittest.mock.html)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
