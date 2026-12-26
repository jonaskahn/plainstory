<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Transforme notas soltas em funcionalidades que seu time consegue construir, combinadas com você antes.<br />
  Análise de negócio para o seu agente de código ou um chat de IA, guardada em Markdown simples.
</p>

<p align="center">
  <a href="#casos-de-uso">Casos de uso</a> ·
  <a href="#começar">Começar</a> ·
  <a href="#as-cinco-skills">Skills</a> ·
  <a href="#a-pasta-do-projeto">Pasta do projeto</a> ·
  <a href="docs/install.md">Docs</a>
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
  <img src="docs/diagrams/plainstory-banner.svg" alt="Quando: uma ideia precisa virar funcionalidades, uma mudança precisa ser escrita e rastreada, ou um time trabalha com Jira, GitHub ou GitLab. Por quê: cada decisão fica em um arquivo, nada é construído sobre uma pergunta aberta e você aprova o texto exato que será entregue. Como: compartilhe suas notas, Discover, combine o propósito, escreva e revise, aprove o texto, entregue as tarefas." width="100%" />
</p>

Você fala; o Plainstory escuta, faz as perguntas certas e registra tudo. Quem decide continua sendo você: nada vale até você aprovar o texto exato.

## Casos de uso

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="Quatro jeitos de começar. Dar forma a uma ideia: diga comece uma especificação para reembolsos. Entender documentos: diga importe esta pasta. Mudar o que foi combinado: diga altere FEAT-004: reembolsos em até 30 dias. Passar o trabalho ao time: diga publique FEAT-004 no Jira." width="100%" />
</p>

### Dar forma a uma ideia nova

Você tem uma ideia ainda crua e um prazo. Diga `comece uma especificação para o fluxo de reembolso`. O Plainstory pergunta sobre o propósito, as pessoas envolvidas e o que ainda não se sabe, poucas perguntas por vez, cada uma com uma resposta sugerida. Você combina o propósito e a divisão em marcos; ele escreve cada funcionalidade com critérios de aceite e a faz passar por revisão antes de chegar a você.

**Você recebe** funcionalidades que um time constrói sem adivinhar, e tarefas que remetem a cada critério.

### Entender uma pilha de documentos

Especificações, tickets, e-mails e mockups estão espalhados em pastas. Diga `importe esta pasta`. O Plainstory lê tudo em lotes, procura segredos e monta um mapa do que os documentos dizem, onde concordam e onde se contradizem. Uma contradição vira uma pergunta para você, nunca uma escolha silenciosa.

**Você recebe** uma visão do material, e cada afirmação de uma funcionalidade com a fonte citada.

### Mudar o que foi combinado

O prazo de reembolso passa de 14 para 30 dias. Diga `altere FEAT-004: reembolsos em até 30 dias`. O Plainstory verifica em que ponto a funcionalidade está. Ainda não concluída, ela é editada no lugar; já concluída, ele propõe uma solicitação de mudança e a abre com o seu sim. Uma mudança alcança toda funcionalidade que ela toca, e você aprova uma vez só.

**Você recebe** um registro claro do que mudou, por quê e quando você aprovou.

### Passar o trabalho ao seu time

Seu time trabalha com Jira, GitHub ou GitLab. Diga `publique FEAT-004 no Jira`. O Plainstory mostra antes uma simulação e não grava nada sem o seu novo sim. Depois, `sincronize o status do Jira` traz os status de volta.

**Você recebe** itens no gerenciador de tarefas escritos a partir do texto aprovado e ligados às suas funcionalidades.

### Ver como imagem

Um fluxo é mais fácil de combinar quando dá para vê-lo. Diga `desenhe FEAT-004` ou `faça um diagrama do grupo de reembolsos`. O Plainstory desenha a partir do texto combinado, no estilo que você escolher, e pergunta se e onde guardar.

**Você recebe** cada imagem que guardar como um SVG limpo e um PNG, pronta para uma página, um slide ou um ticket.

### Revisar e aprovar no navegador

Diga `abra o console`. Uma página local mostra cada funcionalidade, sua rastreabilidade e as decisões em aberto. Ali você responde perguntas, aceita funcionalidades e confirma tarefas; nada sai da sua máquina.

## Começar

O Plainstory tem duas edições. Elas seguem as mesmas regras e escrevem os mesmos arquivos.

|  | Core | Full |
| --- | --- | --- |
| **Onde** | em um chat: Claude, ChatGPT ou Gemini | em um agente de código: Claude Code, Codex, Cursor e outros |
| **O que é** | uma skill pequena em um ZIP que você envia | cinco skills, instaladas com um comando |
| **O que faz** | lê seu material, pergunta, divide, escreve, revisa, lista tarefas, cuida das mudanças, explica, desenha | o mesmo, mais Jira, GitHub e GitLab, o console, histórico no Git, grandes conjuntos de documentos, revisões mais profundas e 20 tipos de imagem |
| **Seu projeto** | um ZIP que você baixa e anexa de novo na próxima vez | uma pasta ao lado dos seus documentos |

Em dúvida? Comece pelo core. O full abre um ZIP do core como está, então nada se perde ao mudar.

### Core: em um chat

1. Baixe `plainstory-core-<version>.zip` da [versão mais recente](https://github.com/jonaskahn/plainstory/releases/latest). Não descompacte.
2. Adicione o arquivo nas configurações de skills do aplicativo.
3. Anexe suas notas ou descreva a ideia e diga `use o plainstory: comece uma especificação para o fluxo de reembolso`.

Você recebe o projeto em um ZIP, e cada imagem em SVG e PNG. Em um chat novo, anexe esse ZIP e diga `continue`.

### Full: com o seu agente de código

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

Os instaladores não precisam de Python nem de Node e perguntam para quais agentes instalar (Claude Code, Codex, Cursor e os outros que encontrarem). Rode de novo para atualizar. As skills precisam de Python 3.10 ou mais recente; o console precisa também de Node 24, que o `ps-start` oferece instalar com a sua aprovação. Versões, branches e plugins: [docs/install.md](docs/install.md).

Depois abra seu agente de código na pasta onde estão seus documentos e diga:

```text
comece uma especificação para o fluxo de reembolso
```

`continue` sempre retoma de onde o projeto parou. Os comandos `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain` e `/ps-continue` fazem o mesmo.

## As cinco skills

| Skill | O que ela faz por você |
| --- | --- |
| `ps-start` | Encontra ou cria a pasta do projeto, usa seus marcos ou sugere um conjunto, e encaminha cada pedido para a skill responsável. |
| `ps-craft` | Importa material, conduz o Discover, divide o escopo, escreve e revisa funcionalidades, escreve suas tarefas, registra perguntas, decisões e mudanças, e desenha imagens. |
| `ps-ship` | Publica funcionalidades e tarefas aprovadas no Jira, GitHub ou GitLab, só quando você pede, depois de uma simulação e do seu sim. |
| `ps-view` | Abre o console local: Início, Funcionalidades com uma aba de Rastreio, cada funcionalidade e Decisões. |
| `ps-explain` | Responde o quê, por quê ou e se sobre um item: em que ponto está, o que fazer a seguir e o que uma mudança tocaria. Não altera nada. |

Uma questão técnica é explicada em palavras simples, com uma abordagem sugerida. Se você seguir, ela vira uma decisão; se deixar para depois, continua como pergunta aberta.

## A pasta do projeto

```text
refund-portal/
├── project.yaml          # nome, chave, configurações, grupos, marcos
├── INDEX.md              # quadro de trabalho e próximos passos (gerado)
├── inputs/               # o que você forneceu: fontes, recursos, snapshots
├── analysis/             # o que foi aprendido: mapa do material, resumos de ideias
├── features/<group>/
│   └── FEAT-001.md       # a funcionalidade e, abaixo, suas tarefas em ## Tasks
├── diagrams/             # FEAT-001.flow.svg e .png, com a origem deles
├── review/FEAT-001/      # pacote de revisão e briefing
├── questions/  decisions/  changes/
└── .metadata/            # registro, logs, dados gerados
```

Ela fica ao lado dos seus documentos, nunca dentro de um repositório de código. Com Git, cada passo vira um commit, enviado quando há um remoto configurado.

## Configurações

| Configuração | Padrão | Diga |
| --- | --- | --- |
| Profundidade da revisão | `light`: um revisor crítico | `faça o processo completo` |
| Fluxo | `auto`: segue até você decidir | `me pergunte antes de cada passo` |
| Aprovação | `optional`: a sua aprovação basta | `exija aprovação formal` |
| Histórico da especificação | `shared`: com commit e enviado | `mantenha a especificação local` |
| Estilo dos diagramas | Field | `mostre os estilos de desenho` |

## Docs

[Instalação](docs/install.md) · [Glossário](docs/glossary.md) · [Convenções](docs/conventions.md) ·
[Segurança](docs/security.md) · [Fontes](docs/sources.md) · [Desenvolvimento](docs/develop.md) ·
[Manutenção](docs/maintaining.md) · [Changelog](CHANGELOG.md)

## Licença

MIT. Veja [LICENSE](LICENSE) e [NOTICE](NOTICE).
