# Configuração do repositório no GitHub

Os arquivos deste repositório preparam a documentação, os formulários, a CI e o Dependabot.
As opções abaixo dependem do painel do GitHub e de acesso administrativo: não são ativadas apenas
pela presença desses arquivos.

## 1. Publicar a configuração

- Revise as alterações e publique-as por um commit e um pull request para `main`.
- Depois da integração, confirme a execução do workflow **CI** na aba **Actions**.
- Verifique se os checks **Markdown** e **YAML** concluíram com sucesso.

Os formulários de issues e as configurações do Dependabot precisam estar na branch padrão para uso normal.
Nenhuma publicação de pacote ou release está configurada, pois ainda não há aplicação.

## 2. Apresentação e colaboração

- Confirme `main` como branch padrão.
- Na seção **About**, use a descrição: `Monitoramento de CPU, memória e processos no Linux.`
- Sugestões de tópicos: `linux`, `system-monitor`, `cpu`, `memory` e `processes`.
- Mantenha **Issues** habilitado para utilizar os formulários.
- Confira o modelo ao abrir um novo pull request.

O `README.md`, a licença MIT, o guia de contribuição e a política de segurança já estão nos caminhos
reconhecidos pelo GitHub.

## 3. GitHub Actions

Em **Settings → Actions → General**:

- Habilite a execução de workflows, conforme as regras da conta ou organização.
- Se houver uma lista de Actions permitidas, autorize `actions/checkout` e `DavidAnson/markdownlint-cli2-action`.
- Mantenha as permissões padrão do token restritas à leitura.

O workflow declara `contents: read`, não persiste credenciais no checkout e fixa as Actions por SHA.
Não é necessário fornecer secrets nem autorizar workflows a criar ou aprovar pull requests.

Os jobs usam runners hospedados `ubuntu-24.04`.
O validador Markdown acompanha a Action, e o `yamllint` está disponível na imagem do runner.
Não há instalação de dependências da aplicação nem criação de ambiente virtual no workflow.

## 4. Proteger a branch main

Se disponível para o plano e a visibilidade do repositório, crie um ruleset ou uma regra de proteção para `main`:

- Exija pull requests antes de integrar alterações.
- Exija a resolução de conversas pendentes.
- Exija os checks **Markdown** e **YAML**, após aparecerem na primeira execução da CI.
- Bloqueie force pushes e a exclusão da branch.

Se houver outro revisor disponível, considere exigir pelo menos uma aprovação.
Em um projeto mantido por uma única pessoa, uma aprovação obrigatória sem outro revisor pode bloquear
as próprias contribuições, pois o autor não pode aprovar seu pull request.

Evite filtros por caminhos no workflow enquanto esses checks forem obrigatórios: um check não iniciado
pode deixar o pull request aguardando validação.

## 5. Segurança e atualizações

Nas opções de segurança disponíveis para o repositório:

- Habilite o relato privado de vulnerabilidades, se disponível.
- Confira a opção **Report a vulnerability** na aba **Security** antes de divulgar esse canal como ativo.
- Habilite alertas do Dependabot e atualizações de segurança, quando disponíveis.
- Habilite a detecção de segredos e a proteção contra envio de segredos, quando disponíveis.

O arquivo `.github/dependabot.yml` programa atualizações das GitHub Actions às segundas-feiras,
às **09:00 UTC**. As dependências Python estão em `requirements.txt`; sua atualização pelo Dependabot
ainda não está configurada.

Enquanto o relato privado não estiver habilitado, a política de segurança orienta solicitar um canal
privado sem divulgar os detalhes da vulnerabilidade.

## Checklist administrativo

- [ ] Arquivos publicados na branch padrão `main`.
- [ ] Workflow **CI** executado com os checks **Markdown** e **YAML** aprovados.
- [ ] Descrição, tópicos e recurso de issues revisados.
- [ ] Modelos de issue e pull request conferidos no GitHub.
- [ ] Proteção de `main` configurada de acordo com o fluxo de contribuição.
- [ ] Permissões do GitHub Actions revisadas.
- [ ] Dependabot reconhecido pelo GitHub.
- [ ] Opções de segurança disponíveis revisadas e habilitadas conforme necessário.

Esses itens são verificações a realizar no GitHub, não uma indicação de que as opções administrativas
já foram alteradas.
