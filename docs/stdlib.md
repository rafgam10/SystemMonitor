# Guias da biblioteca padrão do Python

Esta coleção documenta nove módulos distribuídos com o Python, com explicações progressivas, exemplos
executáveis, imagens das saídas, boas práticas e testes.
**Não é necessário instalar esses módulos com `pip`.**
Aqui, “nativo” significa pertencente à biblioteca padrão, não necessariamente embutido no interpretador.

Os projetos são fictícios e independentes do SystemMonitor.
Eles não implementam funcionalidades do monitor nem exigem Rich, banco de dados, rede ou serviços externos.

## Escolher um guia

| Módulo | Finalidade | Guia |
| --- | --- | --- |
| `os` | Interagir com o sistema operacional, diretórios e ambiente | [Arquivos, diretórios e ambiente](os.md) |
| `platform` | Consultar informações sobre o sistema e o interpretador | [Identificação e compatibilidade](platform.md) |
| `subprocess` | Executar programas e tratar seus resultados | [Execução segura de processos](subprocess.md) |
| `time` | Controlar intervalos e medir duração | [Intervalos e relógios](time.md) |
| `datetime` | Representar datas, horários, fusos e períodos | [Datas e horários](datetime.md) |
| `json` | Ler e escrever dados estruturados | [Configurações e exportação JSON](json.md) |
| `csv` | Ler e escrever registros tabulares | [Arquivos e relatórios CSV](csv.md) |
| `logging` | Registrar eventos e erros | [Logs da aplicação](logging.md) |
| `argparse` | Interpretar argumentos da linha de comando | [Interfaces de linha de comando](argparse.md) |

Para apresentação avançada no terminal, consulte também o [guia do Rich](rich.md).
O Rich é uma dependência externa; não faz parte da biblioteca padrão.

## Requisitos e execução

**Ambiente de referência:** CPython **3.13.7** no Linux.
As referências apontam para a documentação do Python 3.13; diferenças relevantes de versão e plataforma
são indicadas nos guias. Não presuma que todas as APIs existam em versões antigas ou em todas as plataformas.

Confira o interpretador:

```bash
python --version
```

Cada bloco Python possui um comentário com seu nome de arquivo.
Salve o conteúdo com esse nome e execute o comando indicado.
Os blocos são independentes, exceto quando houver uma orientação explícita sobre arquivos ou argumentos.

**Não salve exemplos como `os.py`, `platform.py`, `json.py`, `csv.py`, `logging.py` ou outro nome de módulo
da biblioteca padrão.** Isso pode fazer o Python importar seu arquivo no lugar da biblioteca.
Os nomes sugeridos nos guias evitam esse conflito.

Os testes demonstrativos usam `unittest`, também incluído no Python.
Eles podem ser salvos e executados separadamente, sem serem adicionados automaticamente à suíte da aplicação.

## Organização dos guias

Cada documento apresenta:

1. Introdução e requisitos.
2. Fundamentos e referência das APIs principais.
3. Operações essenciais com imagens.
4. Recursos avançados e limitações.
5. Projetos fictícios completos e sugestões de adaptação.
6. Boas práticas de segurança e portabilidade.
7. Testes reproduzíveis.
8. Problemas comuns e referências oficiais.

## Imagens e reprodução

As imagens ficam em `docs/images/<modulo>/` e são SVGs gerados das saídas reais dos exemplos.
O texto é preservado, sem adicionar cores que os programas não produzem.
O tema escuro, a moldura e os títulos servem apenas para apresentar a captura.
Não há scripts, fontes remotas ou bibliotecas externas necessárias para visualizar os SVGs.

- Nomes de arquivos e dados de negócio são fictícios.
- Caminhos temporários não são expostos nas saídas ilustradas.
- O guia de `platform` diferencia consultas reais de cenários simulados, evitando publicar dados desta máquina.
- Valores de duração não são garantidos; o guia de `time` utiliza relógios controlados quando indicado.
- O logging usa datas fixas nas demonstrações para permitir capturas reproduzíveis.
- Ajuda e mensagens de erro do `argparse` podem variar conforme versão, idioma e largura do terminal.

Comandos de instalação e testes não recebem imagens quando elas apenas repetiriam o texto.
Cada prévia permanece acompanhada pelo código e por uma descrição textual.

## Segurança dos exemplos

- Escritas e movimentações demonstrativas usam `TemporaryDirectory` e somente arquivos criados pelo próprio exemplo.
- O encerramento desses contextos remove o diretório temporário e seu conteúdo fictício.
- Nenhum exemplo altera permissões de diretórios reais, enumera segredos do ambiente ou usa comandos destrutivos.
- Exemplos de `subprocess` executam o próprio Python, sem shell e com timeout.
- Nenhuma senha, token, credencial ou informação pessoal deve ser colocada em capturas ou logs.
- O comportamento mostrado é didático; validação de esquema, autenticação e regras de produção precisam ser projetadas.

Os guias não modificam as dependências nem o estado de implementação do SystemMonitor.

## Referências

- [Biblioteca padrão do Python 3.13](https://docs.python.org/3.13/library/)
- [Tutorial oficial](https://docs.python.org/3.13/tutorial/)
- [Testes com unittest](https://docs.python.org/3.13/library/unittest.html)
- [Pastas temporárias com tempfile](https://docs.python.org/3.13/library/tempfile.html)

Voltar ao [README](../README.md).
