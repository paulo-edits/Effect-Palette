# Build do Instalador .exe

Este fluxo gera o app empacotado e o instalador final para Windows.

## Ferramentas necessarias

- Python 3
- PyInstaller
- Inno Setup 6

Se o PyInstaller ainda nao estiver instalado, o script pode instalar as dependencias de build:

```powershell
.\packaging\build_release.ps1 -InstallBuildDeps
```

## Gerar instalador final

```powershell
.\packaging\build_release.ps1 -Version "0.3.0-beta"
```

Saida esperada:

- `release/FX.palette_Setup_0.3.0-beta.exe`: instalador para enviar aos testers

Durante o build, o staging temporario e criado em `%TEMP%\EffectPalette_Installer_Staging`.

## Gerar apenas o app empacotado

Use isto quando quiser validar o PyInstaller antes do instalador:

```powershell
.\packaging\build_release.ps1 -SkipInstaller
```

Depois disso, teste:

```powershell
.\release\staging\EffectPalette\FX.palette.exe
```

## O que vai no instalador

- `FX.palette.exe`, gerado pelo PyInstaller sem console
- `app.py`, copia legivel do codigo principal para facilitar auditoria/leitura no install
- arquivos CEP: `CSXS`, `bridge.js`, `worker.html`, `index.html`, `lib`, `scripts`
- `template_project`
- `data/generic_item_templates.json`
- documentacao principal
- chaves `PlayerDebugMode=1` em `HKCU/Software/Adobe/CSXS.8` ate `CSXS.20`
- configurador seguro do perfil `.kys`: preserva atalhos existentes, adiciona apenas comandos ausentes de Nest/Labels e cria backup antes de alterar o arquivo
- opcao recomendada de inicializacao com o Windows para manter atalhos globais e Stream Deck disponiveis
- bloqueio de instalacao enquanto o Premiere ou outra instancia do FX.palette estiver aberta

Atualizacoes preservam `settings.json`, atalhos personalizados e arquivos de runtime criados pelo usuario, pois esses arquivos nao fazem parte do payload sobrescrito pelo Inno Setup.

Se nenhum perfil `.kys` existir, o instalador continua normalmente e registra o motivo em `data/installer_configuration.log`. Nesse caso, abra o Premiere uma vez, crie ou selecione um preset de teclado e execute o instalador novamente.

## Assinatura digital

O build local gera um instalador funcional, mas nao assinado. Para distribuicao publica sem o alerta do Windows SmartScreen ainda e necessario adquirir um certificado de assinatura de codigo e integrar o `signtool` ao pipeline.

Arquivos de runtime, caches, logs, comandos temporarios e presets exportados nao entram no instalador.
