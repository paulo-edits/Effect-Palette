# FX.palette

Paleta flutuante para Adobe Premiere Pro, controlada por um app Python, com backend CEP + ExtendScript.

No Windows 11, a janela Qt usa cantos, moldura escura e sombra fornecidos pelo DWM. Abertura, fechamento, expansao dos resultados e navegacao possuem animacoes curtas; em versoes anteriores do Windows os efeitos nativos degradam com seguranca para a apresentacao Qt existente.

## O que a extensao faz

- aplica efeitos de video
- aplica efeitos de audio
- aplica presets do usuario
- aplica transicoes de video e audio
- insere itens do projeto na timeline
- insere built-ins do Premiere, como `Adjustment Layer`, `Bars and Tone`, `Black Video`, `Color Matte` e `Transparent Video`
- insere favoritos customizados vindos do `template_project`
- executa o comando nativo `Nest` nos clipes selecionados na timeline

## Estrutura principal

- [app.py](app.py): app Python da paleta
- [bridge.js](bridge.js): worker CEP headless
- [scripts/host.jsx](scripts/host.jsx): logica ExtendScript / QE DOM
- [CSXS/manifest.xml](CSXS/manifest.xml): manifesto CEP
- [template_project](template_project): assets de template e favoritos
- `data/` na extensao CEP instalada: arquivos gerados em runtime

## Requisitos

- Adobe Premiere Pro
- Python 3
- dependencias em [requirements.txt](requirements.txt)

## Instalacao beta / release

- O caminho recomendado para testers e usuarios finais e gerar um instalador `.exe`.
- A estrutura de build fica em [packaging](packaging).
- [packaging/build_release.ps1](packaging/build_release.ps1) empacota o app com PyInstaller e gera o setup com Inno Setup.
- O instalador final copia a extensao para `%APPDATA%/Adobe/CEP/extensions/EffectPalette`, cria atalhos e usa `FX.palette.exe` sem terminal aberto.
- O instalador tambem habilita `PlayerDebugMode` para CEP no usuario atual, evitando configuracao manual no Regedit durante a beta.
- O instalador configura de forma nao destrutiva os comandos auxiliares de Nest/Labels no perfil de teclado do Premiere, cria backup do `.kys`, preserva configuracoes em upgrades e oferece inicializacao com o Windows para atalhos globais/Stream Deck.
- O antigo [installer/install_beta.ps1](installer/install_beta.ps1) fica apenas como fallback tecnico interno.
- Mais detalhes em [packaging/README_BUILD.md](packaging/README_BUILD.md).

## Estado atual

- aplicacao de efeitos: funcionando
- aplicacao de presets: funcionando na maior parte dos casos
- aplicacao de transicoes: funcionando
- insercao de itens do projeto: funcionando
- favoritos e built-ins: funcionando
- `Adjustment Layer` por template: funcionando
- sequencias do projeto: funcionando com reconstrucao do conteudo interno em muitos casos reais
- presets animados em `Adjustment Layer` e imagens: funcionando via helper clip temporario + clonagem de componentes/keyframes
- `Nest` unificado com roteamento automatico entre o comando nativo do Premiere e a API da extensao
- o modo automatico prefere a API para audio em varias faixas e o Premiere para selecoes simples
- no modo Premiere, a extensao preenche e confirma automaticamente a janela nativa de nome
- Nests recebem nome `FXN-001`, `FXN-002`... (ou nome personalizado) e sao movidas para `Nested Sequences`
- modo beta fechada: gera relatorios locais em `Documents/FX.palette_Beta_Report`

## Beta fechada

- Logs, telemetria local e feedback ficam apenas no PC do usuario.
- Se o Premiere ficou aberto pelo tempo minimo configurado e depois foi fechado, o app pede feedback e gera um `.zip`.
- O usuario pode revisar e enviar manualmente o arquivo gerado em `Documents/FX.palette_Beta_Report`.
- A janela de debug tambem tem uma acao para gerar relatorio beta manualmente.
- O relatorio inclui informacoes locais do PC, versao/locale do Premiere quando disponivel, logs e manifestos pequenos de debug.

## App em segundo plano

- [EffectPalette.pyw](EffectPalette.pyw) inicia o app sem janela de prompt quando usado com `pythonw`.
- Quando `pystray` e `Pillow` estao instalados, o app aparece na system tray.
- A tray permite abrir a paleta, abrir debug, gerar relatorio beta, abrir a pasta de relatorios e encerrar o app.

## Limitacoes conhecidas

- Em clips normais, os keyframes principais do preset sao aplicados, mas o easing original do preset nao e preservado com fidelidade total.
- No fluxo atual, keyframes temporais usam a interpolacao nativa do Premiere e um bezier padrao/aproximado quando necessario, em vez de tentar reconstruir exatamente a curva original do preset.
- Em presets animados aplicados em clips "infinitos" como `Adjustment Layer` e imagens, o fallback atual funciona bem, mas ainda pode haver pequeno deslocamento residual de `1-2` frames em alguns casos.

## Templates

- A configuracao da `Adjustment Layer` por template fica em [data/generic_item_templates.json](data/generic_item_templates.json)
- `projectPath` pode ser relativo a pasta da extensao
- o `template_project` tambem pode conter favoritos customizados no bin `FX.palette_Favorites`

## Direcao futura

- A paleta Python continua sendo o core do produto.
- No futuro, a evolucao de backend pode seguir um modelo:
  - `Full`: `Python + UXP` para Premiere Pro `25.6+`
  - `Lite`: `Python + CEP` para versoes antigas

A separacao entre produto, executor CEP e o futuro executor UXP esta documentada em [ARCHITECTURE.md](ARCHITECTURE.md).

## Aliases

Abra **Configuracoes > Aliases** para criar nomes curtos que funcionam na busca e no catalogo de atalhos. Em vez de digitar o alvo, use **Selecionar alvo** e pesquise na lista de efeitos, presets, Labels e acoes disponiveis.

Exemplos:

- `blur` -> `Gaussian Blur`
- `ninho` -> `Nest`
- `vermelho` -> `L Red`

Aliases ignoram diferencas entre maiusculas, minusculas e acentos. Duplicatas, destinos inexistentes e ciclos entre aliases sao recusados ao salvar. Internamente, eles ficam em `settings.json`:

```json
{
  "aliases": [
    {"alias": "blur", "target": "Gaussian Blur"},
    {"alias": "vermelho", "target": "L Red"}
  ]
}
```

## Acoes recentes

O FX.palette registra ate 20 acoes executadas com sucesso, sem armazenar o texto bruto digitado na busca. Ao abrir a paleta com a busca vazia, as acoes recentes aparecem imediatamente nos resultados, da mais recente para a mais antiga. Basta selecionar uma delas para executar novamente.

Acoes CEP entram no historico somente depois da confirmacao do bridge; Labels e Nest nativos entram quando o Windows confirma o envio do atalho ao Premiere. Itens volateis do projeto nao sao registrados.

## Macros

Abra **Configuracoes > Macros > Abrir editor de macros** para combinar efeitos, presets, transicoes, itens genericos e Labels. As acoes sao escolhidas em uma lista pesquisavel e podem ser reordenadas; nao e necessario configurar delays.

O executor aguarda a confirmacao `done` do Premiere antes de iniciar a proxima etapa. Uma falha ou timeout interrompe a macro e informa a etapa afetada. Macros salvas aparecem na busca da paleta e no catalogo de atalhos/Stream Deck.

O Nest nativo e macros dentro de macros ficam fora da primeira versao porque ainda nao oferecem um sinal de conclusao adequado para encadeamento seguro.

## Custom keyboard shortcuts and Stream Deck

Open the FX.palette system-tray menu and choose **Edit custom shortcuts**. The visual editor presents a searchable, filterable catalog of stable shortcut-capable commands: FX.palette actions, Nest, the current Premiere labels, label-group selection, effects, transitions, presets, and favorites. Volatile project items are intentionally excluded. Select a command and press a key combination to assign it; the **Assigned only** filter makes reviewing existing mappings quick. The editor validates invalid, duplicate, and reserved combinations before saving.

Shortcut changes are registered immediately after saving, without restarting FX.palette. Every shortcut is only executed while Premiere is focused by default, and a Stream Deck button can trigger the same action by sending its key combination.

Letters, numbers, Space, F1-F24, and the standard punctuation keys are supported. F13-F24 are recommended for Stream Deck mappings because they are valid Windows virtual keys but are rarely occupied by ordinary application shortcuts. When saving, the editor also reads the newest Premiere `.kys` profile and asks for confirmation if an enabled FX.palette shortcut is already assigned to a Premiere command.

The editor stores the configuration in `settings.json`; the JSON below is only an internal-format reference for development and migration.

```json
{
  "hotkeys": [
    {"name": "Gaussian Blur", "shortcut": "ctrl+alt+b", "action": {"type": "apply_search", "query": "Gaussian Blur"}},
    {"name": "Automatic Nest", "shortcut": "ctrl+alt+n", "action": {"type": "nest"}},
    {"name": "First label", "shortcut": "ctrl+alt+1", "action": {"type": "label", "labelIndex": 0}},
    {"name": "Select current label group", "shortcut": "ctrl+alt+g", "action": {"type": "select_label_group"}},
    {"name": "Open labels", "shortcut": "ctrl+shift+l", "action": {"type": "open_search", "query": "L"}}
  ]
}
```

Supported keys are letters, digits, `Space`, standard punctuation, and `F1` through `F24`, optionally combined with `Ctrl`, `Alt`, and/or `Shift`. `apply_search` executes the first palette search result, so use a sufficiently specific effect or preset name.
