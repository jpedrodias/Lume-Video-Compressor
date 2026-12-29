# Lume 1.2.1 • Guia para reconstruir o compressor de vídeo

Este guia destina-se a uma IA ou a uma pessoa que receba o projeto sem a conversa original. Aplica-se a toda a pasta onde se encontra este ficheiro. O repositório contém apenas os ficheiros de origem. A distribuição para Windows x64 inclui o executável e um ZIP autónomo, com Python, ferramentas, licenças, testes e instruções em português de Portugal. Para criar um único `Lume.exe` a partir do projeto, consulta diretamente a secção 9.

## 1. Escolher o ponto de partida

- **Se recebeste o código do GitHub**, executa `Obter_ferramentas.bat` uma vez com Internet. Corre `Testar.bat` antes de editar. O ficheiro `scripts/dependencias.json` fixa as origens e os hashes. Os 610 componentes obtidos localmente não entram no Git.
- **Se recebeste o ZIP completo**, extrai-o para uma pasta local com permissão de escrita. Lê `LEIA-ME.txt`, corre `Testar.bat` e regista os resultados antes de alterar código. Reutiliza as ferramentas verificadas. Para alterações à aplicação, segue as secções 4 a 10.
- **Se recebeste apenas este guia**, cria uma pasta `Lume-1.2.1`, guarda nela este `AGENTS.md` e segue as secções pela ordem indicada. Constrói primeiro uma conversão funcional em CPU. Acrescenta depois a aceleração, a interface e os testes. Só precisas de Internet para obter os componentes na máquina de preparação.

O Lume reduz vídeos de telemóvel localmente e cria cópias MP4. A experiência de referência é arrastar um vídeo, comparar um excerto e comprimir. O perfil inicial tenta reduzir 90 % do tamanho de cada vídeo. Um ficheiro de 1 000 MB terá como objetivo 100 MB. A compressão tem perdas e o tamanho final pode variar. O perfil de partilha aproxima um formato comum do YouTube. Todo o processamento decorre no computador.

**Regras a preservar**

- O original e as cópias anteriores ficam intactos, incluindo em caso de falha ou cancelamento.
- A aplicação deve funcionar sem rede, privilégios de administrador, Python global, FFmpeg no `PATH` ou instalação de codecs. A GPU é opcional e requer o controlador do equipamento. Nunca instales controladores pela aplicação.
- O destino é Windows 10 22H2 ou Windows 11 x64. Reserva cerca de 1,5 GB para extração e preparação, além do espaço das conversões. Testa caminhos com espaços, acentos e `&`.
- Guarda preferências, histórico e diagnósticos apenas na pasta `dados/` correspondente ao modo de execução da secção 9. Não distribuas vídeos, caminhos pessoais, registos ou ambientes virtuais.

## 2. Reunir as ferramentas

A opção automática para Windows é `Obter_ferramentas.bat`. O arranque usa o Windows PowerShell para ler o manifesto, verificar o pacote NuGet e extrair uma cópia temporária do Python. O script `scripts/dependencias.py` usa esse intérprete e o [7zr 26.06](https://github.com/ip7z/7zip/releases/tag/26.06) verificado para extrair os arquivos. No fim, confirma os hashes individuais e instala apenas os ficheiros declarados em `ferramentas/SHA256.txt`. O 7zr sai da pasta temporária com os restantes arquivos de transferência. A aplicação gráfica não desencadeia transferências.

Se tiveres Python 3.13 disponível na máquina de desenvolvimento, podes preparar os mesmos componentes com `python -I -B scripts/dependencias.py --cache cache` e repetir a partir dos mesmos arquivos com `python -I -B scripts/dependencias.py --cache cache --offline`. Para testar o processo fora do Windows, usa 7zr ou 7z local. O destino do utilizador final continua a ser Windows x64.

### Reconstrução manual e auditoria

Os caminhos seguintes são relativos à pasta deste guia. Os comandos de Windows usam `cmd.exe` nessa pasta. Mantém as versões abaixo para reproduzir a 1.2.1. Compara o SHA-256 de cada arquivo original antes de o extrair, por exemplo com `certutil -hashfile python.3.13.17.nupkg SHA256`. Se houver divergência, verifica a origem antes de continuar.

| Componente e origem | O que colocar no projeto | SHA-256 do arquivo de origem |
| --- | --- | --- |
| [CPython 3.13.17 x64, NuGet](https://api.nuget.org/v3-flatcontainer/python/3.13.17/python.3.13.17.nupkg) | Abre como ZIP. Copia o conteúdo de `tools/` para `ferramentas/python/`, exceto `Lib/site-packages/`, `Scripts/`, `include/` e `libs/`. | `dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5` |
| [FFmpeg 9.1 full shared, Gyan](https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-full_build-shared.7z) | Copia o conteúdo de `bin/` para `ferramentas/ffmpeg/`, incluindo FFmpeg, FFprobe, FFplay e todas as DLL. Junta `LICENSE` e `README.txt` do mesmo pacote. | `6bc6f09cd4379ed914489728044c1e0115861a9d47f7a1c07d71b8bec02708d7` |
| [FFmpeg 8.1.1 Essentials, Gyan](https://github.com/GyanD/codexffmpeg/releases/download/8.1.1/ffmpeg-8.1.1-essentials_build.7z) | Copia `bin/ffmpeg.exe`, `LICENSE` e `README.txt` diretamente para `ferramentas/nvenc13/`. Este executável estático serve para NVENC 13.0. | `23ad8969fbe701d44e6e7e2b97c5fae4a71224fc33a2560a9034e5110d029d15` |

Para extrair os ficheiros `.7z` podes usar 7-Zip na máquina de preparação. Conserva `python.exe`, `pythonw.exe`, as DLL, `LICENSE.txt`, `Lib/venv/scripts/nt/` e `Lib/ensurepip/_bundled/` com o pip 26.2.2. O `Scripts/` que se exclui fica diretamente em `tools/`.

Obtém os dois pacotes Qt no PyPI com um Python de desenvolvimento que tenha pip. Usa uma pasta de destino vazia.

```bat
python -m pip download --only-binary=:all: --platform win_amd64 --python-version 3.13 --dest ferramentas\wheels PySide6-Essentials==6.10.3 shiboken6==6.10.3
```

Guarda o conteúdo seguinte em `requirements.txt`. Confere as somas dos dois ficheiros `.whl` antes de criares o manifesto. Mantém a instalação local mesmo quando a máquina tiver acesso à Internet.

```text
--no-index
--find-links ./ferramentas/wheels
--require-hashes
shiboken6==6.10.3 --hash=sha256:38261c88e87a1c32d1302b642b755470d2369c78af3c7d7d9e95d631f79b556c
PySide6-Essentials==6.10.3 --hash=sha256:051a70e2df79cf1c012a208ad82a98e8de23ca7fe3b0f3344d07152d15705b59
```

Documenta versões, origem, somas, licenças e acesso ao código-fonte correspondente em `licencas/COMPONENTES.txt`. Inclui os textos [GPL-3](https://www.gnu.org/licenses/gpl-3.0.txt) e [LGPL-3](https://www.gnu.org/licenses/lgpl-3.0.txt) em `licencas/` e conserva os avisos dos fornecedores. Revê estes elementos antes de redistribuir ou trocar binários.

### Preparar a construção do executável

Na máquina com acesso à Internet obtém também os sete pacotes seguintes. A escolha de `--no-deps` aplica-se só à recolha dos ficheiros já identificados. A instalação durante a construção volta a resolver e verificar as dependências no ambiente local.

```bat
python -m pip download --only-binary=:all: --platform win_amd64 --python-version 3.13 --no-deps --dest ferramentas\construcao altgraph==0.17.5 packaging==26.4 pefile==2024.8.26 pyinstaller-hooks-contrib==2026.11 pywin32-ctypes==0.2.3 setuptools==84.2.1 pyinstaller==6.22.3
```

Guarda o conteúdo abaixo em `requirements-exe.txt`. Confere as somas, abre o wheel do PyInstaller como ZIP e copia o respetivo `.dist-info/licenses/COPYING.txt` para `licencas/PyInstaller.txt`. As sete ferramentas adicionais ficam separadas das dependências normais da aplicação.

```text
# Ferramentas adicionais de construção, apenas para Windows x64.
--no-index
--find-links ./ferramentas/construcao
--require-hashes
altgraph==0.17.5 --hash=sha256:f3a22400bce1b0c701683820ac4f3b159cd301acab067c51c653e06961600597
packaging==26.4 --hash=sha256:81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2
pefile==2024.8.26 --hash=sha256:76f8b485dcd3b1bb8166f1128d395fa3d87af26360c2358fb75b80019b957c6f
pyinstaller-hooks-contrib==2026.11 --hash=sha256:20709535dc4e30d19b1767097ce622f40e12c3112b88d084a1289d01f1183f1b
pywin32-ctypes==0.2.3 --hash=sha256:8a1513379d709975552d202d942d9837758905c8d01eb82b8bcc30918929e7b8
setuptools==84.2.1 --hash=sha256:ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2
pyinstaller==6.22.3 --hash=sha256:500bd58c7bf7e584a8435adccbd763a0b918d5c12b08d74ff50fd79b2915458b
```

### Criar o manifesto numa reconstrução de raiz

Na primeira construção, depois de verificar os pacotes, guarda este bloco como `manifesto.py` na raiz. Executa `ferramentas\python\python.exe -I -B manifesto.py`. Usa uma árvore limpa, com apenas os componentes previstos em `ferramentas/`. Na versão 1.2.1 são 610 ficheiros além do próprio manifesto.

```python
from hashlib import file_digest
from pathlib import Path

root = Path(__file__).resolve().parent
tools = root / "ferramentas"
manifest = tools / "SHA256.txt"
rows = []
for p in sorted(tools.rglob("*"), key=lambda f: f.as_posix()):
    if p.is_file() and p != manifest:
        with p.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        rows.append(f"{digest}  {p.relative_to(root).as_posix()}\n")
with manifest.open("x", encoding="utf-8", newline="\n") as out:
    out.writelines(rows)
```

Se o manifesto já existir, usa-o para validar a instalação. Em caso de erro recupera uma cópia íntegra. Nunca recalcules as somas só para fazer passar um teste. Ao mudar deliberadamente uma dependência, cria e revê o novo manifesto numa pasta de preparação separada.

## 3. Preparar o arranque sem Internet

1. Cria `Iniciar.bat` e `Testar.bat` com fins de linha CRLF, `setlocal EnableExtensions DisableDelayedExpansion` e `pushd "%~dp0"`. Usa o intérprete incluído entre aspas. Trata o código de saída, mostra a causa de falhas na consola e repõe o diretório com `popd`.
2. Em `preparar.py`, determina a raiz pelo caminho de `__file__`, verifica Windows x64, limpa as variáveis externas de Python, Qt e do ambiente virtual e desativa o índice e a procura de atualizações do pip. Cria `dados/`. Na primeira preparação e ao testar, lê `ferramentas/SHA256.txt`, separa cada linha nos dois espaços e compara o SHA-256 de cada ficheiro.
3. Cria `.venv` com o Python incluído. Recusa ligações e junções na pasta do ambiente. Instala pelo Python do próprio ambiente. Confirma os módulos `sqlite3`, `shiboken6` e `PySide6.QtCore`, `QtGui`, `QtWidgets` e `QtSvg`. Só então escreve `.venv/lume.instalado` com uma soma calculada a partir do conteúdo de `requirements.txt`, do caminho absoluto da raiz e da versão do Python. Repete a preparação quando mudar algum destes elementos.
4. Faz `Iniciar.bat` chamar `preparar.py` sem opções para abrir `lume.py` com `.venv\Scripts\pythonw.exe -I -B`. Com `--preparar` termina após preparar o ambiente. Com `--testar`, opção de `Testar.bat`, corre os testes e propaga o resultado. O modo isolado `-I` exige inserir explicitamente a raiz em `sys.path` antes de importar `aplicacao` em `lume.py` e `testes/testar.py`.

Comandos internos para criar o ambiente na primeira instalação ou reproduzir um problema de instalação numa pasta limpa

```bat
ferramentas\python\python.exe -I -B -m venv .venv
.venv\Scripts\python.exe -I -m pip --isolated --disable-pip-version-check install --no-cache-dir --no-compile --no-index --only-binary=:all: --force-reinstall -r requirements.txt
```

Para desenvolver e ver os erros na consola, usa o procedimento automático e arranca com `python.exe`.

```bat
ferramentas\python\python.exe -I -B preparar.py --preparar
.venv\Scripts\python.exe -I -B lume.py
```

## 4. Construir primeiro a conversão por CPU

Cria o pacote `aplicacao/` com `__init__.py`. Mantém os cálculos de vídeo independentes da interface para que possam ser testados sem abrir uma janela.

### Leitura e cálculo em `aplicacao/media.py`

- Centraliza os caminhos em `tool(nome)`. Em Windows resolve sempre o executável em `ferramentas/ffmpeg/` a partir da raiz. Se faltar, identifica o ficheiro em falta. A única alternativa é a da secção 5.
- Cria duas estruturas imutáveis. `Media` descreve o ficheiro analisado. `Options` guarda uma configuração completa para o lote. Implementa `target`, `rates`, `geometry`, `keep_hdr`, `filters` e `encode_args` como cálculos testáveis.
- Obtém JSON com `ffprobe -v error -protocol_whitelist file -show_streams -show_format -of json` e o caminho como último argumento. Escolhe a primeira faixa de vídeo que não seja uma capa e a primeira de áudio, se existir. Lê o índice do vídeo, duração, resolução, rotação, proporção do píxel, fps, transferência de cor, perfil Dolby Vision, canais e `creation_time`. Guarda o tamanho e `mtime_ns` do original.
- Rejeita duração inválida e Dolby Vision de perfil 5. Considera a rotação de 90° ou 270° ao calcular a geometria. Corrige a proporção dos píxeis, limita os lados curto e longo a `L` e `L × 16/9` quando existir limite, mantém a proporção e arredonda para dimensões pares sem ampliar. Aplica `setsar=1`. Limita os fps apenas se os de origem excederem o valor pedido.
- Para PQ ou HLG em HEVC ou AV1 automático, conserva BT.2020 e a transferência de cor, com `yuv420p10le` em CPU ou `p010le` em GPU. Para H.264, SDR explícito ou imagem de comparação, converte HDR para SDR com `zscale` em luz linear, `tonemap=mobius` e saída BT.709.

Calcula o objetivo **por ficheiro** em bytes e os débitos em kbit/s. A margem reserva espaço para o contentor MP4.

```python
# Exemplo da lógica de Options.rates para os dois modos com tamanho definido
alvo = round(origem * (100 - reducao) / 100) if modo == "percent" else round(mb * 1_000_000)
if not 0 < alvo < origem or segundos <= 0:
    raise ValueError("Verifica a duração e escolhe um tamanho inferior ao original.")
total = (alvo * 0.987 - 2500) * 8 / segundos / 1000
audio = min(limite_aac, max(48, int(total * 0.23 // 8) * 8)) if tem_audio else 0
video = int(total - audio)
if video < 65:
    raise ValueError("Aumenta o tamanho ou reduz a percentagem.")
```

Em qualidade visual ou análise inteligente, usa o valor de qualidade e o limite AAC sem impor um tamanho. Mantém os quatro modos `quality`, `percent`, `size` e `smart`.

### Execução e proteção dos originais em `aplicacao/motor.py`

1. Cria `Runner` com `subprocess.Popen`, lista de argumentos, `shell=False`, `-nostdin`, tempo limite e cancelamento. Separa os erros da saída, drena os fluxos sem bloqueio e interpreta `-progress pipe:1` pelo campo `out_time_us`. Restringe a entrada de ficheiros locais ao protocolo `file`.
2. Em `Processor.process`, confirma que o original está inalterado e que há espaço para o alvo. Cria um diretório temporário exclusivo dentro da pasta de destino. Usa-o como diretório de trabalho e limita `-y` às saídas temporárias. Compõe o comando numa função que receba explicitamente o caminho do FFmpeg escolhido.
3. Para CPU usa `libx264`, `libx265` ou `libsvtav1`. Em qualidade visual usa `-crf Q` ou `Q + 7` para AV1. Para um tamanho definido usa `-b:v` e duas passagens em H.264 ou HEVC. Em x264 usa `-pass:v:0` e `-passlogfile:v:0 taxa`. Em x265 usa `-x265-params` com `pass=1:stats=taxa.log` e depois `pass=2:stats=taxa.log`. A primeira passagem termina em `-an -f null -`. AV1 e GPU fazem uma passagem.
4. Mapeia explicitamente o vídeo e, se presente, áudio AAC a 48 kHz mono ou estéreo. Exclui capítulos, legendas e restantes faixas. Copia `creation_time` quando disponível. Usa `-tag:v hvc1` para HEVC e `-movflags +faststart -f mp4` na saída final.
5. Usa `ffprobe` para confirmar codec, dimensões, orientação, áudio, HDR e duração. Aceita uma diferença de duração até `max(0.55, segundos * 0.004)`. Por predefinição descodifica a cópia toda com `ffmpeg -v error -xerror -i copia.mp4 -map 0:v:0 -map 0:a:0? -f null -`. Descarta uma cópia de tamanho igual ou superior ao original quando a opção respetiva estiver ativa.
6. Volta a verificar tamanho e data do original, tenta preservar a data de modificação e reserva o nome de destino em modo exclusivo. Por omissão usa `Comprimidos/nome_comprimido.mp4` junto da origem e depois `nome_comprimido (2).mp4`, etc. Usa `os.replace` apenas sobre a reserva que acabaste de criar. Em caso de erro elimina apenas os temporários e a reserva dessa operação.

## 5. Detetar e usar a gráfica em `aplicacao/aceleracao.py`

No modo automático, inclusive no perfil de 90 %, experimenta NVIDIA NVENC, Intel Quick Sync, AMD AMF e por fim CPU. Uma seleção explícita de CPU dispensa a sondagem. Testa cada combinação de codec, tecnologia e profundidade de cor. A lista de codificadores do FFmpeg, por si só, não comprova que o hardware os consegue executar.

1. Em `Hardware.test` codifica três fotogramas de `color=size=640x480:rate=25` com o codificador pedido, tempo limite de 20 segundos e saída binária para `pipe:1`. Exige código de saída zero e dados de vídeo não vazios. Usa os formatos de saída `h264`, `hevc` e `obu`, respetivamente. A grelha «Testar GPU» usa 8 bits e limpa os resultados em cada execução. Um trabalho HDR requer um teste próprio a 10 bits.
2. Começa pelo FFmpeg 9.1. Se a mensagem NVENC indicar uma API exigida superior à disponível e o controlador fornecer pelo menos 13.0, experimenta `ferramentas/nvenc13/ffmpeg.exe`. O caso de regressão é `Required: 13.1 Found: 13.0`. Podes reutilizar a informação da versão durante a sessão. Exige sempre um teste positivo para cada combinação. Uma DLL em falta, uma placa ausente ou um codec sem suporte têm diagnósticos próprios.
3. Guarda o caminho do binário aprovado por `(codec, dispositivo, dez_bits)`. Passa esse caminho às amostras de qualidade, à pré-visualização e à compressão final. Mantém a versão principal para análise, métricas, validação, reprodução, CPU, Intel e AMD.
4. Em qualidade visual usa `-cq` com NVENC, `-global_quality` com QSV ou `-rc cqp` e parâmetros de quantização com AMF. No modo de tamanho usa o débito calculado. Se a GPU falhar durante a codificação, repete uma vez em CPU e avisa. Um cancelamento deve parar o trabalho imediatamente, sem tentativa adicional.
5. Mostra o resultado e o diagnóstico copiável por célula. `Disponível · 13.0` indica o executável de compatibilidade. Regista no histórico o codificador que realmente terminou o vídeo, por exemplo `h264_nvenc` ou `libx264`.

Para reproduzir uma falha de NVENC num computador Windows com NVIDIA, compara estes dois comandos na mesma sessão. Observa o diagnóstico e `echo %ERRORLEVEL%` logo após cada comando. A aplicação também verifica se recebeu bytes. Uma GeForce GTX 1650 Ti é um caso de teste para H.264 e HEVC. Não exijas AV1 para considerar a placa reconhecida.

```bat
ferramentas\ffmpeg\ffmpeg.exe -hide_banner -nostdin -f lavfi -i color=size=640x480:rate=25 -frames:v 3 -an -vf format=yuv420p -c:v h264_nvenc -preset p5 -rc vbr -cq 24 -b:v 0 -f h264 - >NUL
ferramentas\nvenc13\ffmpeg.exe -hide_banner -nostdin -f lavfi -i color=size=640x480:rate=25 -frames:v 3 -an -vf format=yuv420p -c:v h264_nvenc -preset p5 -rc vbr -cq 24 -b:v 0 -f h264 - >NUL
```

## 6. Montar a interface e os perfis

| Ficheiro | Responsabilidade |
| --- | --- |
| `lume.py` | Iniciar `QApplication`, configurar registos rotativos e abrir `MainWindow`. Registar erros em `dados/lume.log` ou `dados/arranque.log`. |
| `aplicacao/janela.py` | Mostrar a fila com miniaturas, tamanhos, duração, destino, estado, progresso e tempo restante. Aceitar ficheiros arrastados, seleção múltipla e pastas. |
| `aplicacao/painel.py` | Apresentar perfis, objetivo, codec, qualidade, resolução, fps, áudio, HDR, dispositivo, destino e opções de verificação. Produzir um objeto `Options` por lote. |
| `aplicacao/tarefas.py` | Executar leitura, deteção e compressão em `Task(QThread)`. Enviar sinais à janela. Atualizar os componentes visuais apenas na linha de execução principal. |
| `aplicacao/dialogos.py` | Mostrar detalhes, comparação, histórico e grelha de nove testes de GPU. Permitir copiar o diagnóstico e escolher uma gráfica disponível. |
| `aplicacao/visual.py` | Centralizar estilos, ícones SVG locais, botões e comparação com separador móvel. Usar azul-escuro, turquesa e fundo claro. |
| `aplicacao/registo.py` | Gravar `dados/opcoes.json` por substituição de um temporário. Criar `dados/historico.sqlite` com data, origem, saída, tamanhos, perfil, objetivo, codificador, duração do processamento e notas. Permitir exportar CSV e limpar o histórico. |

Na primeira abertura seleciona **Telemóvel · reduzir 90 %**, dispositivo automático, verificação integral e opção de guardar apenas se a cópia for menor. Depois restaura preferências válidas. Q representa um valor interno de qualidade. A coluna AAC indica o limite em kbit/s.

| Perfil | Codec | Limite de imagem e cadência | Objetivo | AAC |
| --- | --- | --- | --- | --- |
| Telemóvel · reduzir 90 % | H.264 | 1080p, 30 fps | 10 % do tamanho | 128 |
| Equilibrado | H.264 | 1080p, fps de origem | Q 23 | 128 |
| Partilha · YouTube 720p | H.264 | 720p, 30 fps | Q 24 | 128 |
| Inteligente | HEVC | 1080p, fps de origem | Análise de amostras | 128 |
| Alta qualidade | HEVC | Origem | Q 21 | 192 |
| Arquivo | HEVC | Origem | Q 18 | 192 |
| Máxima redução | HEVC | 720p, 30 fps | Q 30 | 96 |
| Personalizado | H.264 inicial | Origem, ajustável | Q 23 inicial | 128 |

Percorre pastas sem seguir ligações. Ignora duplicados, `Comprimidos`, o destino escolhido, `.venv` e pastas `.lume-`. «Pré-visualizar» usa a entrada selecionada. «Comprimir» processa todas por ordem. Em caso de erro individual, comunica a causa e continua o lote. «Cancelar» termina o processo atual e interrompe a fila, preservando as cópias concluídas. «Limpar» só remove entradas da lista.

## 7. Implementar a comparação e a análise inteligente

- **Pré-visualização.** Codifica até seis segundos a partir de `0.40 × (duração − duração_do_excerto)`. Extrai duas imagens do mesmo instante, uma da origem e outra da cópia. Mostra-as em SDR com separador arrastável e permite reproduzir os excertos com FFplay. Estima o tamanho por proporção das durações. Apaga os temporários ao fechar.
- **Análise inteligente.** Experimenta Q 21, 25 e 30 sem áudio. Usa excertos de até 1,7 s com início a 18 % e 73 % da duração restante após descontar o excerto. Para vídeos com menos de cinco segundos, usa só o início. Compara com a referência na resolução de saída. Usa VMAF ou, quando indisponível, SSIM para todos os candidatos. Para cada Q soma os bytes e guarda a pior pontuação. Entre as opções com VMAF ≥ 93 ou SSIM ≥ 0,97 escolhe a mais pequena. Se nenhuma atingir o limiar, escolhe a melhor pontuação. O resultado não mede o detalhe perdido pela redução da resolução.

## 8. Testar antes de entregar

Cria `testes/testar.py` com `unittest` e `tempfile.TemporaryDirectory`. Usa `lavfi` com `testsrc2` e `sine` para produzir vídeos sintéticos, incluindo um MP4 com áudio e outro vertical HDR de 10 bits sem áudio. Guarda o SHA-256 dos originais e verifica-o após as operações. Usa `QT_QPA_PLATFORM=offscreen` nos testes de interface sem ecrã.

Executa o diagnóstico completo pelo `Testar.bat` ou, para obter um código de saída sem pausa, executa o comando seguinte.

```bat
ferramentas\python\python.exe -I -B preparar.py --testar
```

A versão de referência tem 21 testes da aplicação em `testes/testar.py` e oito verificações adicionais do repositório em `testes/repositorio.py`. Se reconstruíres a aplicação, cobre pelo menos estes cenários.

| Cenário | Resultado a demonstrar |
| --- | --- |
| Instalação sem Internet numa pasta limpa | Cria o ambiente, abre a janela, funciona no segundo arranque e deteta um componente alterado numa cópia de teste. |
| H.264 a 90 %, HEVC por MB, AV1 por qualidade | Os MP4 são legíveis. No vídeo sintético da referência, em CPU H.264, `abs(tamanho_final / tamanho_inicial - 0.10) < 0.035`. |
| Rotação, HDR, SDR e ausência de áudio | A orientação, as cores sinalizadas e a presença de áudio correspondem ao pedido. |
| Mesmo vídeo duas vezes, alvo inviável ou cancelamento | A cópia anterior e os originais mantêm as somas. Não ficam ficheiros incompletos no destino. |
| Pré-visualização, lote e histórico | A comparação mostra o mesmo instante. A fila responde ao cancelamento. O histórico identifica o codificador efetivo. |
| NVENC 13.1 pedido e 13.0 disponível, simulados | O segundo binário é testado e usado nas amostras e na conversão. Um novo teste após mudança de controlador volta a tentar o principal. |
| Codec incompatível, saída vazia ou falha da GPU | Não há falsos positivos. A falha de codificação permite recuperar com CPU. O cancelamento não desencadeia uma repetição. |
| Windows com NVIDIA disponível | Depois da sondagem positiva, processa um vídeo curto em H.264 e HEVC se suportados e confirma `h264_nvenc` ou `hevc_nvenc` no histórico. |

Se faltar uma GPU física, identifica os testes simulados e indica o que ficou por validar no equipamento. Para falhas de arranque consulta a consola e `dados/arranque.log`. Para falhas de conversão consulta `dados/lume.log`. Oculta caminhos pessoais antes de partilhar excertos.

## 9. Construir um único executável para Windows

Se acabaste de clonar o repositório, executa primeiro `Obter_ferramentas.bat`. O ZIP autónomo já traz as ferramentas.

O ZIP completo continua a ser o projeto editável. `Construir_EXE.bat` gera o ficheiro que se pode copiar sozinho para outro computador. Pode ser executado logo após a extração do pacote autónomo. O comando para automatizar esta tarefa a partir de outro ficheiro de comandos é `call Construir_EXE.bat --sem-pausa`. Verifica o código de saída antes de usar `dist\Lume.exe`.

### Se já tens os ficheiros

1. Fecha a cópia anterior de `dist\Lume.exe`. Executa `Construir_EXE.bat` em Windows x64, de preferência numa pasta local curta com cerca de 2 GB disponíveis. O processo usa o Python fornecido e os pacotes locais.
2. Aguarda a passagem pelas cinco fases de `construir.py`. O programa confirma as somas, cria um ambiente descartável, instala as dependências, gera o executável e testa-o. O registo da consola distingue uma falha de instalação de uma falha do teste final.
3. Copia apenas `dist\Lume.exe` para uma pasta vazia. Abre-o sem Internet e comprime um pequeno vídeo com áudio. Fecha, volta a abrir e confirma a persistência do histórico. Faz a sondagem de GPU separadamente porque o teste de construção usa o CPU.

### Se estás a recriar o projeto

- Prepara `Construir_EXE.bat` com a mesma lógica de diretório, aspas, fins de linha e tratamento de erros de `Iniciar.bat`. Invoca `".\ferramentas\python\python.exe" -I -B -u ".\construir.py"`. Mantém a consola aberta no fim, exceto quando for pedido `--sem-pausa`.
- Em `construir.py`, usa `preparar.check_files()` e um `TemporaryDirectory` dentro da pasta do projeto. Cria o ambiente temporário com `sys.executable -I -B -m venv` e instala ambos os ficheiros de requisitos com o Python desse ambiente, `--isolated`, `--no-index`, `--only-binary=:all:` e `--require-hashes`. Isola as variáveis de Python, Qt e pip e dirige `PYINSTALLER_CONFIG_DIR` para o diretório de trabalho.
- Executa `python -I -B -m PyInstaller --noconfirm --clean --distpath saida --workpath objetos Lume.spec` usando caminhos absolutos para o intérprete temporário, as duas subpastas temporárias e a especificação.
- Em `Lume.spec`, analisa `lume.py` com `Analysis`. Acrescenta depois as ferramentas de `ferramentas/ffmpeg/` e `ferramentas/nvenc13/` que constam do manifesto. Mantém os caminhos relativos e as DLL ao lado dos executáveis. Usa `BINARY` para EXE e DLL e `DATA` para avisos e licenças. Inclui os termos de Python, Qt, FFmpeg e PyInstaller. Usa `PYZ` e passa scripts, binários e dados diretamente a `EXE` com `name="Lume"`, `console=False`, `upx=False` e `exclude_binaries=False`. Omite `COLLECT`. Não incorpores as pastas de ferramentas de construção, os ambientes virtuais, os testes de desenvolvimento ou os dados pessoais.
- Usa o símbolo SVG `MARK` de `aplicacao/visual.py` para gerar `Lume.ico` em vários tamanhos entre 16 e 256 píxeis. Cria `versao.txt` no formato `VSVersionInfo` com o nome do produto, versão e idioma português de Portugal. Sincroniza a versão com `aplicacao/ambiente.py`.
- Em `aplicacao/ambiente.py` separa os caminhos. No executável, lê os recursos a partir de `sys._MEIPASS` e guarda os dados em `%LOCALAPPDATA%\Lume\dados`. Na versão Python usa a raiz do projeto e a respetiva subpasta `dados`. As definições continuam disponíveis depois de a pasta temporária do executável desaparecer.
- Antes de publicar, exige um único `saida\Lume.exe` e lança-o com `--verificar-exe` a partir de um diretório vazio. Usa um perfil temporário para os dados e deixa apenas as pastas do Windows no `PATH`. Em `aplicacao/autoteste.py` inicializa a janela sem a mostrar, confirma o SQLite, corre `-version` nas quatro ferramentas, cria uma amostra de vídeo com áudio e comprime-a em H.264 no CPU com verificação completa. Devolve um código de erro em caso de falha. Só usa `os.replace` para atualizar `dist\Lume.exe` após o teste ter terminado com êxito.
- Testa também a falha simulada de uma nova construção com uma cópia anterior no destino. Confirma que a anterior continua intacta. A construção não altera a `.venv` de trabalho.

A documentação do [PyInstaller sobre os caminhos em execução](https://pyinstaller.org/en/stable/runtime-information.html) e [sobre ficheiros de especificação](https://pyinstaller.org/en/stable/spec-files.html) descreve estes mecanismos. O executável criado localmente fica sem assinatura digital.

## 10. Separar o repositório dos pacotes de distribuição

Mantém sincronizados `README.md`, `README.pt-PT.md`, `CHANGELOG.md`, `LEIA-ME.txt` e este guia. A interface da aplicação é em português de Portugal. Usa termos reconhecíveis para os componentes externos. Mantém o nome e símbolo do Lume e os avisos de licença.

Usa o [script de distribuição](scripts/distribuir.py) a partir da raiz. A lista explícita `FILES` é também o inventário dos ficheiros que pertencem ao repositório. Ao introduzir código ou documentação, atualiza essa lista e os testes correspondentes. Não compactes a pasta de trabalho por inteiro.

```bat
ferramentas\python\python.exe -I -B testes\repositorio.py
Testar.bat --sem-pausa
ferramentas\python\python.exe -I -B scripts\distribuir.py --fonte
Construir_EXE.bat --sem-pausa
ferramentas\python\python.exe -I -B scripts\distribuir.py --release
```

| Resultado em `dist` | Conteúdo |
| --- | --- |
| `Lume-1.2.1-GitHub.zip` | Os ficheiros de `FILES` diretamente na raiz, incluindo `.github`, `.gitignore` e as capturas. A única entrada sob `ferramentas` é o manifesto. |
| `Lume.exe` | Aplicação autónoma que passou pelo ensaio da secção 9. |
| `Lume-1.2.1-Windows-x64.zip` | Código e ferramentas locais. A opção `--offline` gera apenas este ZIP depois de restaurar as ferramentas. |
| `Lume-1.2.1-Notices.zip` | Avisos, licenças e configurações dos fornecedores. |
| `SHA256SUMS.txt` | Somas do executável e dos dois ZIP de distribuição. |

### Revisão antes de publicar

1. Confirma que o ZIP do GitHub e o Git têm o mesmo inventário. A pasta `.github` inclui o fluxo de construção, os modelos de participação e a configuração de atualização das ações. Nunca distribuas `.git`, `dados`, `.venv`, a cache de transferências, vídeos pessoais, caminhos locais, credenciais ou registos.
2. Extrai o pacote autónomo para outra pasta com espaços e acentos. Em Windows, corre os testes sem rede e abre a aplicação. Confirma também que o executável funciona sozinho, mantém o histórico e conserva os originais.
3. Identifica os testes feitos num equipamento real, as simulações e as verificações ainda necessárias. Em caso de mudança de binários, revê as versões, hashes e as fontes em [THIRD_PARTY.md](THIRD_PARTY.md).
4. Para uma nova versão, mantém a etiqueta `vX.Y.Z` alinhada com `aplicacao/ambiente.py` e `versao.txt`. O fluxo [Windows x64](.github/workflows/windows.yml) gera artefactos em envios para `main` e `master` e em execuções manuais. O envio da etiqueta gera um rascunho após os testes. Segue o [guia de publicação](docs/PUBLICAR.md) para a revisão final.
