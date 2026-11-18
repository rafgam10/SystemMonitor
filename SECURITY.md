# Política de segurança

## Estado e versões

O SystemMonitor está na preparação inicial do repositório, sem aplicação executável ou versões publicadas.
Ainda não existe uma matriz de versões suportadas.

Relatos sobre riscos nas configurações, nos workflows e na documentação também são relevantes.
Esta política deverá ser atualizada quando houver versões da aplicação.

## Como relatar uma vulnerabilidade

**Não publique detalhes de vulnerabilidades em issues ou pull requests públicos.**

1. Acesse a aba **Security** do repositório.
2. Se a opção **Report a vulnerability** estiver disponível, utilize o
   [formulário de relato privado](https://github.com/rafgam10/SystemMonitor/security/advisories/new).
3. Se essa opção não estiver habilitada, abra uma issue solicitando um canal privado de contato,
   **sem incluir a vulnerabilidade, sua reprodução ou qualquer informação sensível**.
   Aguarde a indicação de um canal pelo mantenedor antes de compartilhar os detalhes.

O relato privado depende de uma opção administrativa do GitHub e não é habilitado apenas por este arquivo.

## Informações úteis no relato privado

- Arquivo, workflow, commit ou versão afetada.
- Descrição do problema e possível impacto.
- Passos mínimos para reproduzir de forma segura.
- Evidências sem credenciais ou dados pessoais.
- Sugestão de mitigação, se houver.

Evite testar contra sistemas de terceiros ou divulgar o problema antes de coordenar a correção com o mantenedor.
Não há prazo fixo de resposta ou correção estabelecido neste estágio.

## Credenciais e dados do sistema

- Nunca publique tokens, chaves privadas ou arquivos `.env`.
- Use apenas valores fictícios em exemplos.
- Revise logs, capturas e informações de processos antes de compartilhá-los.
- Se uma credencial for exposta, revogue-a ou faça sua rotação imediatamente.

O `.gitignore` não remove segredos que já foram versionados.
A limpeza do histórico, quando necessária, deve ser coordenada com o mantenedor após a revogação da credencial.
