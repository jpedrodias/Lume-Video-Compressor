<p align="center">
  <img src="docs/images/lume.svg" width="72" alt="Logótipo do Lume">
</p>
<h1 align="center">Lume</h1>
<p align="center"><strong>Vídeos mais pequenos. As mesmas memórias.</strong></p>
<p align="center">
  <a href="README.md">English</a> · <strong>Português (Portugal)</strong> ·
  <a href="CHANGELOG.md">Novidades</a> · <a href="CONTRIBUTING.md">Contribuir</a>
</p>

O Lume cria cópias MP4 mais pequenas dos vídeos do telemóvel. Podes escolher o tamanho, comparar um excerto e comprimir uma pasta inteira. Os vídeos ficam no teu computador. Após a preparação, a aplicação funciona sem Internet, sem conta, publicidade ou telemetria.

**Windows 10 22H2 ou 11 · x64 · Interface em português · CPU ou GPU**

![Três conversões concluídas com os tamanhos, a redução e o codificador utilizado](docs/images/result.png)

*Neste teste com três vídeos sintéticos, o total passou de 48,3 MB para cerca de 4,8 MB com H.264 no CPU. A redução de 90 % é um objetivo. A compressão tem perdas e o resultado depende de cada gravação.*

## Obter o Lume

Na página do repositório, abre **Releases** e escolhe a versão mais recente. Se ainda não houver uma versão publicada, podes começar pelo código-fonte.

| O que pretendes | Como começar |
| --- | --- |
| Um só programa | Descarrega **`Lume.exe`** e abre-o numa pasta local. Dispensa a instalação de Python. |
| O projeto editável | Extrai o ficheiro terminado em **`GitHub.zip`** e segue as instruções para o código-fonte. |
| O código do GitHub, incluindo a opção **Code → Download ZIP** | Extrai ou clona o projeto. Executa `Obter_ferramentas.bat` uma vez com Internet. Depois usa `Iniciar.bat`. |

No primeiro arranque, **Descarregar e instalar** obtém o FFmpeg 9.1, FFprobe e FFplay do GitHub de Gyan e o extrator temporário 7zr (63,3 MB no total). **Usar pasta** importa uma cópia já extraída sem Internet. **Cancelar** fecha a preparação sem descarregar. O Lume verifica as somas SHA-256 em cada arranque e pede autorização para reparar ficheiros em falta ou danificados. As ferramentas ficam em `%LOCALAPPDATA%\Lume\ferramentas`.

Se o controlador precisar de NVENC 13.0, o Lume pede autorização separada para obter o pacote opcional 8.1.1 (34,3 MB com o 7zr). Podes recusar e continuar com outro codificador. Consulta os [pacotes e origens](THIRD_PARTY.md).

Os executáveis não têm assinatura digital. Podes comparar o SHA-256 do ficheiro descarregado com o valor indicado em `SHA256SUMS.txt` na mesma versão. O executável extrai os componentes para uma pasta temporária ao arrancar, pelo que a janela pode demorar alguns segundos a abrir. A aceleração gráfica usa o controlador instalado no computador.

## Comprimir o primeiro vídeo

1. Arrasta um vídeo para a janela ou escolhe **Adicionar vídeos**. O botão **Pasta** percorre também as subpastas.
2. Mantém **Telemóvel · reduzir 90 %** para tentares obter uma cópia com um décimo do tamanho, até 1080p e 30 fps. Para cumprir um limite de envio, deixa alguma margem ou seleciona o CPU para usar duas passagens em H.264 ou HEVC.
3. Escolhe **Pré-visualizar**. Arrasta o separador para comparar o mesmo fotograma e reproduz os dois excertos. Se perderes demasiado detalhe, experimenta 75 % ou **Alta qualidade**.
4. Clica em **Comprimir** para processar a fila. A cópia fica na subpasta `Comprimidos` junto ao original, salvo se escolheres outro destino.

O Lume mantém os originais e acrescenta um número quando o nome de destino já existe. Por predefinição, verifica toda a cópia e só a guarda se ocupar menos espaço.

<details>
<summary>Ver o ecrã inicial, a fila e a comparação</summary>

### Escolher os ficheiros

![Ecrã inicial com a área de arrastamento e as definições](docs/images/start.png)

### Rever a fila

![Três vídeos sintéticos e estimativa de tamanho](docs/images/queue.png)

### Comparar o mesmo instante

![Comparação de um fractal sintético com o separador ao centro](docs/images/preview.png)

</details>

## Escolher o codificador

| Objetivo | Sugestão |
| --- | --- |
| Facilitar a reprodução noutros equipamentos | H.264 / AVC com áudio AAC |
| Conservar mais detalhe | **Alta qualidade** ou **Arquivo**, ambos em HEVC e com perdas |
| Comparar automaticamente o tamanho e a qualidade | **Inteligente** experimenta excertos com VMAF ou SSIM |
| Controlar o espaço ocupado por várias cópias | Percentagem ou tamanho em MB, aplicados a cada vídeo |
| Experimentar um formato mais recente | AV1, se o aparelho de destino for compatível |

**Testar GPU** faz pequenas codificações reais com NVIDIA NVENC, Intel Quick Sync e AMD AMF. O modo automático tenta estas tecnologias por ordem e recorre ao CPU se necessário. O suporte depende do codec, da resolução e da profundidade de cor. Um teste a 8 bits não garante suporte HDR. O modo de compatibilidade NVIDIA permite testar NVENC 13.0 quando o FFmpeg principal pede 13.1. Consulta o **Histórico** para saber qual foi o codificador utilizado.

O Lume inclui a primeira faixa de vídeo e, se existir, a primeira faixa de áudio em AAC mono ou estéreo. Exclui as restantes faixas, legendas, capítulos e metadados dinâmicos Dolby Vision. Confirma a cor e o som das gravações importantes. O [guia completo](LEIA-ME.txt) explica o tratamento de HDR e as limitações.

## Construir o executável

Usa uma pasta local curta com permissão de escrita no Windows x64. Reserva cerca de 2 GB livres além do projeto extraído e do espaço para os vídeos. Abre a Linha de Comandos na raiz do repositório e executa por ordem.

```bat
Obter_ferramentas.bat
Testar.bat
Construir_EXE.bat
```

O primeiro comando obtém os pacotes com versões fixas e verifica as somas de integridade. Os dois seguintes funcionam sem Internet. A construção usa um ambiente isolado e o PyInstaller. Após uma conversão de teste bem-sucedida, o programa fica em `dist\Lume.exe`. Para executar diretamente o código Python, usa `Iniciar.bat`.

Para manter o projeto, consulta o [guia de desenvolvimento](AGENTS.md) e o [guia de publicação no GitHub](docs/PUBLICAR.md).

## Privacidade e licença

As preferências, os caminhos dos ficheiros, os registos e o histórico ficam em `dados\` na versão Python ou em `%LOCALAPPDATA%\Lume\dados` no executável. Oculta os caminhos antes de [comunicar problemas](SECURITY.md). Limpar a fila mantém os vídeos no disco.

O código próprio do Lume é distribuído sob a licença [GPL-3.0-only](LICENSE). Consulta os [componentes de terceiros e respetivo código-fonte](THIRD_PARTY.md) para conhecer as licenças de Python, Qt, FFmpeg e das ferramentas de construção.
