---
description: Fluxo obrigatório de versionamento Git com branches separadas para feature e hotfix.
---

# Versionamento Git e Estratégia de Branches

- Utilize sempre o versionamento do **Git** ao desenvolver, corrigir ou evoluir código.
  - Caso o workspace ainda não seja um repositório Git, inicialize-o (`git init`) com um `.gitignore` adequado e um commit inicial na branch principal (`main`) antes de iniciar alterações.
- **Nunca faça alterações de código diretamente na branch principal (`main`/`master`)**:
  - **Hotfix** (correção de bug, erro ou ajuste emergencial): trabalhe sempre na branch `hotfix`.
  - **Feature** (nova funcionalidade, melhoria ou expansão de escopo): trabalhe sempre na branch `feature`.
- Antes de editar arquivos para uma tarefa:
  1. Verifique a branch atual (`git branch --show-current`) e o estado do repositório (`git status`).
  2. Mude para a branch correta (`hotfix` ou `feature`), criando-a a partir da branch principal caso ainda não exista.
- Ao finalizar a implementação e os testes, registre as alterações com commits claros e descritivos na respectiva branch (não execute `git push` nem `git merge` na `main` sem confirmação explícita do usuário).
