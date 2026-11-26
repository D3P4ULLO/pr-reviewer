# pr-reviewer

Revisor de pull requests central e reutilizável. Cada projeto seu chama o mesmo workflow, e o Claude comenta em cada PR com base no manual `guidelines/base.md`.

## O que o bot faz

- Comenta inline nas linhas do diff e publica um resumo de topo.
- Etiquetas dos comentários: `🔴 bug` · `🟡 melhoria` · `🔒 segurança` · `🧪 falta teste` · `💭 sugestão`.
- O resumo tem 4 seções: **Descrição × diff**, **Task**, **Solidez** e **Veredito**.
- Nunca aprova nem pede mudanças. Só comenta.
- Ignora PRs em rascunho (draft).

## Antes de usar

Este repositório precisa ser público: o workflow faz checkout deste repo usando o `GITHUB_TOKEN` do projeto chamador, que não consegue ler outro repositório privado.

Troque `SEU-USUARIO` pelo seu usuário do GitHub:

1. Uma vez em `.github/workflows/review.yml` (o default de `reviewer_repo`), ao publicar este repositório central.
2. Uma vez em cada projeto, na cópia do template `templates/pr-review.yml` (veja abaixo).

## Plugar um repo novo

1. Copie `templates/pr-review.yml` para `.github/workflows/pr-review.yml` no projeto e troque `SEU-USUARIO` pelo seu usuário.
2. Instale a Claude GitHub App no repo: <https://github.com/apps/claude>.
3. Cadastre um secret no repo (veja "Autenticação"): em *Settings > Secrets and variables > Actions > New repository secret*.
4. Abra um PR. A revisão aparece em alguns minutos.

### Por que o template pede essas permissões

Um workflow chamado só consegue manter ou reduzir as permissões de quem o chama, então o template precisa declará-las:

- `contents: read`: ler o código do PR.
- `pull-requests: write`: publicar os comentários e o resumo.
- `id-token: write`: a Claude GitHub App usa OIDC para obter o token de escrita.

## Autenticação

Escolha uma das duas opções e cadastre como secret **em cada repo**. Contas pessoais do GitHub não têm secrets compartilhados entre repositórios.

- **Assinatura Claude Pro/Max** (recomendado): rode `claude setup-token` no terminal, copie o token gerado e salve como secret `CLAUDE_CODE_OAUTH_TOKEN`.
- **API paga por uso**: crie uma chave no console da Anthropic e salve como secret `ANTHROPIC_API_KEY`.

Use a sua conta pessoal, não a de um trabalho. Nunca commite o token.

## Regras por projeto

Opcional. Crie `.github/pr-review-guidelines.md` no projeto com regras que valem só ali. O bot lê esse arquivo da branch base do PR (não da branch do PR, para que um PR não consiga alterar as próprias regras) junto com o manual base. Vale o mesmo para o `CLAUDE.md`. Exemplo:

```markdown
# Regras deste projeto

- Toda rota nova precisa de teste de integração.
- Não usar `any` em TypeScript.
- Mensagens de commit seguem Conventional Commits.
- Ignore arquivos em `generated/`.
```

## Forks

PRs vindos de forks não recebem secrets, então o bot não conseguiria rodar. O `if` do template compara `head.repo.full_name` com `github.repository` e pula esses PRs em vez de falhar. PRs do Dependabot também não recebem os secrets do Actions, então o `if` também pula `github.actor == 'dependabot[bot]'`.

## Segurança

- O conteúdo do PR é tratado como não-confiável e as regras do projeto vêm da branch base, não do PR.
- Nenhum checkout guarda credenciais (`persist-credentials: false`) e o bot só pode usar `gh pr comment --body`, sem `-F`/`--body-file`.
- Risco residual: a ferramenta `Bash(gh pr comment:*)` é liberada por prefixo, então impedir `-F`/`--body-file` depende do modelo seguir as instruções do prompt. Um PR malicioso poderia tentar induzi-lo a publicar um arquivo legível. Por isso o workflow não deixa credenciais no disco. Mantenha o secret com o menor escopo possível e revise PRs de desconhecidos.

## Trocar o modelo

No template, descomente o bloco `with` do job:

```yaml
    with:
      model: claude-opus-5-5
```

Também existem `max_turns` (padrão 30) e `reviewer_repo`.

## Atualizando a action

O `anthropics/claude-code-action` em `review.yml` está fixado por SHA (não por tag), por segurança. A atualização é manual: pegue o SHA do commit da nova versão, troque no arquivo e rode `python -m pytest`.

## Testes

```
pip install -r requirements-dev.txt
python -m pytest
```
