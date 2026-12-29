# Third-party components · Componentes de terceiros

Lume's original code and documentation are offered under [GPL-3.0-only](LICENSE). Third-party software retains its own terms. This inventory covers the executable, the development environment and separately installed tools. The source repository contains the program, its icon, screenshots, manifests and licence texts. The executable includes Python and Qt. FFmpeg, FFprobe, FFplay and 7zr are excluded from the executable and release archives. With explicit consent, Lume downloads the pinned archives from the providers on GitHub. It can also import the extracted video tools without network access.

The [download lock](scripts/dependencias.json) records the package URLs and SHA-256 digests. The [file manifest](ferramentas/SHA256.txt) records the expected files after extraction. [COMPONENTES.txt](licencas/COMPONENTES.txt) includes further notices in Portuguese.

## Runtime sources and notices

| Component | Origin and source | Files in a prepared development copy |
| --- | --- | --- |
| CPython 3.13.17 x64 | [NuGet distribution](https://www.nuget.org/packages/python/3.13.17) · [CPython source](https://github.com/python/cpython/tree/v3.13.17) · [pip 26.2.2](https://github.com/pypa/pip/tree/26.2.2) | `ferramentas/python/LICENSE.txt` and bundled ensurepip wheel |
| PySide6 Essentials / Shiboken6 6.10.3 | [PySide6](https://pypi.org/project/PySide6-Essentials/6.10.3/) · [Shiboken6](https://pypi.org/project/shiboken6/6.10.3/) · [PySide6 and Shiboken6 source ZIP](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.3-src/pyside-setup-everywhere-src-6.10.3.zip) · [binding sources](https://code.qt.io/cgit/pyside/pyside-setup.git/?h=6.10.3) | Unmodified wheels, metadata and notices in `ferramentas/wheels` |
| Qt 6.10.3 | [Full Qt 6.10.3 source ZIP](https://download.qt.io/archive/qt/6.10/6.10.3/single/qt-everywhere-src-6.10.3.zip) · [Qt source archive](https://download.qt.io/archive/qt/6.10/6.10.3/submodules/) · [Qt Base](https://download.qt.io/archive/qt/6.10/6.10.3/submodules/qtbase-everywhere-src-6.10.3.tar.xz) · [SVG](https://download.qt.io/archive/qt/6.10/6.10.3/submodules/qtsvg-everywhere-src-6.10.3.tar.xz) · [image formats](https://download.qt.io/archive/qt/6.10/6.10.3/submodules/qtimageformats-everywhere-src-6.10.3.tar.xz) | Qt libraries are loaded dynamically. See [LGPL v3](licencas/LGPL-3) and [GPL v3](licencas/GPL-3). |
| FFmpeg, FFprobe, FFplay 9.1 full shared, Gyan Doshi | [Windows build](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) · [FFmpeg source at 74e4393595](https://github.com/FFmpeg/FFmpeg/archive/74e4393595cf2b5857f0da925c4e0dd74ea306e5.tar.gz) | `ferramentas/ffmpeg/README.txt` contains the upstream configuration and library inventory. `LICENSE` contains GPL v3. |
| FFmpeg 8.1.1 Essentials, Gyan Doshi | [Windows build](https://github.com/GyanD/codexffmpeg/releases/tag/8.1.1) · [FFmpeg source at 239f2c733d](https://github.com/FFmpeg/FFmpeg/archive/239f2c733de417201d7ad3b3b8b0d9b63285b2b1.tar.gz) | `ferramentas/nvenc13/README.txt` and `LICENSE`. This static executable handles NVENC 13.0 compatibility. |

Lume invokes FFmpeg, FFprobe and FFplay as separate processes. The vendor binaries are unmodified. Lume stores video tools under `%LOCALAPPDATA%\Lume\ferramentas` and checks their hashes before use. The NVENC 13.0 package is optional and requested only after an API mismatch. GPU drivers are supplied by the device vendor. The Qt components can be replaced in a development copy by rebuilding from reviewed wheels with updated hashes. The corresponding build inputs and instructions are in [AGENTS.md](AGENTS.md) and [Lume.spec](Lume.spec).

## Build tools

- [7-Zip 26.06](https://github.com/ip7z/7zip/releases/tag/26.06) supplies `7zr.exe` for initial extraction on Windows. The utility is downloaded temporarily during approved setup and excluded from the release assets.
- [PyInstaller 6.22.3](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3) supplies the executable bootloader. Read the [licence and bootloader exception](licencas/PyInstaller.txt).
- [altgraph](https://pypi.org/project/altgraph/0.17.5/), [packaging](https://pypi.org/project/packaging/26.4/), [pefile](https://pypi.org/project/pefile/2024.8.26/), [PyInstaller hooks](https://pypi.org/project/pyinstaller-hooks-contrib/2026.11/), [pywin32-ctypes](https://pypi.org/project/pywin32-ctypes/0.2.3/) and [setuptools](https://pypi.org/project/setuptools/84.2.1/) are listed in [requirements-exe.txt](requirements-exe.txt). Their original notices accompany the wheels in `ferramentas/construcao`.

## Before distributing binary builds

The local `--offline` option produces a development copy containing the tools. Do not upload it as a release asset. For any redistribution of binaries, keep the matching source tag, licence texts, notices, build details and access to complete corresponding source available with each published binary. The FFmpeg links above identify the core projects. The linked upstream archives alone do not include every external library or the vendor's build scripts. Check the actual binary inventory and arrange the relevant source files, including third-party libraries and build scripts, before publishing a draft. See [FFmpeg licensing](https://ffmpeg.org/legal.html), [Qt licensing](https://www.qt.io/licensing/open-source-lgpl-obligations) and [PyInstaller licensing](https://pyinstaller.org/en/stable/license.html).

## Nota em português

Os componentes externos mantêm as licenças dos respetivos autores. O pacote de avisos contém os textos das licenças e os dados de compilação fornecidos pelos distribuidores. Antes de publicar os binários, confirma a disponibilidade do código-fonte correspondente às versões distribuídas, incluindo bibliotecas externas e instruções de compilação. O [guia de publicação](docs/PUBLICAR.md) descreve a revisão do rascunho.
