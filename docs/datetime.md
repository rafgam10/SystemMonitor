# Guia completo de datetime

O módulo **`datetime`** representa datas, horários, instantes e diferenças de tempo.
Ele faz parte da biblioteca padrão e não precisa ser instalado.
Este guia enfatiza formatos explícitos, UTC e a diferença entre horários com e sem fuso.

**Referência:** Python 3.13. Todos os cenários usam dados fictícios e datas fixas, sem relação com o SystemMonitor.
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
python -c "from datetime import datetime; print('datetime disponível')"
```

Para obter o instante atual em UTC, utilize `datetime.now(timezone.utc)` depois de importar `timezone`.
Os exemplos não usam o relógio atual para que as saídas sejam reproduzíveis.

Não salve o arquivo como `datetime.py`: esse nome pode ocultar a biblioteca.
Para medir duração de processamento, prefira [time.perf_counter()](time.md), não a diferença entre dois
horários sujeitos a ajustes do sistema.

## 2. Fundamentos e APIs principais

| Tipo ou API | Finalidade |
| --- | --- |
| `date` | Data de calendário, sem horário |
| `time` | Horário do dia; não é o módulo `time` |
| `datetime` | Data e horário combinados |
| `timedelta` | Diferença expressa em dias, segundos e microssegundos |
| `timezone` | Fuso com deslocamento fixo |
| `timezone.utc` | UTC com deslocamento zero |
| `datetime.now(tz)` | Instante atual no fuso informado |
| `datetime.fromtimestamp(valor, tz)` | Converte timestamp em data e horário |
| `datetime.fromisoformat(texto)` | Interpreta formatos ISO aceitos pela versão do Python |
| `datetime.strptime(texto, formato)` | Interpreta um formato declarado |
| `.strftime(formato)` | Formata para apresentação |
| `.isoformat()` | Produz representação ISO |
| `.astimezone(tz)` | Converte o mesmo instante para outro fuso |
| `.replace(...)` | Substitui campos; não realiza uma conversão de fuso |
| `.timestamp()` | Retorna segundos desde a época para o instante representado |
| `timedelta.total_seconds()` | Retorna a duração total em segundos |

Um `datetime` é chamado de **aware** quando possui informação de fuso utilizável.
Sem ela, é **naive**: o objeto não informa se representa UTC, horário local ou outra convenção.
Não use datas naive para trocar instantes entre sistemas sem um contrato explícito.

## 3. Operações essenciais

### Construção, interpretação e apresentação

```python
# arquivo: datetime_formatos.py
from datetime import date, datetime, timezone

data = date(2026, 11, 29)
reuniao = datetime.strptime("29/11/2026 14:30", "%d/%m/%Y %H:%M")
instante = datetime.fromisoformat("2026-11-29T17:30:00+00:00")

print(f"Data: {data.isoformat()}")
print("Apresentação:", reuniao.strftime("%d/%m/%Y às %H:%M"))
print(f"Horário interpretado sem fuso: {reuniao.tzinfo is None}")
print(f"Instante UTC: {instante.astimezone(timezone.utc).isoformat()}")
```

```bash
python datetime_formatos.py
```

![Data ISO, apresentação em português, identificação de horário sem fuso e instante UTC](images/datetime/formatos.svg)

`strptime()` levanta `ValueError` para datas impossíveis ou formatos incompatíveis.
Validar o formato não determina qual era o fuso desejado pelo usuário.
`fromisoformat()` não é um validador universal de qualquer variação da norma ISO 8601.

### Converter o mesmo instante

```python
# arquivo: datetime_fusos.py
from datetime import datetime, timedelta, timezone

utc = datetime(2026, 11, 29, 18, 0, tzinfo=timezone.utc)
deslocamento = timezone(timedelta(hours=-3))
local = utc.astimezone(deslocamento)

print(f"UTC: {utc.isoformat()}")
print(f"Deslocamento fixo -03:00: {local.isoformat()}")
print(f"Mesmo instante: {utc == local}")
print("Um deslocamento fixo não representa regras históricas de uma região.")
```

```bash
python datetime_fusos.py
```

![Instante apresentado em UTC e em deslocamento fixo de menos três horas, mantendo igualdade](images/datetime/fusos.svg)

Não use `utc.replace(tzinfo=deslocamento)` para fazer essa conversão.
Isso apenas atribuiria outra interpretação aos mesmos números de hora.

## 4. Recursos avançados e limitações

### Fusos regionais com zoneinfo

O módulo padrão `zoneinfo` representa zonas IANA, como `America/Sao_Paulo`.
Sua classe `ZoneInfo` utiliza dados de fuso do sistema ou do pacote separado `tzdata`, quando disponível.
O módulo pertence à biblioteca padrão, mas a base de dados precisa existir no ambiente.

Criar `ZoneInfo("America/Sao_Paulo")` pode levantar `ZoneInfoNotFoundError`.
Os exemplos executáveis deste guia usam UTC ou deslocamentos fixos para não exigir essa base.
Em produção, não substitua uma zona regional por um deslocamento fixo quando regras sazonais ou históricas importarem.

Na transição de horário de verão, alguns horários podem ser ambíguos ou inexistentes.
O atributo `fold` ajuda a distinguir ocorrências repetidas, mas não resolve sozinho toda validação de entrada.
Ao medir duração física através de uma transição, converta os instantes para UTC antes de subtrair.

### Duração e calendário

`timedelta(days=30)` representa trinta dias; não significa “um mês”.
Meses e anos têm comprimentos diferentes.
Para regras mensais, defina o tratamento de dias como 29, 30 e 31; `calendar.monthrange()` pode auxiliar.

A propriedade `.seconds` de `timedelta` é apenas o componente de segundos dentro do dia.
Para a duração inteira, use `.total_seconds()`.
Valores negativos podem ser normalizados de uma forma pouco intuitiva.

### Timestamps e precisão

Timestamps numéricos normalmente usam segundos, mas algumas APIs trabalham com milissegundos.
Documente a unidade para não multiplicar ou dividir incorretamente.
`datetime` tem precisão de microssegundos; não preserva automaticamente nanossegundos de outra fonte.
O modelo não representa segundos intercalares como um segundo de valor 60.

`datetime.utcnow()` é desaconselhado e está depreciado desde Python 3.12, pois produz um objeto naive.
Prefira `datetime.now(timezone.utc)`.

## 5. Projetos independentes

### Agenda de um clube de leitura

**Objetivo:** organizar dois encontros fictícios, com duração e exibição em um deslocamento escolhido.

```python
# arquivo: datetime_agenda.py
from datetime import datetime, timedelta, timezone

fuso = timezone(timedelta(hours=-3))
encontros = [
    ("Discussão do livro", datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc), 90),
    ("Escolha da próxima leitura", datetime(2026, 12, 12, 18, 0, tzinfo=timezone.utc), 45),
]
print("Agenda fictícia | deslocamento fixo -03:00")
for titulo, inicio, minutos in sorted(encontros, key=lambda item: item[1]):
    fim = inicio + timedelta(minutes=minutos)
    inicio_local = inicio.astimezone(fuso)
    fim_local = fim.astimezone(fuso)
    print(f"- {inicio_local:%d/%m/%Y %H:%M} a {fim_local:%H:%M} | {titulo}")
```

```bash
python datetime_agenda.py
```

![Agenda de dois encontros de um clube de leitura com horários de início e término](images/datetime/agenda.svg)

**Para adaptar:** solicite a zona do participante, mantenha UTC para os instantes e valide conflitos.
Uma reunião recorrente às 15h locais pode exigir regras diferentes de adicionar sete dias em UTC.

### Controle de vencimentos de uma biblioteca

**Objetivo:** classificar devoluções por data, sem precisar de horários ou fusos.
O “hoje” da demonstração é fixado.

```python
# arquivo: datetime_vencimentos.py
from datetime import date

hoje = date(2026, 11, 29)
emprestimos = [
    ("Livro A", date(2026, 11, 27)),
    ("Livro B", date(2026, 11, 29)),
    ("Livro C", date(2026, 12, 2)),
]
print(f"Referência fictícia: {hoje:%d/%m/%Y}")
for titulo, vencimento in emprestimos:
    dias = (vencimento - hoje).days
    if dias < 0:
        estado = f"atrasado há {-dias} dias"
    elif dias == 0:
        estado = "vence hoje"
    else:
        estado = f"vence em {dias} dias"
    print(f"- {titulo}: {estado}")
```

```bash
python datetime_vencimentos.py
```

![Três livros classificados como atrasado, vencendo hoje e vencendo em três dias](images/datetime/vencimentos.svg)

**Para adaptar:** defina feriados, dias úteis e o significado de “hoje” para a organização.
`date` é apropriado quando a regra é de calendário, não de um instante exato.

### Registro interoperável de um evento

**Objetivo:** exportar um instante com offset explícito e recuperá-lo sem perder o significado.

```python
# arquivo: datetime_evento.py
import json
from datetime import datetime, timezone

instante = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
documento = json.dumps({"evento": "inscricao", "ocorrido_em": instante.isoformat()})
recebido = json.loads(documento)
restaurado = datetime.fromisoformat(recebido["ocorrido_em"])

print(documento)
print(f"Instante preservado: {restaurado == instante}")
print(f"Fuso presente: {restaurado.utcoffset() is not None}")
```

```bash
python datetime_evento.py
```

![Evento JSON com horário UTC explícito e confirmação de preservação do instante e do fuso](images/datetime/evento.svg)

**Para adaptar:** documente os formatos aceitos, rejeite horários sem offset quando ele for obrigatório e
não presuma que todos os consumidores entendam as mesmas extensões de formato.

## 6. Boas práticas

- Utilize UTC para instantes compartilhados e converta apenas para apresentação quando adequado.
- Prefira `date` para regras que só precisam de dia de calendário.
- Não misture naive e aware sem normalização explícita.
- Não atribua um fuso por `replace()` quando a intenção é converter um instante.
- Guarde a zona regional separadamente quando ela fizer parte da regra de negócio.
- Valide datas de entrada e trate `ValueError`.
- Não use duração de relógio civil para benchmarks.
- Documente unidades, precisão e política para horários ambíguos.

## 7. Testes

Salve como `datetime_testes.py`:

```python
# arquivo: datetime_testes.py
import unittest
from datetime import date, datetime, timedelta, timezone

class TestDatetime(unittest.TestCase):
    def test_conversao_preserva_instante(self):
        instante = datetime(2026, 11, 29, 18, tzinfo=timezone.utc)
        convertido = instante.astimezone(timezone(timedelta(hours=-3)))
        self.assertEqual(convertido.hour, 15)
        self.assertEqual(instante, convertido)

    def test_data_impossivel(self):
        with self.assertRaises(ValueError):
            date(2025, 2, 29)

    def test_duracao_total(self):
        duracao = timedelta(days=1, seconds=30)
        self.assertEqual(duracao.seconds, 30)
        self.assertEqual(duracao.total_seconds(), 86430)

    def test_iso_com_offset(self):
        instante = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(datetime.fromisoformat(instante.isoformat()), instante)

if __name__ == "__main__":
    unittest.main()
```

```bash
python datetime_testes.py -v
```

Use instantes fixos ou injete a função que fornece o “agora”.
Isso evita testes que falham na mudança do dia ou no computador de outra pessoa.

## 8. Problemas comuns e referências

| Problema | Causa provável | Orientação |
| --- | --- | --- |
| `TypeError` ao comparar horários | Objetos naive e aware misturados | Defina e aplique uma convenção de fuso |
| Horário mudou incorretamente | Uso de `replace(tzinfo=...)` como conversão | Use `astimezone()` para preservar o instante |
| Resultado perdeu dias | Uso de `.seconds` | Use `.total_seconds()` |
| Vencimento mensal incorreto | Mês tratado como trinta dias | Modele a regra de calendário |
| `ZoneInfoNotFoundError` | Base IANA ausente | Prepare dados de fuso no ambiente |
| Teste depende da data atual | Uso direto de `now()` ou `today()` | Injete o relógio ou use uma referência fixa |

- [datetime](https://docs.python.org/3.13/library/datetime.html)
- [zoneinfo](https://docs.python.org/3.13/library/zoneinfo.html)
- [calendar](https://docs.python.org/3.13/library/calendar.html)
- [time](time.md)
- [json](json.md)

Voltar ao [índice da biblioteca padrão](stdlib.md) ou ao [README](../README.md).
