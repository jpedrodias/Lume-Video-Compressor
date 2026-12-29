"""Diagnóstico sem rede. Cria apenas vídeos sintéticos numa pasta temporária."""

import csv
import hashlib
import logging
import os
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aplicacao.media import Cancelled, MediaError, Options, tool
from aplicacao.motor import Hardware, Processor, Runner, frame, inputs, measure, probe
from aplicacao.registo import Archive


def sample(path, runner, hdr=False):
    args = [
        tool("ffmpeg"),
        "-nostdin",
        "-hide_banner",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=240x426:r=50:duration=1.6"
        if hdr
        else "testsrc2=s=480x270:r=30:duration=3.1",
    ]
    if hdr:
        args += [
            "-pix_fmt",
            "yuv420p10le",
            "-color_primaries",
            "bt2020",
            "-colorspace",
            "bt2020nc",
            "-color_trc",
            "smpte2084",
            "-c:v",
            "libx265",
            "-x265-params",
            "log-level=error:pools=2:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc",
        ]
    else:
        args += [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=48000:duration=3.1",
            "-c:a",
            "aac",
            "-c:v",
            "libx264",
        ]
    runner.run(
        [
            *args,
            "-preset",
            "ultrafast",
            "-crf",
            "11",
            "-metadata",
            "creation_time=2025-01-02T03:04:05Z",
            path,
        ],
        timeout=90,
    )
    return probe(path, runner)


class LumeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="teste-lume-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name).resolve()
        cls.src = sample(cls.folder / "Gravação de férias & sol.mp4", Runner())
        cls.digest = hashlib.sha256(cls.src.path.read_bytes()).digest()

    def setUp(self):
        self.runner = Runner()
        self.engine = Processor(Hardware(), self.runner)
        self.opts = Options(device="cpu", skip_larger=False)

    def tearDown(self):
        self.assertEqual(
            self.digest, hashlib.sha256(self.src.path.read_bytes()).digest()
        )
        self.assertFalse(any(self.folder.rglob(".lume-*")))

    def test_01_ferramentas(self):
        for name in ("ffmpeg", "ffprobe", "ffplay"):
            binary = tool(name)
            if os.name == "nt":
                self.assertEqual(Path(binary).parent, ROOT / "ferramentas" / "ffmpeg")
            out, _ = self.runner.run([binary, "-version"], timeout=25, capture=True)
            self.assertIn(name.encode(), out.lower())
        self.assertEqual(self.src.audio, "aac")
        self.assertIn(b"PNG", frame(self.src, self.runner)[:6])
        self.assertGreater(self.src.size, 50000)

    def test_02_percentagem_h264_e_nomes(self):
        opts = replace(self.opts, mode="percent", percent=90)
        result = self.engine.process(self.src, opts)
        self.assertTrue(result.path.is_file())
        self.assertLess(abs(result.size / self.src.size - 0.1), 0.035)
        encoded = probe(result.path, self.runner)
        self.assertEqual(encoded.created, self.src.created)
        self.assertLess(abs(encoded.mtime_ns - self.src.mtime_ns), 2_000_000_000)
        self.assertEqual(encoded.audio, self.src.audio)
        before = result.path.read_bytes()
        duplicate = self.engine.process(self.src, opts)
        self.assertNotEqual(result.path, duplicate.path)
        self.assertEqual(before, result.path.read_bytes())

    def test_03_tamanho_hevc(self):
        opts = replace(self.opts, mode="size", mb=0.2, codec="hevc")
        result = self.engine.process(self.src, opts)
        self.assertTrue(130000 < result.size < 260000)
        self.assertEqual(probe(result.path, self.runner).codec, "hevc")

    def test_04_av1(self):
        result = self.engine.process(
            self.src, replace(self.opts, codec="av1", limit=180)
        )
        self.assertEqual(probe(result.path, self.runner).codec, "av1")

    def test_05_vertical(self):
        f = self.folder / "rodado.mp4"
        self.runner.run(
            [
                tool("ffmpeg"),
                "-v",
                "error",
                "-display_rotation:v:0",
                "90",
                "-i",
                self.src.path,
                "-c",
                "copy",
                f,
            ],
            timeout=30,
        )
        v = probe(f, self.runner)
        self.assertEqual((v.width, v.height), (270, 480))
        result = self.engine.process(v, replace(self.opts, limit=180, fps=25))
        out = probe(result.path, self.runner)
        self.assertEqual((out.width, out.height), (180, 320))
        self.assertAlmostEqual(out.fps, 25, delta=0.2)
        self.assertEqual(out.rotation, 0)

    def test_06_hdr_e_sem_audio(self):
        v = sample(self.folder / "hdr.mp4", self.runner, True)
        self.assertTrue(v.hdr and not v.audio)
        for codec in ("hevc", "h264"):
            result = self.engine.process(v, replace(self.opts, codec=codec, fps=25))
            out = probe(result.path, self.runner)
            self.assertFalse(out.audio)
            self.assertEqual(out.hdr, codec == "hevc")

    def test_07_comparacao_e_analise(self):
        with tempfile.TemporaryDirectory(dir=self.folder) as temp:
            preview = self.engine.process(
                self.src, replace(self.opts, mode="smart"), temp
            )
            self.assertTrue("VMAF" in preview.note or "SSIM" in preview.note)
            self.assertTrue(preview.after and preview.before)
            self.assertGreater(preview.estimate, 0)
            ssim = measure(
                self.src,
                self.opts,
                preview.path,
                0,
                self.src.duration,
                self.runner,
                False,
            )
            self.assertTrue(0.5 < ssim <= 1)

    def test_08_cancelar(self):
        def stop():
            time.sleep(0.25)
            self.runner.cancel()

        job = threading.Thread(target=stop)
        job.start()
        try:
            with self.assertRaises(Cancelled):
                self.runner.run(
                    [
                        tool("ffmpeg"),
                        "-v",
                        "error",
                        "-re",
                        "-f",
                        "lavfi",
                        "-i",
                        "testsrc2=s=160x90:r=25:duration=6",
                        "-f",
                        "null",
                        "-",
                    ],
                    timeout=15,
                )
        finally:
            job.join()
        dest = self.folder / "cancelar"
        with self.assertRaises(Cancelled):
            self.engine.process(self.src, replace(self.opts, destination=str(dest)))
        self.assertFalse(dest.exists())

    def test_09_limites_e_falhas(self):
        with self.assertRaises(MediaError):
            replace(self.opts, mode="size", mb=0.001).rates(self.src)
        with self.assertRaises(MediaError):
            replace(self.opts, mode="size", mb=900).rates(self.src)
        altered = replace(self.src, size=1)
        with self.assertRaises(MediaError):
            self.engine.process(altered, self.opts)
        f = self.folder / "danificado.mp4"
        f.write_bytes(b"mp4 danificado")
        with self.assertRaises(MediaError):
            probe(f, self.runner)
        source = self.folder / "entrada"
        (source / "Comprimidos").mkdir(parents=True)
        (source / "Comprimidos" / "ignorar.mp4").touch()
        (source / "a.mp4").touch()
        (source / "b.txt").touch()
        self.assertEqual(
            list(inputs([source, source], self.runner)), [source / "a.mp4"]
        )

    def test_10_historico_e_recurso_cpu(self):
        opts = replace(
            self.opts, device="nvenc", destination=str(self.folder / "saída")
        )
        with patch.object(self.engine.hw, "test", return_value=False):
            res = self.engine.process(self.src, opts)
        self.assertEqual(res.encoder, "libx264")
        self.assertIn("CPU", res.note)
        archive = Archive(self.folder / "dados")
        archive.add(self.src, res, opts)
        archive.save(opts)
        self.assertEqual(archive.preferences()["codec"], "h264")
        self.assertEqual(len(archive.rows()), 1)
        csvfile = self.folder / "resultado.csv"
        archive.export(csvfile)
        with csvfile.open(encoding="utf-8-sig", newline="") as f:
            self.assertEqual(len(list(csv.reader(f, delimiter=";"))), 2)
        archive.clear()
        self.assertFalse(archive.rows())
        self.assertTrue(res.path.is_file())

    def test_11_interface_e_fila(self):
        from aplicacao.janela import MainWindow
        from aplicacao.visual import configure
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance() or QApplication(["LumeTest"])
        configure(app)
        w = MainWindow(self.folder / "janela")
        w.setAttribute(Qt.WA_DontShowOnScreen, True)
        w.resize(1090, 730)
        w.show()
        app.processEvents()
        errors = []

        def wait():
            until = time.monotonic() + 120
            while w.task is not None and time.monotonic() < until:
                app.processEvents()
                time.sleep(0.02)
            if w.task:
                w.task.stop()
                w.task.wait()
                self.fail("A fila excedeu o tempo limite.")
            self.assertFalse(errors, errors)

        try:
            with patch(
                "aplicacao.janela.show_text",
                side_effect=lambda *a: errors.append(str(a[1:])),
            ):
                self.assertEqual(w.prefs().percent, 90)
                self.assertTrue(w.prefs().targeted)
                w.load_paths([self.src.path, self.src.path])
                wait()
                self.assertEqual(len(w.rows), 1)
                w.change_dest(str(self.folder / "Saída da interface"))
                w.options.profile.select("youtube")
                w.options.device.select("cpu")
                self.assertEqual(w.prefs().limit, 720)
                self.assertTrue(w.preview.isEnabled())
                w.compress.click()
                wait()
                self.assertEqual(len(w.archive.rows()), 1)
                self.assertTrue(w.selected().result.path.is_file())
                w.reset_rows()
                self.assertEqual(len(w.rows), 0)
        finally:
            w.close()
            app.processEvents()

    def test_12_nvenc_13_0_entrada_e_amostras_simuladas(self):
        from aplicacao.aceleracao import NV13
        from aplicacao.motor import command

        err = MediaError(
            "[h264_nvenc @ TEST] Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0"
        )
        target = replace(self.opts, device="auto", mode="percent", percent=90)
        hw = Hardware()
        with patch.object(
            self.runner, "run", side_effect=[err, (b"h264", ""), (b"hevc", "")]
        ) as call:
            self.assertEqual(hw.select(self.src, target, self.runner), "nvenc")
            self.assertEqual(call.call_args_list[0].args[0][0], tool("ffmpeg"))
            self.assertEqual(call.call_args_list[1].args[0][0], str(NV13))
            self.assertTrue(hw.test("hevc", "nvenc", False, self.runner))
            self.assertEqual(call.call_args_list[2].args[0][0], str(NV13))
            self.assertEqual(hw.engine(self.src, target, "nvenc"), (str(NV13), True))
            for codec in ("h264", "hevc"):
                opt = replace(target, codec=codec)
                binary, compat = hw.engine(self.src, opt, "nvenc")
                self.assertTrue(compat)
                for seconds in (0, 1.1):
                    cmd = command(
                        self.src,
                        opt,
                        "nvenc",
                        23,
                        "copia.mp4",
                        span=seconds,
                        binary=binary,
                    )
                    self.assertEqual(cmd[0], str(NV13))
                    self.assertIn(codec + "_nvenc", cmd)

    def test_13_deteccao_nova_apos_atualizacao_simulada(self):
        normal = tool("ffmpeg")
        hw = Hardware()
        with patch.object(
            self.runner,
            "run",
            side_effect=[
                MediaError("NVENC API Required: 13.1 Found: 13.0"),
                (b"ok", ""),
                (b"ok", ""),
            ],
        ) as call:
            self.assertTrue(hw.test("h264", "nvenc", False, self.runner))
            self.assertTrue(hw.test("h264", "nvenc", False, self.runner))
            self.assertEqual(call.call_count, 2)
            hw.reset()
            self.assertTrue(hw.test("h264", "nvenc", False, self.runner))
            self.assertEqual(call.call_count, 3)
            self.assertEqual(hw.engine(self.src, self.opts, "nvenc"), (normal, False))

    def test_14_sem_falsos_positivos_simulados(self):
        hw = Hardware()
        with patch.object(
            self.runner,
            "run",
            side_effect=[
                MediaError("nvenc API version. Required: 13.1 Found: 13.0"),
                MediaError("Codec not supported"),
                MediaError("This version of runtime doesn't support AV1 encoding"),
                MediaError("DLL amfrt64.dll failed to open"),
                (b"", ""),
            ],
        ):
            opt = replace(self.opts, codec="av1", device="auto")
            self.assertEqual(hw.select(self.src, opt, self.runner), "cpu")
            self.assertEqual(hw.results["av1", "nvenc", False].status, "Sem suporte")
            self.assertEqual(hw.results["av1", "amf", False].status, "Sem controlador")
            self.assertFalse(hw.test("hevc", "qsv", False, self.runner))
            self.assertEqual(hw.engine(self.src, opt, "cpu"), (tool("ffmpeg"), False))

    def test_15_outros_codificadores_e_cancelamento_simulados(self):
        hw = Hardware()
        with patch.object(
            self.runner,
            "run",
            side_effect=[
                MediaError("Cannot load nvcuda.dll"),
                (b"ok", ""),
                Cancelled(),
            ],
        ) as call:
            self.assertEqual(
                hw.select(self.src, replace(self.opts, device="auto"), self.runner),
                "qsv",
            )
            self.assertEqual(
                hw.engine(self.src, self.opts, "qsv"), (tool("ffmpeg"), False)
            )
            self.assertEqual(call.call_count, 2)
            self.assertEqual(hw.select(self.src, self.opts, self.runner), "cpu")
            with self.assertRaises(Cancelled):
                hw.test("hevc", "nvenc", True, self.runner)
            self.assertNotIn(("hevc", "nvenc", True), hw.results)

    def test_16_compatibilidade_do_pacote(self):
        from aplicacao.aceleracao import NV13

        self.assertTrue(NV13.is_file())
        self.assertIn(
            "n13.0.19.0",
            (NV13.parent / "README.txt").read_text(encoding="utf-8", errors="replace"),
        )
        if os.name == "nt":
            listing, _ = self.runner.run(
                [NV13, "-hide_banner", "-encoders"], timeout=25, capture=True
            )
            self.assertIn(b"h264_nvenc", listing)
            self.assertIn(b"hevc_nvenc", listing)
            # Experimenta os dois codecs sempre que o computador tem NVENC.
            hw = Hardware()
            for codec in ("h264", "hevc"):
                ok = hw.test(codec, "nvenc", False, self.runner)
                print("\n" + hw.results[codec, "nvenc", False].report(), flush=True)
                if ok:
                    result = Processor(hw, self.runner).process(
                        self.src,
                        replace(
                            self.opts,
                            codec=codec,
                            device="nvenc",
                            mode="percent",
                            percent=80,
                        ),
                    )
                    self.assertEqual(result.encoder, codec + "_nvenc")

    def test_17_recuperar_apos_falha_na_gpu_simulada(self):
        from aplicacao.aceleracao import NV13

        actual = self.runner.run
        attempted = []

        def substitute(args, **kw):
            if "h264_nvenc" in args:
                attempted.append(args[0])
                if args[0] != str(NV13):
                    raise MediaError(
                        "Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0"
                    )
                if "lavfi" in args:
                    return b"amostra", ""
                raise MediaError("Erro simulado de comunicação com o codificador.")
            return actual(args, **kw)

        with patch.object(self.runner, "run", side_effect=substitute):
            result = self.engine.process(
                self.src, replace(self.opts, device="auto", mode="percent", percent=85)
            )
        self.assertEqual(attempted, [tool("ffmpeg"), str(NV13), str(NV13)])
        self.assertEqual(result.encoder, "libx264")
        self.assertTrue(result.path.is_file())
        self.assertIn("CPU", result.note)

    def test_18_preferencias_exe_e_python(self):
        from aplicacao.ambiente import pasta_dados

        resources = self.folder / "descompactado"
        profile = self.folder / "Dados do utilizador"
        self.assertEqual(
            pasta_dados(resources, False, str(profile)), resources / "dados"
        )
        where = pasta_dados(resources, True, str(profile))
        self.assertEqual(where, profile / "Lume" / "dados")
        self.assertFalse(where.is_relative_to(resources))
        Archive(where).save(self.opts)
        other = pasta_dados(self.folder / "segundo arranque", True, str(profile))
        self.assertEqual(Archive(other).preferences()["codec"], "h264")

    def test_19_dependencias_de_construcao(self):
        import zipfile
        import construir

        for name in ("Lume.spec", "Lume.ico", "versao.txt", "Construir_EXE.bat"):
            self.assertTrue((ROOT / name).is_file())
        requirements = (ROOT / "requirements-exe.txt").read_text(encoding="utf-8")
        self.assertIn("--no-index", requirements)
        self.assertIn("--require-hashes", requirements)
        wheels = list((ROOT / "ferramentas" / "construcao").glob("*.whl"))
        self.assertEqual(len(wheels), 7)
        for wheel in wheels:
            self.assertIn(
                "sha256:" + hashlib.sha256(wheel.read_bytes()).hexdigest(), requirements
            )
        pi = next(f for f in wheels if f.name.startswith("pyinstaller-"))
        with zipfile.ZipFile(pi) as z:
            self.assertIn(
                "PyInstaller/bootloader/Windows-64bit-intel/runw.exe", z.namelist()
            )
        with patch.dict(
            os.environ, {"PYTHONPATH": "externo", "QT_PLUGIN_PATH": "externo"}
        ):
            build = construir.ambiente(self.folder)
        self.assertNotIn("PYTHONPATH", build)
        self.assertNotIn("QT_PLUGIN_PATH", build)
        self.assertEqual(build["PIP_NO_INDEX"], "1")

    def test_20_autoteste_de_compressao(self):
        from aplicacao import autoteste

        if os.name == "nt":
            autoteste.verificar()
        else:
            # O programa Windows secundário só pode ser executado no Windows.
            with patch.object(autoteste, "NV13", Path(tool("ffmpeg"))):
                autoteste.verificar()

    def test_21_publicacao_so_apos_teste_simulado(self):
        import construir

        work = self.folder / "construção"
        dist = work / "dist"
        dist.mkdir(parents=True)
        target = dist / "Lume.exe"
        target.write_bytes(b"anterior")
        output = work / "saida"
        output.mkdir()
        candidate = output / "Lume.exe"
        candidate.write_bytes(b"novo")
        with patch.object(construir, "testar", side_effect=RuntimeError("falhou")):
            with self.assertRaises(RuntimeError):
                construir.publicar(work, dist, {})
        self.assertEqual(target.read_bytes(), b"anterior")
        with patch.object(construir, "testar") as check:
            construir.publicar(work, dist, {})
            check.assert_called_once_with(candidate, work, {})
        self.assertEqual(target.read_bytes(), b"novo")
        self.assertFalse(candidate.exists())
        self.assertEqual(list(dist.iterdir()), [target])

    def test_22_preparacao_recusa_sem_rede(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        from aplicacao.preparacao import Pacote, Preparacao

        app = QApplication.instance() or QApplication([])
        for grupo in ("ffmpeg", "nvenc13"):
            pacote = Pacote(grupo, self.folder / "perfil limpo" / "ferramentas")
            janela = Preparacao(pacote)
            with patch("aplicacao.componentes.transferir") as rede:
                QTimer.singleShot(0, janela.cancelar.click)
                self.assertFalse(janela.verificar())
                rede.assert_not_called()
            self.assertFalse(pacote.destino.exists())
            janela.deleteLater()
        app.processEvents()

    def test_23_preparacao_local_reparacao_e_integridade(self):
        from aplicacao.componentes import Pacote

        pacote = Pacote("ffmpeg", self.folder / "instalação & teste")
        origem = ROOT / "ferramentas"
        with patch("aplicacao.componentes.transferir") as rede:
            pacote.instalar(origem, self.runner, lambda *_: None)
            self.assertFalse(pacote.pendentes())
            pacote.instalar(None, self.runner, lambda *_: None)
            ficheiro = pacote.destino / "ffprobe.exe"
            ficheiro.write_bytes(b"danificado")
            self.assertEqual(pacote.pendentes(), ["ffprobe.exe"])
            with self.assertRaises(MediaError):
                pacote.instalar(pacote.destino, self.runner, lambda *_: None)
            self.assertEqual(ficheiro.read_bytes(), b"danificado")
            pacote.instalar(origem, self.runner, lambda *_: None)
            self.assertFalse(pacote.pendentes())
            rede.assert_not_called()
        alheio = pacote.destino / "alheio.dll"
        alheio.write_bytes(b"nao apagar")
        with self.assertRaises(MediaError):
            pacote.pendentes()
        self.assertEqual(alheio.read_bytes(), b"nao apagar")
        self.assertFalse(list(pacote.destino.parent.glob(".lume-*")))

    def test_24_cancelamento_e_falha_na_transferencia(self):
        from aplicacao.componentes import Pacote

        pacote = Pacote("nvenc13", self.folder / "transferência")
        runner = Runner()
        runner.cancel()
        with patch("aplicacao.componentes.transferir") as rede:
            with self.assertRaises(Cancelled):
                pacote.instalar(None, runner, lambda *_: None)
            rede.assert_not_called()
            rede.side_effect = ValueError("SHA-256 inválido")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                pacote.instalar(None, self.runner, lambda *_: None)
            rede.assert_called_once()
        self.assertFalse(pacote.destino.exists())
        self.assertFalse(list(pacote.destino.parent.glob(".lume-*")))

    def test_25_pedir_nvenc_apenas_quando_necessario(self):
        from unittest.mock import Mock

        erro = MediaError("NVENC Required: 13.1 Found: 13.0")
        confirmar = Mock(return_value=False)
        hw = Hardware(confirmar)
        with patch.object(self.runner, "run", side_effect=[(b"ok", ""), erro, erro, (b"ok", "")]):
            self.assertTrue(hw.test("h264", "nvenc", False, self.runner))
            confirmar.assert_not_called()
            hw.reset()
            self.assertFalse(hw.test("hevc", "nvenc", False, self.runner))
            self.assertFalse(hw.test("h264", "nvenc", False, self.runner))
            confirmar.assert_called_once()
            hw.reset()
            confirmar.return_value = True
            self.assertTrue(hw.test("h264", "nvenc", False, self.runner))
            self.assertTrue(hw.results["h264", "nvenc", False].compatibility)
            self.assertEqual(confirmar.call_count, 2)

    def test_26_pedido_da_tarefa_na_janela(self):
        from PySide6.QtCore import QThread
        from PySide6.QtWidgets import QApplication
        from aplicacao.janela import MainWindow
        from aplicacao.tarefas import Task

        app = QApplication.instance() or QApplication([])
        with patch("aplicacao.janela.EMPACOTADO", True):
            janela = MainWindow(self.folder / "perfil GPU")
        tarefas = []
        def recusar(grupo, parent):
            tarefas.append((grupo, QThread.currentThread() == app.thread()))
            return False

        def simular(args, **kw):
            if "h264_nvenc" in args:
                raise MediaError("NVENC Required: 13.1 Found: 13.0")
            raise MediaError("No device")

        tarefa = Task("detect", janela.hw)
        with patch.object(tarefa.runner, "run", side_effect=simular), patch(
            "aplicacao.preparacao.preparar_ferramentas", side_effect=recusar
        ), patch("aplicacao.janela.show_hw"), patch("aplicacao.janela.show_text"):
            janela.begin(tarefa)
            fim = time.monotonic() + 10
            while janela.task and time.monotonic() < fim:
                app.processEvents()
                time.sleep(0.005)
            self.assertIsNone(janela.task)
            self.assertEqual(tarefas, [("nvenc13", True)])
        janela.close()

    def test_27_rejeitar_transferencia_adulterada_e_redirecionamento(self):
        import io
        from scripts.dependencias import transferir, RedirecionamentoHTTPS

        class Resposta(io.BytesIO):
            url = "https://example.invalid/arquivo"

        spec = {"sha256": hashlib.sha256(b"ok").hexdigest(), "size": 2}
        with patch("urllib.request.build_opener") as cliente:
            for conteudo in (b"no", b"demasiado", b""):
                cliente.return_value.open.return_value = Resposta(conteudo)
                with self.assertRaises(ValueError):
                    transferir(spec, Resposta.url, io.BytesIO())
            cliente.return_value.open.return_value = Resposta(b"ok")
            destino = io.BytesIO()
            transferir(spec, Resposta.url, destino)
            self.assertEqual(destino.getvalue(), b"ok")
            with self.assertRaises(ValueError):
                transferir(spec, "http://example.invalid", io.BytesIO())
            with self.assertRaises(ValueError):
                RedirecionamentoHTTPS().redirect_request(None, None, 302, "", {}, "http://example.invalid")

    def test_28_falha_de_rede_e_importacao_na_janela(self):
        from urllib.error import URLError
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        from aplicacao.preparacao import Pacote, Preparacao

        app = QApplication.instance() or QApplication([])
        pacote = Pacote("nvenc13", self.folder / "perfil de arranque")
        d = Preparacao(pacote)
        acoes = []
        prazo = QTimer(d)
        prazo.setSingleShot(True)
        prazo.timeout.connect(d.reject)
        prazo.start(60000)

        def importar():
            if d.tarefa:
                QTimer.singleShot(20, importar)
            elif d.erro.isVisible():
                acoes.append(d.erro.text())
                d.importar.click()
            else:
                d.reject()

        def aceitar():
            d.obter.click()
            QTimer.singleShot(20, importar)

        origem = str(ROOT / "ferramentas" / "nvenc13")
        with patch("aplicacao.componentes.transferir", side_effect=URLError("offline")) as rede, patch(
            "aplicacao.preparacao.QFileDialog.getExistingDirectory", return_value=origem
        ):
            QTimer.singleShot(0, aceitar)
            self.assertTrue(d.verificar())
            prazo.stop()
            self.assertEqual(len(acoes), 1)
            self.assertIn("Internet", acoes[0])
            self.assertFalse(pacote.pendentes())
            seguinte = Preparacao(pacote)
            QTimer.singleShot(1000, seguinte.reject)
            self.assertTrue(seguinte.verificar())
            self.assertFalse(seguinte.isVisible())
            rede.assert_called_once()
        d.deleteLater()
        app.processEvents()


if __name__ == "__main__":
    logging.getLogger("lume").addHandler(logging.NullHandler())
    print(
        "Diagnóstico do Lume. Os vídeos são gerados numa pasta temporária.", flush=True
    )
    unittest.main(verbosity=2)
