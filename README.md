<p align="center">
  <img src="docs/images/lume.svg" width="72" alt="Lume logo">
</p>
<h1 align="center">Lume</h1>
<p align="center"><strong>Smaller videos. Same memories.</strong></p>
<p align="center">
  <strong>English</strong> · <a href="README.pt-PT.md">Português (Portugal)</a> ·
  <a href="CHANGELOG.md">Changelog</a> · <a href="CONTRIBUTING.md">Contribute</a>
</p>

Lume turns phone recordings into smaller MP4 files on your Windows PC. Pick a size, compare a short preview, then compress a whole folder. Videos stay on your computer. After setup the app works offline, with no account, ads or telemetry.

**Windows 10 22H2 / 11 · x64 · Portuguese interface · CPU or GPU**

![Three finished conversions in Lume showing input and output sizes, reduction and encoder](docs/images/result.png)

*In this run, three synthetic clips went from 48.3 MB to about 4.8 MB using H.264 on the CPU. Results depend on the footage. The 90% preset is a target, and compression is lossy.*

## Get Lume

Open **Releases** on the repository page and choose the latest published Windows build. If the first release is still pending, follow the source instructions below.

| What you want | What to use |
| --- | --- |
| A single app | Download **`Lume.exe`**. Run it from a local folder. No Python installation is needed. |
| An editable project | Extract the **`GitHub.zip`** release asset and follow the source instructions below. |
| The GitHub source tree, including **Code → Download ZIP** | Extract or clone it. Run `Obter_ferramentas.bat` once with Internet access, then `Iniciar.bat`. |

On first launch, **Descarregar e instalar** downloads FFmpeg 9.1, FFprobe and FFplay from Gyan's GitHub release and a temporary 7zr extractor (63.3 MB total). **Usar pasta** imports an extracted copy instead. **Cancelar** closes setup without downloading. Lume checks SHA-256 hashes at startup and prompts for repairs when necessary. The tools stay in `%LOCALAPPDATA%\Lume\ferramentas`.

If a driver needs NVENC 13.0 compatibility, Lume asks separately before downloading the optional 8.1.1 package (34.3 MB including 7zr). You can decline and use another encoder. See [pinned packages and sources](THIRD_PARTY.md).

Builds are unsigned. You can compare the SHA-256 of your download with `SHA256SUMS.txt` in the same release. The single-file app unpacks its components temporarily at startup, which can take a few seconds. The GPU uses the driver already on your PC.

## Compress your first video

1. Drag a clip into the window or use **Adicionar vídeos**. Choose **Pasta** to scan a folder and its subfolders.
2. Keep **Telemóvel · reduzir 90 %** to aim for one tenth of the original size, up to 1080p and 30 fps. For a strict upload limit, leave some headroom or select the CPU for two-pass H.264 or HEVC.
3. Click **Pré-visualizar**. Drag the divider to compare the same frame and play both clips. If fine detail suffers, try 75% or **Alta qualidade**.
4. Click **Comprimir** to process the queue. Each copy goes into a `Comprimidos` subfolder beside its original unless you select another destination.

Originals are preserved. Existing output names get a number. Lume checks the result and, by default, keeps a copy only when it is smaller.

<details>
<summary>See the start screen, queue and comparison</summary>

### Choose your files

![Lume start screen showing the drop area and compression settings](docs/images/start.png)

### Review the queue

![Three synthetic videos and an estimated target size](docs/images/queue.png)

### Compare one frame

![Before and after view of a synthetic fractal divided by the preview slider](docs/images/preview.png)

</details>

## Choose an encoder

| Goal | Suggested starting point |
| --- | --- |
| Share broadly | H.264 / AVC with AAC audio |
| Keep more detail | **Alta qualidade** or **Arquivo**, both HEVC and still lossy |
| Compare size and quality automatically | **Inteligente** checks short samples with VMAF or SSIM |
| Reduce a batch to a target size | Percentage or decimal MB, applied separately to each video |
| Try a newer format | AV1, if the playback devices support it |

**Testar GPU** performs real test encodes for NVIDIA NVENC, Intel Quick Sync and AMD AMF. Automatic mode tries them in that order before falling back to the CPU. Hardware support varies by codec, resolution and colour depth. A successful 8-bit test does not guarantee HDR support. The NVIDIA compatibility path handles drivers reporting NVENC 13.0 when the primary FFmpeg requests 13.1. **Histórico** shows the encoder actually used.

Lume keeps the first video stream and, when present, the first audio stream, encoded to mono or stereo AAC. Additional tracks, subtitles, chapters and dynamic Dolby Vision metadata are omitted. Review colour and audio before archiving anything important. See the [detailed Portuguese guide](LEIA-ME.txt) for HDR and file limits.

## Build from source

Use a short, writable folder on Windows x64. Allow about 2 GB of free workspace beyond the extracted project, plus room for your videos. From `cmd.exe` in the repository root, run the commands in order.

```bat
Obter_ferramentas.bat
Testar.bat
Construir_EXE.bat
```

The first command downloads pinned archives and checks hashes. The next two work offline. The builder creates an isolated environment, packages the app with PyInstaller, runs a short conversion and places a successful build in `dist\Lume.exe`. To run the source directly, use `Iniciar.bat`. The [build guide](AGENTS.md) explains the layout.

## Privacy and licensing

Settings, file paths, logs and history stay in `dados\` for the Python version and `%LOCALAPPDATA%\Lume\dados` for the executable. Redact paths before [reporting problems](SECURITY.md). Clearing the queue leaves videos untouched.

Lume's own code is licensed under [GPL-3.0-only](LICENSE). See [third-party components and corresponding sources](THIRD_PARTY.md) for Python, Qt, FFmpeg and the build tools.
