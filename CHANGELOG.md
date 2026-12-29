# Changelog · Histórico de versões

## 1.3.0 · Preparação das ferramentas / Video tool setup

**Português**

- O executável pede autorização para obter o FFmpeg e permite importar uma pasta local. Verifica os ficheiros por SHA-256 e permite reparar instalações incompletas.
- A compatibilidade com NVENC 13.0 é opcional. O EXE e os ZIP da Release deixam de incluir ferramentas de vídeo. O ZIP de código-fonte substitui o ZIP autónomo na publicação.

**English**

- The executable asks before downloading FFmpeg, supports offline folder import, verifies SHA-256 hashes and offers repairs for incomplete installations.
- NVENC 13.0 compatibility is optional. The executable and release archives exclude video tools. Releases now include the source ZIP in place of the offline bundle.

## 1.2.1 · GitHub edition

**English**

- Added English and Portuguese guides, screenshots from a synthetic video batch and instructions for contributors.
- Separated the source archive from the offline Windows bundle. `Obter_ferramentas.bat` restores the pinned components and checks their SHA-256 digests.
- Added Windows builds, automated tests, release checksums and draft GitHub Releases. Included scripts for assembling the same files locally.
- Added the GPL-3.0-only licence for Lume and a separate list of third-party sources and notices.

**Português**

- Documentação em inglês e português, capturas de uma conversão com vídeos sintéticos e instruções para quem quiser contribuir.
- Código-fonte separado do pacote autónomo para Windows. `Obter_ferramentas.bat` recupera as versões fixadas e verifica as somas SHA-256.
- Construção em Windows, testes automáticos, somas de integridade e rascunhos no GitHub Releases. Os mesmos ficheiros podem ser preparados localmente.
- Licença GPL-3.0-only para o Lume e identificação separada das fontes e licenças de terceiros.

## 1.2 · Single executable / Executável único

- `Construir_EXE.bat` builds and tests `dist\Lume.exe` with PyInstaller.
- O executável guarda as opções e o histórico em `%LOCALAPPDATA%\Lume\dados` e mantém-nos entre arranques.

## 1.1 · GPU compatibility / Compatibilidade gráfica

- Added per-codec detection, GPU priority for percentage targets and a second FFmpeg build for NVENC 13.0.
- O diagnóstico passou a identificar o erro de cada combinação. Uma falha da GPU durante a codificação permite repetir o trabalho no CPU.

## 1.0 · First Windows package / Primeiro pacote para Windows

- Local MP4 compression with queueing, presets, a comparison slider and a portable Python environment.
- Compressão por tamanho, percentagem ou qualidade, análise de amostras e histórico local.
