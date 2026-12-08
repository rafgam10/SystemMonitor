# Guia completo de subprocess

O módulo **`subprocess`** executa programas externos e permite controlar argumentos, entrada, saída,
erros e encerramento. Faz parte da biblioteca padrão.

**Referência:** Python 3.13. Os exemplos executam o próprio interpretador Python, não comandos de shell,
e não dependem de rede, ferramentas extras ou funcionalidades do SystemMonitor.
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

Use `subprocess` quando for necessário chamar outro programa.
Se houver uma API Python adequada, ela pode evitar custo de processos e diferenças de ambiente.

```bash
python -c "import subprocess; print('subprocess disponível')"
```

`sys.executable` aponta para o interpretador em uso.
Os exemplos utilizam esse caminho em vez de presumir que `python`, `python3` ou um utilitário específico esteja no PATH.
O código passado com `-c` é fixo e controlado pela demonstração.

Não execute código ou comandos copiados de fontes desconhecidas.
Um timeout não transforma um programa não confiável em um programa seguro.

## 2. Fundamentos e APIs principais

| Recurso | Finalidade |
| --- | --- |
| `subprocess.run(...)` | Executa, aguarda e devolve um `CompletedProcess` |
| `CompletedProcess.returncode` | Código de saída; zero normalmente representa sucesso |
| `CompletedProcess.stdout` e `.stderr` | Saídas capturadas quando a captura foi habilitada |
| `check=True` | Levanta `CalledProcessError` se o código for diferente de zero |
| `capture_output=True` | Captura stdout e stderr separadamente |
| `text=True` | Decodifica as saídas como texto e codifica a entrada de texto |
| `encoding="utf-8"` | Define a codificação; deve combinar com a usada pelo programa chamado |
| `input=...` | Envia dados para a entrada padrão |
| `timeout=...` | Limita o tempo de espera |
| `cwd=...` | Define o diretório de trabalho do processo filho |
| `env=...` | Define o ambiente completo do filho, não apenas um complemento |
| `subprocess.Popen(...)` | Controle de ciclo de vida e comunicação de nível mais baixo |
| `Popen.communicate(...)` | Envia entrada e drena as saídas, evitando padrões comuns de bloqueio |
| `subprocess.DEVNULL` | Descarta uma saída ou fornece entrada vazia |
| `stderr=subprocess.STDOUT` | Mescla stderr em stdout, perdendo a separação entre os fluxos |

Para a maioria dos scripts, comece com `run()`.
`Popen` é apropriado quando o programa precisa controlar um processo ao longo do tempo.

## 3. Operações essenciais

### Argumentos separados e saídas capturadas

```python
# arquivo: subprocess_saida.py
import subprocess
import sys

resultado = subprocess.run(
    [sys.executable, "-X", "utf8", "-c", "print('Catálogo preparado')"],
    capture_output=True,
    text=True,
    encoding="utf-8",
    check=True,
    timeout=5,
)
print(f"Código: {resultado.returncode}")
print(f"stdout: {resultado.stdout.strip()}")
print(f"stderr vazio: {resultado.stderr == ''}")
```

```bash
python subprocess_saida.py
```

![Processo concluído com código zero, catálogo no stdout e stderr vazio](images/subprocess/saida.svg)

Cada item da lista representa um argumento. Não coloque aspas adicionais ao redor de nomes que contêm espaços.
O shell não participa da execução; caracteres como `;` não viram comandos por conta própria.

### Tratar uma falha esperada

```python
# arquivo: subprocess_falha.py
import subprocess
import sys

codigo = "import sys; print('Entrada inválida', file=sys.stderr); sys.exit(2)"
try:
    subprocess.run(
        [sys.executable, "-X", "utf8", "-c", codigo],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=5,
    )
except subprocess.CalledProcessError as erro:
    print(f"Falha tratada: código {erro.returncode}")
    print(f"Diagnóstico: {erro.stderr.strip()}")
```

```bash
python subprocess_falha.py
```

![Código de saída dois tratado e mensagem Entrada inválida obtida do stderr](images/subprocess/falha.svg)

`CalledProcessError` significa que o programa executou e reportou falha.
`FileNotFoundError` indica que não foi possível localizar o executável.
`TimeoutExpired` representa um limite de espera excedido.

## 4. Recursos avançados e limitações

### Timeout e encerramento com Popen

`run(..., timeout=...)` encerra e aguarda o filho quando ocorre timeout.
O tempo de criação do processo nem sempre pode ser interrompido imediatamente.
O limite não deve ser tratado como uma garantia de duração total exata.

Com `Popen.communicate(timeout=...)`, o encerramento precisa ser explícito:

```python
# arquivo: subprocess_timeout.py
import subprocess
import sys

with subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(10)"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    encoding="utf-8",
) as processo:
    try:
        processo.communicate(timeout=0.1)
    except subprocess.TimeoutExpired:
        processo.kill()
        processo.communicate()
        print("Limite de espera excedido.")
        print("Processo filho encerrado e aguardado.")
```

```bash
python subprocess_timeout.py
```

![Timeout tratado com encerramento e espera explícitos pelo processo filho](images/subprocess/timeout.svg)

Encerrar um processo não garante encerrar todos os descendentes que ele tenha criado.
Controle de grupos de processos exige tratamento específico para a plataforma.

### Fluxos, memória e concorrência

- `capture_output=True` mantém a saída em memória; não é apropriado para saída ilimitada.
- `communicate()` drena pipes, mas também pode acumular muito conteúdo.
- Evite `wait()` enquanto stdout e stderr são pipes que podem encher.
- Para saídas grandes, considere arquivos ou leitura concorrente bem projetada.
- `flush` no programa filho e buffering podem afetar quando uma linha se torna visível.
- `text=True` sem `encoding` explícito pode usar uma codificação dependente do ambiente.
- Não combine `capture_output=True` com parâmetros explícitos de stdout ou stderr.

### Ambiente e shell

`env` substitui o ambiente do filho. Para preservar o ambiente atual, construa um dicionário a partir
de `os.environ` e altere apenas os campos desejados; não imprima esse dicionário.
Não passe credenciais como argumentos quando elas puderem aparecer em listas de processos ou logs.

`shell=False` é o padrão.
Uma lista sem shell reduz riscos de interpretação, mas não impede que o próprio programa interprete opções perigosas.
Valide argumentos e utilize `--` para encerrar opções somente quando o programa de destino oferecer esse recurso.
No Windows, arquivos `.bat` e `.cmd` possuem particularidades de shell; os exemplos usam um executável Python.

## 5. Projetos independentes

### Executor de verificações de um pacote

**Objetivo:** registrar sucesso e falha de verificações fictícias.
Nenhuma ferramenta real de lint ou implantação é chamada.

```python
# arquivo: subprocess_verificacoes.py
import subprocess
import sys

verificacoes = [
    ("Estrutura", "print('arquivos obrigatórios presentes')"),
    ("Dados", "import sys; print('registro fictício inválido'); sys.exit(1)"),
]
houve_falha = False
print("Verificações demonstrativas:")
for nome, codigo in verificacoes:
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", codigo],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=5,
        check=False,
    )
    estado = "OK" if resultado.returncode == 0 else "FALHOU"
    houve_falha = houve_falha or resultado.returncode != 0
    print(f"- {nome}: {estado} | {resultado.stdout.strip()}")
print(f"Publicação autorizada: {not houve_falha}")
```

```bash
python subprocess_verificacoes.py
```

![Duas verificações fictícias, uma aprovada e outra com falha que impede a publicação](images/subprocess/verificacoes.svg)

**Para adaptar:** use executáveis confiáveis, trate indisponibilidade e timeout.
Um executor real de CI deve retornar código diferente de zero quando houver falha.
Esta demonstração apenas imprime o resultado e termina normalmente.

### Conversor de títulos com entrada padrão

**Objetivo:** enviar um documento JSON para outro processo e receber JSON como resultado.

```python
# arquivo: subprocess_conversor.py
import json
import subprocess
import sys

codigo = (
    "import json, sys; "
    "dados = json.load(sys.stdin); "
    "json.dump({'titulo': dados['titulo'].upper()}, sys.stdout, ensure_ascii=False)"
)
resultado = subprocess.run(
    [sys.executable, "-X", "utf8", "-c", codigo],
    input=json.dumps({"titulo": "Clube de leitura"}, ensure_ascii=False),
    capture_output=True,
    text=True,
    encoding="utf-8",
    timeout=5,
    check=True,
)
convertido = json.loads(resultado.stdout)
print(f"Título recebido: {convertido['titulo']}")
print("Transporte: JSON via stdin e stdout, sem shell.")
```

```bash
python subprocess_conversor.py
```

![Título convertido para maiúsculas e indicação de transporte JSON sem shell](images/subprocess/conversor.svg)

**Para adaptar:** valide os documentos de entrada e saída.
Mantenha mensagens humanas no stderr do filho para não corromper o JSON de stdout.
Não transforme conteúdo recebido em código Python.

## 6. Boas práticas

- Prefira uma lista de argumentos e `shell=False`.
- Use caminhos de executáveis confiáveis; não dependa de um PATH controlado por terceiros.
- Defina timeout e política para falhas.
- Limite volume de saída e tamanho de entrada.
- Não registre comandos completos que possam conter segredos.
- Não use `eval()` para interpretar a saída; prefira formatos estruturados como JSON.
- Diferencie falha de execução, código não zero e erro de decodificação.
- Para processos assíncronos em aplicações maiores, avalie `asyncio.create_subprocess_exec()`.

## 7. Testes

Salve como `subprocess_testes.py`:

```python
# arquivo: subprocess_testes.py
import subprocess
import sys
import unittest

class TestSubprocess(unittest.TestCase):
    def test_saida_de_sucesso(self):
        resultado = subprocess.run(
            [sys.executable, "-c", "print('ok')"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        self.assertEqual(resultado.stdout, "ok\n")
        self.assertEqual(resultado.returncode, 0)

    def test_falha_preserva_codigo(self):
        with self.assertRaises(subprocess.CalledProcessError) as contexto:
            subprocess.run(
                [sys.executable, "-c", "raise SystemExit(3)"],
                check=True, capture_output=True, timeout=5,
            )
        self.assertEqual(contexto.exception.returncode, 3)

    def test_argumento_nao_e_codigo(self):
        entrada = "texto; nada deve ser executado"
        resultado = subprocess.run(
            [sys.executable, "-c", "import sys; print(sys.argv[1])", entrada],
            capture_output=True, text=True, check=True, timeout=5,
        )
        self.assertEqual(resultado.stdout.strip(), entrada)

if __name__ == "__main__":
    unittest.main()
```

```bash
python subprocess_testes.py -v
```

Esses testes usam processos reais e curtos, sem comandos de shell.
Mocks podem testar cenários difíceis, mas não substituem toda a integração com o executável esperado.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| `FileNotFoundError` | Executável ausente ou caminho errado | Confira a origem do executável |
| `CalledProcessError` | Código de saída diferente de zero | Analise o código e as saídas permitidas |
| `TimeoutExpired` | Programa não terminou no limite | Encerre corretamente e revise a operação |
| `UnicodeDecodeError` | Codificação incompatível | Combine a codificação dos dois processos |
| Programa aparentemente travado | Pipes cheios ou buffering | Use comunicação adequada e limites |
| Argumentos quebrados em espaços | Montagem de uma string de comando | Use uma lista sem aspas extras |

- [subprocess](https://docs.python.org/3.13/library/subprocess.html)
- [Considerações de segurança](https://docs.python.org/3.13/library/subprocess.html#security-considerations)
- [Popen.communicate](https://docs.python.org/3.13/library/subprocess.html#subprocess.Popen.communicate)
- [Processos com asyncio](https://docs.python.org/3.13/library/asyncio-subprocess.html)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
