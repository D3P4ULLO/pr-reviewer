# Revisor central de PRs — Design

**Status:** aprovado em 2026-11-26
**Referência estudada:** bot da Orla (`sistema-orla/.github/workflows/pr-review.yml` + `.github/pr-review-guidelines.md`)

## Intenção e porquê

Um único bot que revisa os PRs de todos os repositórios pessoais do Matheus, para melhorar a qualidade dos PRs antes do merge. As regras moram em um lugar só (este repo); cada projeto pode somar regras próprias.

## Objetivos

O bot deve apontar, em cada PR:

1. **Bugs** no código alterado.
2. **Melhorias de código.**
3. **Melhorias na task** — a descrição do PR é tratada como a task: o que ficou vago ou faltando, com sugestão de texto melhor.
4. **Descrição × diff** — se a descrição bate com o que foi feito (feito-e-não-descrito e descrito-e-não-feito).
5. **Solidez do diff** — tamanho, escopo misturado, testes.

Acréscimos propostos pelo Claude e aceitos:

- Etiquetas por comentário: 🔴 bug · 🟡 melhoria · 🔒 segurança · 🧪 falta teste · 💭 sugestão.
- Pouco ruído: só o que tiver confiança real; no máximo ~10 comentários inline.
- Aviso de teste faltando quando um comportamento mudou sem teste.
- Segurança básica: segredo no código, input sem validação, rota sem checagem de permissão.

## Não-objetivos

- Notificação no Slack (pode vir depois).
- Aprovar o PR (`APPROVE`) ou pedir mudanças (`REQUEST_CHANGES`). O bot só comenta.
- Revisar código fora do diff do PR.

## Anti-objetivos

- Bot barulhento, com muitos comentários genéricos, que acaba ignorado.
- Bot que executa instruções escritas no PR (descrição, código, comentários). Conteúdo do PR é não-confiável.

## Restrições

- O repo central é **público**: guarda só prompts, nenhum segredo.
- O bot só pode ler o PR e comentar. Ferramentas travadas por `--allowedTools`, como na Orla.
- Autenticação aceita as duas opções e usa a que estiver configurada no repo chamador:
  - `CLAUDE_CODE_OAUTH_TOKEN`: token da assinatura Claude pessoal, gerado com `claude setup-token`;
  - `ANTHROPIC_API_KEY`: chave da API.
- Conta pessoal do GitHub não tem segredo compartilhado entre repos: o segredo é cadastrado em cada repo.
- PRs em rascunho não são revisados; se um novo push chega, a revisão em andamento é cancelada.

## Abordagens consideradas

| Abordagem | Troca | Decisão |
|---|---|---|
| **Revisor central** (workflow reutilizável + guidelines base em um repo) | Um ajuste vale para todos os repos; exige um repo a mais | **Escolhida** |
| Cópia por repo (modelo da Orla) | Mais simples para um repo; cada ajuste repetido em todos | Descartada |
| Script próprio chamando a API | Controle total; muito mais código para manter | Descartada |

## Estrutura

```
pr-reviewer/
├── .github/workflows/review.yml  ← workflow reutilizável (workflow_call)
├── guidelines/base.md            ← manual do revisor padrão
├── templates/pr-review.yml       ← o que cada projeto copia (~10 linhas)
└── README.md                     ← como plugar um repo novo

projeto/
├── .github/workflows/pr-review.yml   ← chama o central
└── .github/pr-review-guidelines.md   ← opcional, regras do projeto
```

## Formato da saída

- Comentários inline (`arquivo:linha`) com etiqueta.
- Um comentário de topo com:
  - **Descrição × diff**
  - **Task** (texto sugerido)
  - **Solidez**
  - **Veredito**: "pode seguir" ou "olhe os 🔴 antes".

## Decisões deixadas para quem implementar

- Texto exato do prompt e do `guidelines/base.md`, respeitando os objetivos acima.
- Modelo padrão (o mais capaz disponível), configurável por input.
- Limite de turnos e timeout do job.
