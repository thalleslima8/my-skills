# Project agent instructions

This file is the canonical source of generic project instructions for every
agent harness. Harness files such as `CLAUDE.md` import it and add only what
is specific to that harness.

## Propósito do projeto

{preencher}

Include the supported runtimes and the exact commands for build, local tests,
and validation in an isolated environment.

## Delivery and safety

- For product changes, write testable acceptance criteria. A missing or failed
  mandatory criterion blocks delivery. Open critical findings also block.
- Use disposable environments and synthetic test data. Keep production
  credentials, customer data and raw transcripts out of repository artifacts.
- Write new technical artifacts, schemas, code, technical documents, README and
  changelog additions, and commit messages in English. Apply ASD-STE100 where
  applicable. Keep existing Portuguese content and its exact wording. Pull
  request discussion and reports to the maintainer can be in Portuguese.
- Keep human approval and merge outside the agent execution path.

## MUST exceptions

This policy also applies to DEVE rules. An exception to a MUST rule needs all of:

1. explicit, verified human approval by a person with authority;
2. an authorized scope;
3. a justification;
4. a `DA-###` record that cites the rule ID, for traceability.

A `DA-###` record or agent consensus alone is not authorization.

## Convenções de código

> **REGRA OBRIGATÓRIA:** todo código escrito, alterado ou revisado neste
> projeto **DEVE** respeitar os padrões de [`docs/standards/`](docs/standards/README.md).
> A **única** exceção é a que cumpre a política de
> ["MUST exceptions"](#must-exceptions).

Arquivos de padrões:

- [`general.md`](docs/standards/general.md) (`GEN`): sempre aplicável.
- [`backend.md`](docs/standards/backend.md) (`BE`),
  [`frontend.md`](docs/standards/frontend.md) (`FE`),
  [`api-rest.md`](docs/standards/api-rest.md) (`API`),
  [`database.md`](docs/standards/database.md) (`DB`): conforme a área tocada.

Como aplicar:

1. **Antes de escrever código**, leia `general.md` e o arquivo de cada área que
   a mudança toca.
2. **Regras DEVE são inegociáveis** sem uma exceção aprovada conforme
   "MUST exceptions".
   Nenhum destes motivos autoriza desvio: o usuário não ter mencionado a
   regra, prazo, código existente que já viola o padrão, exemplo de
   documentação ou de biblioteca, ou "ficar mais simples".
3. **Regras DEVERIA são o padrão.** Desvie só com motivo concreto e diga ao
   usuário qual regra foi desviada e por quê.
4. **Se o pedido do usuário conflitar com uma regra**, não desvie em silêncio:
   aponte o ID da regra (ex.: `API-030`) e o impacto. Para uma regra DEVE, só
   prossiga com aprovação humana explícita e verificada, de quem tem autoridade,
   com escopo definido e justificativa. Para uma regra DEVERIA, só prossiga com
   confirmação. Ao prosseguir, registre a exceção como `DA-###` no épico
   correspondente, citando o ID da regra e a justificativa.
5. **Código legado fora do padrão:** código novo segue os padrões. Corrija o
   legado só dentro do escopo da tarefa. O restante pode ser listado como
   sugestão, sem ser refatorado por conta própria.
6. **Em reviews**, cite o ID da regra em cada apontamento.
7. **Ao concluir uma tarefa**, verifique o código produzido contra as regras
   das áreas tocadas antes de declará-la pronta.

Convenções específicas da stack (complementam, não substituem os padrões):

{preencher por projeto/stack}

## Task management

Trabalho planejado vive em `docs/epics/`, em três pastas que representam o
estado do épico:

```
docs/epics/
├── backlog/         # planejado, ainda não iniciado
├── in-progress/     # em execução
└── done/            # concluído
```

- Um épico avança movendo o arquivo: `backlog/` → `in-progress/` →
  `done/`.
- Tarefas são checkboxes: `- [ ]` pendente, `- [x]` concluída.
- Todo épico tem o campo `Última revisão: YYYY-MM-DD`, atualizado sempre que
  o arquivo for alterado.
- Decisões são registradas no próprio épico como `DA-###` (numeração
  sequencial), sempre com a justificativa — o porquê, não só o quê.

## Convenções de commit

Conventional Commits (`feat`, `fix`, `chore`, `docs`, `refactor`, `test`, ...),
com mensagens em inglês.

```
<type>(<scope opcional>): <descrição no imperativo, minúscula>
```

## Stack e camadas específicas do projeto

<!-- Se este projeto usa o limaj-framework como base (.NET/Azure
Functions), cole aqui o que o CLAUDE.md do limaj-framework documenta:
a tabela de camadas (Abstractions → Application / Persistence.EFCore /
Web) e a regra de identidade via IUserIdentityGateway (seções
"Architecture: package layering" e "Core patterns to reuse"). Segurança
(ownership/BOLA) e Migrations (dotnet ef database update) NÃO estão
documentadas no limaj-framework — escreva-as aqui, no próprio produto.
Se este projeto usa outra linguagem/stack, descreva a stack real aqui em
vez disso — este arquivo não deve depender do limaj-framework por
padrão. -->

## Framework versions

The legacy Claude Code plugin settings are unchanged. To install opt-in v2
assets, follow [the portable onboarding guide](docs/ai-dev-v2.md). Generated
profiles are read-only and are not an unattended execution service.

## User section

Keep this synthetic rule. Read the token from `${APP_TOKEN}`.
