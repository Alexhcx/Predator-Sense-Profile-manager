# PredatorSense Profile Manager

Aplicativo desktop para Windows criado para adicionar e organizar jogos/aplicativos nos perfis do **Acer PredatorSense** de forma rápida, sem as limitações da interface oficial.

## Recursos

- **Sincronização ao vivo (sem reiniciar o PredatorSense):** conecta-se diretamente ao broker MQTT local do PredatorSense (`wss://localhost:15150/mqtt`) usando a API interna `DDSC` (`scenario.getScenario`, `scenario.setScenario`, `scenario.saveScenario`, `appCenter.setUserApps`).
- **Modo offline seguro:** caso o PredatorSense esteja fechado, lê e grava diretamente em `C:\ProgramData\OEM\PredatorSense\ProfilePool\config.json` e `UserAppInfo.json` usando escrita atômica.
- **Backup automático:** cria um backup com timestamp em `%LOCALAPPDATA%\PredatorProfileManager\backups\` antes de qualquer alteração, com botão **Backups** para restaurar em um clique.
- **Drag & Drop completo:**
  - Arraste arquivos `.exe`, atalhos do Windows (`.lnk`), atalhos da Steam (`.url`) ou **pastas inteiras de jogos** para a área central ou diretamente sobre qualquer perfil na barra lateral.
- **Scanner inteligente de pasta de jogo:**
  - Busca recursivamente os `.exe` da pasta, priorizando binários principais (como `*-Win64-Shipping.exe` da Unreal Engine) e filtrando instaladores, crash reporters e redistribuíveis.
- **Detecção de conflitos entre perfis:**
  - Como o PredatorSense ativa o **primeiro** perfil da lista que der match no executável, o app avisa quando um jogo já está em outro perfil e oferece movê-lo automaticamente.
- **Sem limite artificial de 12 apps por perfil:**
  - A UI oficial bloqueia acima de 12 apps, mas o monitor do PredatorSense aceita quantos você quiser.
- **Seletor de idioma (`PT-BR` e `EN`):**
  - Alterne entre **Português (PT-BR)** e **English (EN)** em tempo real pelo menu no topo da janela; a escolha fica salva automaticamente em `%LOCALAPPDATA%\PredatorProfileManager\settings.json`.

## Como executar

```powershell
cd d:\projetos\acerMod
.\.venv\Scripts\python.exe main.py
```

## Como gerar um `.exe` único (standalone)

```powershell
cd d:\projetos\acerMod
.\build_exe.ps1
```

O executável final será criado em `dist\PredatorProfileManager.exe` (sem precisar de Python instalado para rodar).

## Rodar os testes

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Licença

Este projeto é distribuído sob a licença **GNU General Public License v3.0 (GPL-3.0)**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.
