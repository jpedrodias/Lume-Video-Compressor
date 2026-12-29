# Publicar o Lume no GitHub

O ZIP do repositório contém apenas os ficheiros que deves colocar sob controlo de versões. O GitHub Actions reconstrói o executável para Windows e prepara os anexos sem os binários de vídeo.

## 1. Criar o repositório

No GitHub cria um repositório vazio chamado **Lume**. Deixa desmarcadas as opções para acrescentar automaticamente um README, um `.gitignore` ou uma licença. Esses ficheiros já fazem parte do projeto.

| Campo | Sugestão |
| --- | --- |
| Nome | `Lume` |
| Descrição | A privacy-friendly video compressor for Windows with GPU acceleration. No cloud. No uploads. |
| Slogan | Smaller videos. Same memories. |
| Tópicos | `video-compression`, `ffmpeg`, `python`, `pyside6`, `windows`, `nvenc`, `quick-sync`, `amd-amf`, `offline` |

A licença escolhida para o código do Lume é [GPL-3.0-only](../LICENSE). Revê esta escolha antes de tornar o projeto público. As ferramentas de terceiros mantêm as respetivas licenças.

## 2. Colocar os ficheiros na raiz

Com o **GitHub Desktop**, clona o repositório vazio. Usa **Repository → Show in Explorer** e extrai o conteúdo do ZIP diretamente para essa pasta. Se o Windows criar uma pasta adicional, move todo o conteúdo um nível acima. Mantém a pasta `.git` que o GitHub Desktop criou.

Confirma que `README.md`, `lume.py`, `.github`, `.gitattributes` e `.gitignore` estão lado a lado. Ativa **Ver → Mostrar → Itens ocultos** se precisares. Não carregues o próprio ZIP nem copies `ferramentas` de uma versão anterior.

No GitHub Desktop, revê a lista de alterações e faz **Commit to main** e **Publish branch** ou **Push origin**. Se preferires Git na Linha de Comandos, depois de clonar e extrair os ficheiros usa os comandos seguintes na raiz.

```bat
git add .
git status --short
git diff --cached --stat
git commit -m "Prepare Lume 1.3.0 for Windows"
git branch -M main
git push -u origin main
```

Na página do repositório, confirma a apresentação do README e o acesso a `.github/workflows/windows.yml`. Ativa o canal privado para comunicação de vulnerabilidades nas definições de segurança do repositório, caso esteja disponível.

## 3. Confirmar a primeira construção

Abre **Actions → Windows x64**. Se o GitHub pedir autorização para ativar os fluxos de trabalho, revê o ficheiro e ativa-os. Um envio para `main` ou `master` inicia uma construção. Também podes usar **Run workflow**.

O processo obtém as dependências validadas, testa o projeto, gera o executável, converte uma amostra de vídeo com áudio e monta os ficheiros de distribuição. A tarefa em pedidos de integração executa os testes e a construção sem publicar os resultados. Os pedidos de integração não têm acesso de escrita através deste fluxo.

Quando o processo terminar, descarrega **Lume-Windows-x64** em **Artifacts**. Extrai-o e verifica os ficheiros.

| Ficheiro | Finalidade |
| --- | --- |
| `Lume.exe` | Testa com um perfil vazio. Recusa a transferência, volta a abrir e instala as ferramentas ou importa uma pasta. Testa novamente sem rede. |
| `Lume-1.3.0-GitHub.zip` | Projeto editável sem ferramentas binárias. Prepara as dependências antes dos testes. |
| `Lume-1.3.0-Notices.zip` | Licenças, origens, informação sobre componentes e configurações de compilação. |
| `SHA256SUMS.txt` | Somas de integridade dos três ficheiros anteriores. |

Confirma as somas com `Get-FileHash .\Lume.exe -Algorithm SHA256` em PowerShell e repete para os ZIP. Os artefactos de construção têm retenção definida para sete dias. Os ficheiros públicos ficam na secção **Releases** após a publicação.

## 4. Criar a primeira versão pública

Depois da revisão da construção em Windows e de confirmares que o ramo local está atualizado, abre um terminal no repositório.

```bat
git switch main
git pull --ff-only
git tag -a v1.3.0 -m "Lume 1.3.0"
git push origin v1.3.0
```

O envio da etiqueta inicia uma nova construção. O fluxo valida a versão e as somas e cria um **rascunho** em **Releases** com os quatro anexos. Usa o token temporário do GitHub e só o último trabalho tem permissão para escrever. Não é necessário criar nem guardar um token pessoal no projeto.

Antes de escolheres **Publish release**, confirma os pontos seguintes.

- O programa pede autorização antes de qualquer transferência. Testa o cancelamento, a reparação, a importação local e uma conversão sem rede depois da instalação. O pacote NVENC 13.0 só é proposto quando necessário.
- A versão de código-fonte, a etiqueta e os ficheiros de distribuição coincidem.
- As notas referem que os binários não são assinados. Os testes indicam que hardware foi efetivamente usado.
- Verifica os avisos e as fontes dos componentes distribuídos em [THIRD_PARTY.md](../THIRD_PARTY.md). Confirma que o EXE e os dois ZIP excluem os binários FFmpeg, FFprobe, FFplay, as respetivas DLL e o 7zr. Inclui os resultados dos testes e indica os requisitos da primeira utilização.
- Nenhum anexo inclui dados pessoais, ficheiros de trabalho ou registos privados.

O botão **Code → Download ZIP** e o ZIP de origem da Release contêm o projeto leve. Não anexes o pacote privado de desenvolvimento produzido com `--offline`.

## 5. Manter as versões seguintes

1. Atualiza `VERSAO` em `aplicacao/ambiente.py`, os quatro valores em `versao.txt`, o histórico de versões e a documentação. Usa três números, por exemplo `1.3.1`, e uma etiqueta correspondente como `v1.3.1`.
2. Se mudares dependências, confirma primeiro a origem e os hashes. Revê os dois ficheiros de requisitos, `scripts/dependencias.json`, `ferramentas/SHA256.txt` e os avisos. Nunca corrijas um erro de integridade desativando a verificação.
3. Executa os testes, envia o código e repete o processo com uma nova etiqueta. Uma repetição da tarefa manual cria um artefacto de teste. A criação do rascunho fica reservada ao envio de uma etiqueta.
4. Se a tarefa de publicação falhar, verifica o registo em **Actions**, a permissão de escrita para conteúdos, a etiqueta e a eventual existência de um rascunho. Uma versão existente nunca é substituída pelo fluxo.

## Alternativa local

Depois de preparar as ferramentas, estes comandos geram o ZIP de origem, o executável, os avisos e as somas em `dist`.

```bat
ferramentas\python\python.exe -I -B scripts\distribuir.py --fonte
Construir_EXE.bat
ferramentas\python\python.exe -I -B scripts\distribuir.py --release
```

Consulta também a [documentação de versões do GitHub](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases), o [manual de criação de versões](https://cli.github.com/manual/gh_release_create) e o [guia de reconstrução do Lume](../AGENTS.md).
