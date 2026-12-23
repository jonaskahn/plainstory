<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Skills de análise de negócios para o seu agente de código.<br />
  De anotações brutas a funcionalidades que o seu time consegue construir, combinadas antes com você e guardadas em Markdown puro.
</p>

<p align="center">
  <a href="#por-quê">Por quê</a> ·
  <a href="#quando-usar">Quando</a> ·
  <a href="#onde-roda">Onde</a> ·
  <a href="#como-usar">Como</a> ·
  <a href="#as-quatro-skills">Skills</a> ·
  <a href="docs/install.md">Documentação</a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README_zh-CN.md">简体中文</a> ·
  <a href="README_es.md">Español</a> ·
  <a href="README_hi.md">हिन्दी</a> ·
  <a href="README_pt-BR.md">Português (BR)</a> ·
  <a href="README_ru.md">Русский</a> ·
  <a href="README_ja.md">日本語</a> ·
  <a href="README_de.md">Deutsch</a> ·
  <a href="README_fr.md">Français</a> ·
  <a href="README_ko.md">한국어</a> ·
  <a href="README_vi.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="O jeito de sempre: uma ideia, reuniões e chat, um ticket, quem constrói adivinha, a revisão acha a lacuna, retrabalho, e de novo. Com o Plainstory: anotações, Discover, o objetivo combinado, funcionalidades com critérios, você aceita, tarefas, o gerenciador de tarefas ou Markdown." width="100%" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

A demo foi gravada com o [Specwright](https://github.com/jonaskahn/specwright), o kit maior do qual
o Plainstory foi recortado. O Plainstory mantém a parte de análise de negócios e deixa de fora os
papéis de desenvolvedor e de testador.

## Por quê

- **O que foi combinado se perde.** Fica em reuniões e no chat, e o ticket guarda só um resumo.
  O Plainstory registra cada resposta, decisão e pergunta em aberto em um arquivo.
- **Quem constrói adivinha as lacunas.** Aqui uma funcionalidade tem critérios de aceite, regras com
  exemplos e nenhuma pergunta de negócio em aberto antes de alguém construí-la.
- **Ninguém sabe dizer o que foi aceito.** Você aceita o texto exato. Uma edição posterior aparece
  como mudança, e cada tarefa se liga de volta a um critério.

## Quando usar

- Você tem uma ideia, anotações, documentos, tickets ou mockups e precisa de funcionalidades que um time consiga construir.
- Um produto precisa de uma mudança, e você quer que ela fique escrita, revisada e rastreada, não perdida em uma conversa.
- O seu time trabalha com Jira, GitHub ou GitLab e quer os itens escritos para essa ferramenta.
- Você quer um desenho de um fluxo, de um grupo de funcionalidades ou de um plano, feito a partir do que foi combinado.

Não serve para uma correção de uma linha nem para escrever código: o Plainstory para nas tarefas confirmadas.

## Onde roda

- **No seu agente de código** (Claude Code, Codex, Cursor e os outros que o instalador encontrar),
  como quatro skills com as quais você conversa em linguagem simples.
- **Em uma pasta de projeto** de Markdown puro, ao lado dos seus documentos, nunca dentro de um
  repositório de código. Com o Git, cada etapa vira um commit.
- **Na sua máquina.** O console abre em `http://127.0.0.1:4173`, e nada é enviado para lugar
  nenhum, a menos que você publique em um gerenciador de tarefas.

## Como usar

### Instalação

macOS e Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Com Node, pela CLI de skills:

```sh
npx skills add jonaskahn/plainstory -g
```

Os instaladores não precisam de Python nem de Node, e perguntam para quais agentes instalar. Rode de
novo para atualizar. As skills precisam do Python 3.10 ou superior; o console também precisa do
Node 24, que o `ps-start` se oferece para instalar assim que você aprovar. Versões, branches e plugins:
[docs/install.md](docs/install.md).

### Uma primeira sessão

```text
comece uma especificação para o fluxo de reembolso
```

O `ps-start` cria a pasta do projeto e pergunta que material você tem. Depois o `ps-craft` conversa
com você sobre a ideia: o objetivo, as pessoas envolvidas e as perguntas em aberto, poucas de cada vez,
cada uma com uma resposta sugerida. Você combina o objetivo e, em seguida, a divisão em funcionalidades
e marcos. Cada funcionalidade é escrita, verificada por um revisor independente e aceita por você;
depois vêm as tarefas dela.

### Frases do dia a dia

| Você diz | O que acontece |
| --- | --- |
| `continue` | Retoma de onde o projeto está e segue até você precisar decidir. |
| `importe estes documentos` | Lê o material em lotes e monta um mapa dele. |
| `aceite a FEAT-001` | Aceita o texto exato que você revisou; em seguida as tarefas dela são confirmadas. |
| `altere a FEAT-001: permitir reembolso em até 30 dias` | Edita no lugar, ou propõe uma solicitação de mudança quando ela já está concluída. |
| `desenhe a FEAT-001`, `faça um diagrama do grupo de reembolso` | Desenha uma imagem; você escolhe se guarda e onde. |
| `o que tem no m1` | Mostra as funcionalidades do marco e a situação de cada uma. |
| `abra o console` | Abre o console local: responder perguntas, aceitar, confirmar tarefas. |
| `publique a FEAT-001 no Jira` | Mostra uma simulação e publica depois de um novo sim seu. |
| `sincronize o status com o Jira` | Traz os status de volta, só quando você pede. |

Os comandos `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` e `/ps-continue` fazem a mesma coisa.
Uma questão técnica é explicada em linguagem simples, com uma sugestão de abordagem: se você seguir em
frente, vira uma decisão; se deixar de lado, continua como pergunta em aberto.

## As quatro skills

| Skill | O que ela faz por você |
| --- | --- |
| `ps-start` | Encontra ou cria a pasta do projeto, recebe seus marcos ou sugere um conjunto e encaminha cada pedido para a skill responsável. |
| `ps-craft` | Importa material, roda o Discover, divide o escopo, escreve e revisa funcionalidades, escreve as tarefas delas, registra perguntas, decisões e mudanças e desenha diagramas. |
| `ps-ship` | Publica funcionalidades e tarefas aceitas no Jira, GitHub ou GitLab, só quando você pedir, depois de uma simulação e do seu sim. Traz os status de volta quando solicitado. |
| `ps-view` | Abre o console local: Início, Funcionalidades com uma aba de rastreabilidade, cada funcionalidade e Decisões. |

## A pasta do projeto

```text
refund-portal/
├── project.yaml          # nome, chave, configurações, grupos, marcos
├── INDEX.md              # quadro de trabalho e próximos passos (gerado)
├── inputs/               # o que você forneceu: fontes, recursos, capturas
├── analysis/             # o que foi aprendido: mapa de material, resumos de ideias
├── features/<group>/
│   └── FEAT-001.md       # a funcionalidade e, em ## Tasks, suas tarefas
├── diagrams/             # FEAT-001.flow.svg e sua cópia em PNG para o gerenciador
├── review/FEAT-001/      # pacote de revisão e resumo
├── questions/  decisions/  changes/
└── .metadata/            # registro, logs, dados gerados
```

Cada etapa termina com um commit e, se houver um remoto configurado, com um push.

## Configurações

| Configuração | Padrão | Diga |
| --- | --- | --- |
| Profundidade da revisão | `light`: um revisor crítico | `deixe o processo completo` |
| Fluxo | `auto`: segue até você decidir | `me pergunte antes de cada etapa` |
| Aprovação formal | `optional`: o seu aceite basta | `exija aprovação formal` |
| Histórico da especificação | `shared`: com commit e push | `mantenha a especificação só local` |
| Estilo de diagrama | Field | `me mostre os estilos de desenho` |

## Documentação

[Instalação](docs/install.md) · [Glossário](docs/glossary.md) · [Convenções](docs/conventions.md) ·
[Segurança](docs/security.md) · [Fontes](docs/sources.md) · [Desenvolvimento](docs/develop.md) ·
[Changelog](CHANGELOG.md)

## Licença

MIT. Veja [LICENSE](LICENSE) e [NOTICE](NOTICE).
