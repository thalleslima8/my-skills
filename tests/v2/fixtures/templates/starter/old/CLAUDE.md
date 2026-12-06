# CLAUDE.md

> Template genérico. Cole em qualquer projeto novo e preencha os placeholders
> `{preencher}`. Este arquivo não assume nenhuma linguagem ou stack.

## Propósito do projeto

{preencher}

## Convenções de código

> **REGRA OBRIGATÓRIA:** todo código escrito, alterado ou revisado neste
> projeto **DEVE** respeitar os padrões de [`docs/standards/`](docs/standards/README.md).
> A **única** exceção é uma instrução **explícita do usuário** para desviar de
> uma regra.

Arquivos de padrões:

- [`general.md`](docs/standards/general.md) (`GEN`): sempre aplicável.
- [`backend.md`](docs/standards/backend.md) (`BE`),
  [`frontend.md`](docs/standards/frontend.md) (`FE`),
  [`api-rest.md`](docs/standards/api-rest.md) (`API`),
  [`database.md`](docs/standards/database.md) (`DB`): conforme a área tocada.

Como aplicar:

1. **Antes de escrever código**, leia `general.md` e o arquivo de cada área que
   a mudança toca.
2. **Regras DEVE são inegociáveis** sem autorização explícita do usuário.
   Nenhum destes motivos autoriza desvio: o usuário não ter mencionado a
   regra, prazo, código existente que já viola o padrão, exemplo de
   documentação ou de biblioteca, ou "ficar mais simples".
3. **Regras DEVERIA são o padrão.** Desvie só com motivo concreto e diga ao
   usuário qual regra foi desviada e por quê.
4. **Se o pedido do usuário conflitar com uma regra**, não desvie em silêncio:
   aponte o ID da regra (ex.: `API-030`) e o impacto, e só prossiga com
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

## User section

Keep this synthetic rule. Read the token from `${APP_TOKEN}`.
