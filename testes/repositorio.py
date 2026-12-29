"""Testes sem rede dos ficheiros de origem e da preparação da distribuição."""

import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dependencias as deps
import distribuir as dist


class RepositoryTests(unittest.TestCase):
    def test_source_bundle(self):
        with tempfile.TemporaryDirectory() as work:
            z = Path(work) / dist.SOURCE
            dist.pack(z, dist.FILES)
            with ZipFile(z) as archive:
                included = archive.namelist()
                self.assertEqual(set(included), set(dist.FILES))
                self.assertEqual(len(included), len({n.casefold() for n in included}))
                self.assertIn(".github/workflows/windows.yml", included)
                self.assertIn(".gitignore", included)
                self.assertIn("README.md", included)
                self.assertIn("README.pt-PT.md", included)
                self.assertEqual(
                    [n for n in included if n.startswith("ferramentas/")],
                    ["ferramentas/SHA256.txt"],
                )
                for name in included:
                    self.assertFalse(
                        any(
                            n in Path(name).parts
                            for n in {
                                ".git",
                                "dados",
                                ".venv",
                                "dist",
                                "build",
                                "__pycache__",
                                "Comprimidos",
                            }
                        )
                    )
                    self.assertNotIn(
                        Path(name).suffix.lower(),
                        {
                            ".log",
                            ".exe",
                            ".whl",
                            ".zip",
                            ".dll",
                            ".sqlite",
                            ".mp4",
                            ".mov",
                            ".csv",
                        },
                    )

    def test_version(self):
        dist.version_check()
        with patch.dict(
            os.environ, {"GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "v0.0.0"}
        ):
            with self.assertRaises(ValueError):
                dist.version_check()

    def test_archive_hashes(self):
        plan = json.loads(deps.LOCK.read_text(encoding="utf-8"))
        hashes = deps.manifesto()
        for name in (
            "ffmpeg/ffmpeg.exe",
            "ffmpeg/ffplay.exe",
            "ffmpeg/ffprobe.exe",
            "nvenc13/ffmpeg.exe",
            "python/python.exe",
            "python/pythonw.exe",
        ):
            self.assertIn(name, hashes)
        for spec in [plan[k] for k in ("ffmpeg", "nvenc13", "python", "seven")] + list(
            plan["wheels"].values()
        ):
            self.assertRegex(spec["sha256"], r"^[a-f0-9]{64}$")
            self.assertTrue(spec["url"].startswith("https://"))
        self.assertEqual(
            set(plan["wheels"]),
            {n for n in hashes if n.startswith(("wheels/", "construcao/"))},
        )
        for name, wheel in plan["wheels"].items():
            self.assertEqual(hashes[name], wheel["sha256"])
            self.assertTrue(wheel["url"].endswith("/" + Path(name).name))
            req = (
                "requirements.txt"
                if name.startswith("wheels/")
                else "requirements-exe.txt"
            )
            self.assertIn(
                "sha256:" + hashes[name], (ROOT / req).read_text(encoding="utf-8")
            )

    def test_cache_integrity(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(deps.urllib.request, "urlopen") as network,
        ):
            src = Path(td) / "sample"
            src.write_bytes(b"ok")
            spec = {"sha256": hashlib.sha256(b"ok").hexdigest()}
            self.assertEqual(deps.obter(spec, src, offline=True), src)
            src.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                deps.obter(spec, src, offline=True)
            self.assertEqual(src.read_bytes(), b"bad")
            network.assert_not_called()

    def test_manifest_validation(self):
        with tempfile.TemporaryDirectory() as td, patch.object(deps, "TOOLS", Path(td)):
            manifest = Path(td) / "SHA256.txt"
            for name in (
                "ferramentas/python/../private",
                "../dados/file",
                "ferramentas/python/a:b",
            ):
                manifest.write_text("0" * 64 + "  " + name + "\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    deps.manifesto()
            line = "0" * 64 + "  ferramentas/python/a\n"
            manifest.write_text(line + line.replace("/a\n", "/A\n"), encoding="utf-8")
            with self.assertRaises(ValueError):
                deps.manifesto()

    def test_documentation_links(self):
        docs = [name for name in dist.FILES if name.endswith(".md")]
        for name in docs:
            path = ROOT / name
            s = path.read_text(encoding="utf-8")
            targets = re.findall(r'\]\(([^)]+)\)|(?:href|src)="([^"]+)"', s)
            for pair in targets:
                dest = (pair[0] or pair[1]).split("#", 1)[0]
                if dest and not dest.startswith(("https://", "mailto:")):
                    item = (path.parent / dest).resolve().relative_to(ROOT).as_posix()
                    self.assertIn(item, dist.FILES, f"{name} -> {dest}")
        for image in ("start", "queue", "result", "preview"):
            data = (ROOT / "docs" / "images" / (image + ".png")).read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_windows_assets(self):
        for name in dist.FILES:
            if name.endswith(".bat"):
                s = (ROOT / name).read_bytes()
                self.assertTrue(s.isascii())
                self.assertNotIn(b"\n", s.replace(b"\r\n", b""))
                self.assertIn(b'pushd "%~dp0"', s)
        workflow = (ROOT / ".github/workflows/windows.yml").read_text(encoding="utf-8")
        pins = re.findall(r"uses:\s+(\S+)", workflow)
        self.assertGreaterEqual(len(pins), 3)
        for pin in pins:
            self.assertRegex(pin, r"^actions/[\w-]+@[0-9a-f]{40}$")
        self.assertNotIn("pull_request_target", workflow)
        self.assertIn("--draft", workflow)
        self.assertIn("--verify-tag", workflow)

    def test_integrity_failure_preserves_previous_package(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "release.zip"
            dest.write_bytes(b"previous")
            with self.assertRaises(ValueError):
                dist.pack(dest, ["LICENSE"], expected={"LICENSE": "0" * 64})
            self.assertEqual(dest.read_bytes(), b"previous")

    def test_release_sem_ferramentas(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / "Lume.exe").write_bytes(b"MZteste")
            with patch.object(dist, "pack") as pack, patch.object(dist, "sha", return_value="0" * 64):
                dist.release(out)
            self.assertEqual(pack.call_args_list[0].args, (out / dist.SOURCE, dist.FILES))
            self.assertTrue(all(not n.endswith((".dll", ".exe", ".whl", ".7z"))
                                for n in pack.call_args_list[1].args[1]))

    def test_manifesto_de_arranque(self):
        plan = json.loads(deps.LOCK.read_text(encoding="utf-8"))
        for nome in ("seven", "ffmpeg", "nvenc13"):
            self.assertGreater(plan[nome]["size"], 0)
            self.assertTrue(plan[nome]["url"].startswith("https://github.com/"))
        fluxo = (ROOT / ".github/workflows/windows.yml").read_text(encoding="utf-8")
        self.assertIn("dist/Lume-*-GitHub.zip", fluxo)
        self.assertNotIn("-Windows-x64.zip", fluxo)
        self.assertIn("aplicacao/componentes.py", dist.FILES)
        self.assertIn("aplicacao/preparacao.py", dist.FILES)


if __name__ == "__main__":
    unittest.main(verbosity=2)
