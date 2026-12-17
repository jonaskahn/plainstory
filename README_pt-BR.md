<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Skills de análise de negócios para o seu agente de código.<br />
  De anotações soltas a funcionalidades, tarefas, decisões e diagramas claros, guardados em Markdown puro.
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

---

> **O Plainstory é a versão enxuta do [specwright](https://github.com/jonaskahn/specwright), focada em análise de negócios.**
> O specwright também traz os papéis de desenvolvedor e de testador. O Plainstory abre mão deles e fica só
> com o trabalho de AN: você dá forma às funcionalidades, alinha com o time e leva tudo para o gerenciador de tarefas.

## Instalação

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

Os instaladores não precisam de Python nem de Node. Eles perguntam para quais agentes instalar e, por
padrão, instalam para todos os seus projetos; use `--project` (ou `-Project` no Windows) para instalar só
no projeto atual. Rode de novo para atualizar. Versões fixas, branches e plugins do Claude Code estão em
[docs/install.md](docs/install.md).

**Para executar as skills** você precisa do Python 3.10 ou superior (só biblioteca padrão). O Git é opcional.
O console exige o Node 24 ou superior, e o `ps-start` se oferece para instalá-lo assim que você aprovar o plano.

## As quatro skills

Elas seguem uma ordem, mas você pode voltar atrás a qualquer momento.

| Skill | O que ela faz por você |
| --- | --- |
| `ps-start` | Encontra a pasta do projeto ou cria uma, recebe seus marcos ou sugere um conjunto e diz qual é o próximo passo. O `continue` retoma de onde o projeto parou. |
| `ps-craft` | Importa anotações, documentos e tickets, combina o objetivo com você e o divide em funcionalidades com critérios de aceite. As funcionalidades aceitas ganham suas tarefas. Pontos em aberto viram perguntas, escolhas viram decisões e uma mudança em algo já concluído vira uma solicitação de mudança. |
| `ps-ship` | Publica funcionalidades e tarefas aceitas no Jira, GitHub ou GitLab, só quando você pedir, depois de uma simulação e de um novo sim seu. Traz os status de volta quando solicitado. |
| `ps-view` | Abre um console local em `http://127.0.0.1:4173`: Início, Funcionalidades com uma aba de rastreabilidade, cada funcionalidade e Decisões. Lá você responde perguntas, aceita funcionalidades e confirma tarefas. |

As questões técnicas são explicadas em linguagem simples, com uma sugestão de abordagem e o motivo dela.
Quem decide é você: se seguir em frente, vira uma decisão; se deixar de lado, continua como pergunta em aberto.

## Uma sessão

Abra o seu repositório e peça ao seu agente de código:

```text
comece uma especificação para o fluxo de reembolso
```

Depois, continue conversando do jeito que você fala:

```text
importe estes documentos
continue
aceite a FEAT-001
altere a FEAT-001: permitir reembolso em até 30 dias
abra o console
publique a FEAT-001 no Jira
sincronize o status com o Jira
```

Os comandos `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` e `/ps-continue` fazem a mesma coisa.

## Trabalhando com um gerenciador de tarefas

- **Publicar** sempre mostra uma simulação antes e espera o seu sim.
- **Diagramas** são desenhados em SVG. Antes de publicar, cada um ganha uma cópia em PNG: anexada no Jira
  ou listada para você subir em outro lugar.
- **Status** só voltam quando você pede. Um status do gerenciador que o kit não consegue mapear é perguntado
  uma vez e salvo no `project.yaml`, em `tracker.status_map`.
- **Mudanças após a publicação**: um item que ainda não foi concluído é atualizado no lugar na próxima
  publicação. Um item já concluído recebe uma proposta de solicitação de mudança, aberta só com o seu sim e
  ligada à funcionalidade nos dois sentidos.

## A pasta do projeto

Um projeto, uma pasta simples. Você escolhe o nome do projeto; a pasta usa esse nome em minúsculas, com as
palavras unidas por `-` (um projeto chamado “Refund Portal” fica em `refund-portal/`):

```text
<your-project>/
├── project.yaml          # nome, chave, configurações, grupos, marcos
├── INDEX.md              # quadro de trabalho e próximos passos (gerado)
├── GUIDE.md              # como ler esta pasta
├── inputs/               # o que você forneceu: fontes, recursos, capturas
├── analysis/             # o que foi aprendido: mapa de material, ideias
├── features/<group>/
│   └── FEAT-001.md       # a funcionalidade e, em ## Tasks, suas tarefas
├── diagrams/             # FEAT-001.flow.svg e FEAT-001.flow.png
├── review/FEAT-001/      # pacote de revisão e resumo
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # registro, logs, dados gerados
```

Suas configurações pessoais ficam em `~/.plainstory`. Cada etapa termina com um commit e, se houver um
remoto configurado, com um push. Diga `mantenha a especificação só local` ou `deixe o processo mais leve`
para mudar isso.

## Documentação

[Instalação](docs/install.md) · [Glossário](docs/glossary.md) · [Convenções](docs/conventions.md) ·
[Segurança](docs/security.md) · [Fontes](docs/sources.md) · [Changelog](CHANGELOG.md)

## Trabalhando no Plainstory

```sh
make lint      # verificação de formato, Ruff, checagens de código e de pacote
make test      # testes unitários e da biblioteca de skills
make console   # tipos e testes do console (Node 24)
```

O código compartilhado fica em `skills/_shared/` e o `make format` o copia para cada skill.

## Licença

MIT. Veja [LICENSE](LICENSE) e [NOTICE](NOTICE).
