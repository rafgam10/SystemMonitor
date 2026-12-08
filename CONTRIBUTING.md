# Guia de contribuição

Obrigado pelo interesse em contribuir com o SystemMonitor!

O projeto está em desenvolvimento inicial, com monitoramento, alertas, histórico, relatórios e testes.
Contribuições de documentação, configuração e código são bem-vindas.

## Antes de começar

- Leia o [README](README.md) e verifique o estado atual e as funcionalidades planejadas.
- Pesquise nas [issues existentes](https://github.com/rafgam10/SystemMonitor/issues) para evitar duplicações.
- Para mudanças maiores ou novas funcionalidades, abra uma proposta antes de iniciar a implementação.
- Para vulnerabilidades, siga a [política de segurança](SECURITY.md), sem publicar detalhes em uma issue.

## Relatar um problema ou propor uma melhoria

Use os [formulários de issues](https://github.com/rafgam10/SystemMonitor/issues/new/choose).

Ao relatar um problema, inclua passos para reproduzir, resultado esperado, resultado observado e contexto.
Em problemas da CI, informe também o link da execução e o check que falhou.

Ao propor uma melhoria, explique o problema que pretende resolver, a solução sugerida e possíveis alternativas.
Identifique claramente quando estiver descrevendo uma funcionalidade ainda não implementada.

## Preparar uma alteração

1. Faça um fork, se não tiver permissão de escrita, e clone o repositório correspondente.
2. Crie uma branch com um nome descritivo, por exemplo:

   ```bash
   git switch -c docs/melhorar-documentacao
   ```

3. Faça alterações pequenas e focadas no objetivo da contribuição.
4. Atualize a documentação sempre que a mudança afetar o estado ou a configuração do projeto.
5. Revise o diff e verifique espaços em branco:

   ```bash
   git diff
   git diff --check
   ```

6. Crie um commit com uma mensagem clara e envie a branch ao seu fork ou ao repositório, conforme suas permissões.
7. Abra um pull request para `main` e preencha o modelo disponibilizado.

Alterações exclusivamente na documentação não exigem ambiente virtual ou dependências Python.
Para executar os testes de persistência, utilize um ambiente com as dependências de `requirements.txt`.

## Padrões

- Escreva a documentação em português claro e mantenha os links atualizados.
- Siga as regras de `.editorconfig`, `.markdownlint.json` e `.yamllint.yml`.
- Preserve a licença MIT e os créditos existentes.
- Não inclua credenciais, arquivos `.env`, ambientes virtuais ou arquivos gerados.
- Exemplos de configuração podem usar `.env.example` ou `.env.<nome>.example`, sempre sem segredos reais.
- Ao adicionar uma Action, fixe a referência por SHA completo e registre a versão em um comentário.
- Não descreva recursos planejados como se já estivessem implementados.

Mensagens de commit podem usar prefixos como `docs:`, `ci:`, `chore:`, `fix:` e `feat:`, quando apropriado.
Não há validação automática de mensagens de commit configurada.

## Validação do pull request

A CI verifica:

- **Markdown:** formatação dos documentos.
- **YAML:** sintaxe e estilo dos arquivos de configuração.

Esses checks executam no GitHub e não exigem instalar validadores localmente.
Eles devem passar antes da integração do pull request.

Se alterar a persistência ou as migrações, execute também:

```bash
python -m unittest discover -s tests -v
```

Esses testes usam bancos temporários e ainda não são executados pela CI.
Consulte o [guia do banco](docs/database.md) antes de modificar os modelos.
Novas funcionalidades devem documentar seus requisitos e incluir validações adequadas ao código.

## Dados sensíveis e convivência

Remova informações pessoais, tokens e caminhos privados de logs e capturas.
Futuramente, nomes e argumentos de processos também poderão expor dados sensíveis: revise-os antes de publicar.

Mantenha as discussões respeitosas, objetivas e relacionadas ao projeto.
