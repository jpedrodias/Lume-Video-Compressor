"""Materializa os ficheiros da distribuição a partir de arquivos com SHA-256 fixo."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "ferramentas"
LOCK = Path(__file__).with_name("dependencias.json")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def manifesto():
    expected = {}
    seen = set()
    for line in (TOOLS / "SHA256.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if not name.startswith("ferramentas/") or "\\" in name or ":" in name:
            raise ValueError(f"Caminho inválido {name}")
        rel = name.split("/", 1)[1]
        if (
            rel.split("/")[0]
            not in {"python", "ffmpeg", "nvenc13", "wheels", "construcao"}
            or any(part in {"", ".", ".."} for part in rel.split("/"))
            or rel.casefold() in seen
            or len(digest) != 64
            or len(bytes.fromhex(digest)) != 32
        ):
            raise ValueError(name)
        seen.add(rel.casefold())
        expected[rel] = digest
    if not expected:
        raise ValueError("Manifesto vazio.")
    return expected


def obter(spec, target, offline=False):
    if target.is_file() and sha(target) == spec["sha256"]:
        return target
    if offline:
        raise ValueError(
            f"Arquivo em falta ou inválido na cache local. Verifique {target.name}."
        )
    if target.exists():
        raise ValueError(f"SHA-256 inesperado no arquivo em cache {target.name}.")
    print(f"A obter {target.name}...", flush=True)
    for url in dict.fromkeys([spec["url"], spec.get("mirror", spec["url"])]):
        if not url.startswith("https://"):
            raise ValueError("Apenas se aceitam origens HTTPS.")
        for attempt in range(3):
            temp = None
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": "Lume-Setup/1.2.1"}
                )
                with tempfile.NamedTemporaryFile(
                    dir=target.parent, delete=False
                ) as out:
                    temp = Path(out.name)
                    with urllib.request.urlopen(req, timeout=120) as response:
                        if not response.url.startswith("https://"):
                            raise ValueError("Redirecionamento sem HTTPS.")
                        shutil.copyfileobj(response, out, length=1024 * 1024)
                if sha(temp) != spec["sha256"]:
                    raise ValueError(
                        f"SHA-256 inesperado para {target.name}. Operação interrompida."
                    )
                temp.replace(target)
                return target
            except (OSError, urllib.error.URLError) as exc:
                print(f"Tentativa {attempt + 1} sem êxito. {exc}")
                time.sleep(2**attempt)
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
    raise RuntimeError(f"Não foi possível obter {target.name}.")


def montar(stage, cache, offline, expected):
    plan = json.loads(LOCK.read_text(encoding="utf-8"))
    wheel_names = {n for n in expected if n.startswith(("wheels/", "construcao/"))}
    if set(plan["wheels"]) != wheel_names:
        raise ValueError("Os wheels e o manifesto não coincidem.")
    python = obter(plan["python"], cache / "python.zip", offline)
    with ZipFile(python) as z:
        for name in expected:
            if name.startswith("python/"):
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with z.open("tools/" + name[7:]) as src, path.open("xb") as dst:
                    shutil.copyfileobj(src, dst)

    if os.name == "nt":
        extractor = obter(plan["seven"], cache / "7zr.exe", offline)
    else:
        # Só para testar a reconstrução fora do Windows.
        extractor = shutil.which("7zr") or shutil.which("7z")
        if not extractor:
            raise RuntimeError("Instale o 7-Zip no ambiente de testes.")
    for kind in ("ffmpeg", "nvenc13"):
        spec = plan[kind]
        archive = obter(spec, cache / spec["url"].rsplit("/", 1)[1], offline)
        folder = stage / ("extracao-" + kind)
        subprocess.run(
            [str(extractor), "x", "-y", "-bso0", f"-o{folder}", str(archive)],
            check=True,
        )
        source = folder / archive.stem
        (stage / kind).mkdir()
        for name in expected:
            if not name.startswith(kind + "/"):
                continue
            filename = PurePosixPath(name).name
            origin = source if filename in {"LICENSE", "README.txt"} else source / "bin"
            shutil.copyfile(origin / filename, stage / name)

    for name in sorted(wheel_names):
        spec = plan["wheels"][name]
        if spec["sha256"] != expected[name]:
            raise ValueError(name)
        item = obter(spec, cache / Path(name).name, offline)
        (stage / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(item, stage / name)


def instalar(cache, offline=False):
    expected = manifesto()
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".lume-setup-", dir=ROOT) as folder:
        stage = Path(folder)
        montar(stage, cache.resolve(), offline, expected)
        print(f"A verificar {len(expected)} ficheiros antes de os instalar...")
        for name, digest in expected.items():
            src = stage / name
            dst = TOOLS / name
            if src.resolve() != src or dst.resolve() != dst or sha(src) != digest:
                raise ValueError(
                    f"Componente inválido ou redirecionado. Verifique {name}."
                )
        for name in expected:
            dst = TOOLS / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / name, dst)
    print("Ferramentas verificadas e instaladas.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Diretório dos arquivos de origem.")
    parser.add_argument(
        "--offline", action="store_true", help="Usar só os arquivos da cache."
    )
    args = parser.parse_args()
    if args.offline and not args.cache:
        parser.error("--offline exige --cache")
    if args.cache:
        instalar(args.cache, args.offline)
    else:
        with tempfile.TemporaryDirectory(prefix="lume-cache-") as directory:
            instalar(Path(directory))


if __name__ == "__main__":
    main()
