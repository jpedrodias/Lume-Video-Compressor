"""Motor independente de Qt. Cada operação tem cancelamento e pasta temporária próprios."""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess as sp
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .aceleracao import Hardware as Hardware
from .media import (
    EXTENSIONS,
    Cancelled,
    Media,
    MediaError,
    Options,
    encode_args,
    encoder,
    human,
    number,
    tonemap,
    tool,
)

LOG = logging.getLogger("lume")
NO_WINDOW = getattr(sp, "CREATE_NO_WINDOW", 0)
DUMMY = lambda *a: None


class Runner:
    """Lê o progresso sem bloquear o cancelamento, inclusive durante a inicialização da GPU."""

    def __init__(self):
        self.stopped = threading.Event()

    def cancel(self):
        self.stopped.set()

    def check(self):
        if self.stopped.is_set():
            raise Cancelled()

    def run(self, args, *, cwd=None, timeout=None, progress=None, duration=0, capture=False, log=True):
        self.check()
        cmd = [str(x) for x in args]
        started = time.monotonic()
        if log:
            LOG.debug("Comando %s", sp.list2cmdline(cmd))
        with tempfile.TemporaryFile() as err:
            try:
                proc = sp.Popen(
                    cmd,
                    stdin=sp.DEVNULL,
                    stdout=sp.PIPE,
                    stderr=err,
                    cwd=cwd,
                    creationflags=NO_WINDOW,
                    shell=False,
                )
            except OSError as e:
                raise MediaError(f"Falha ao iniciar {Path(cmd[0]).name}. {e}") from e
            output = bytearray()

            def read():
                with proc.stdout as pipe:
                    if not progress:
                        data = pipe.read()
                        if capture:
                            output.extend(data)
                        return
                    stats = {}
                    for raw in pipe:
                        key, sep, val = raw.decode("utf-8", "replace").strip().partition("=")
                        if not sep:
                            continue
                        stats[key] = val
                        if key == "progress":
                            pos = max(0, number(stats.get("out_time_us"))) / 1e6
                            ratio = min(0.995, pos / duration) if duration else 0
                            progress(ratio, int(number(stats.get("total_size"))))
                            stats.clear()

            reader = threading.Thread(target=read, daemon=True)
            reader.start()
            try:
                while proc.poll() is None:
                    self.check()
                    if timeout and time.monotonic() - started > timeout:
                        raise MediaError("A ferramenta excedeu o tempo de espera.")
                    try:
                        proc.wait(timeout=0.12)
                    except sp.TimeoutExpired:
                        pass
                self.check()
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
                reader.join()
            err.seek(max(0, err.tell() - 15000))
            diagnostic = err.read().decode("utf-8", "replace").strip()
        if proc.returncode:
            if log:
                LOG.warning("Resultado %d de %s\n%s", proc.returncode, cmd[0], diagnostic)
            lines = [t for t in diagnostic.splitlines() if t.strip() and "Svt[info]" not in t]
            excerpt = "\n".join(lines[:5])[:850]
            raise MediaError(excerpt or f"{Path(cmd[0]).stem} terminou com o código {proc.returncode}.")
        return bytes(output), diagnostic


def inputs(paths, runner, dest=None):
    seen = set()
    for path in paths:
        runner.check()
        path = Path(path).resolve()
        if path.is_file():
            if path not in seen and path.suffix.casefold() in EXTENSIONS:
                seen.add(path)
                yield path
        elif path.is_dir():
            for parent, sub, files in os.walk(path, followlinks=False):
                runner.check()
                sub[:] = sorted(
                    n
                    for n in sub
                    if n.casefold() not in ("comprimidos", ".venv")
                    and not n.startswith(".lume-")
                    and (Path(parent) / n) != dest
                    and not getattr(Path(parent) / n, "is_junction", lambda: False)()
                )
                for name in sorted(files):
                    candidate = Path(parent) / name
                    if candidate.suffix.casefold() in EXTENSIONS and candidate not in seen:
                        seen.add(candidate)
                        yield candidate


def probe(path, runner):
    path = Path(path).resolve()
    data, _ = runner.run(
        [
            tool("ffprobe"),
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            path,
        ],
        timeout=90,
        capture=True,
        log=False,
    )
    return Media.parse(path, data.decode("utf-8", "replace"))


def frame(src, runner, at=None, width=320, height=180):
    when = min(src.duration * 0.32, 3) if at is None else min(at, src.duration * 0.94)
    chain = f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"
    if src.hdr and not src.dv_only:
        chain = tonemap(src.transfer) + "," + chain
    for pos in (when, 0):
        raw, _ = runner.run(
            [
                tool("ffmpeg"),
                "-nostdin",
                "-v",
                "error",
                "-ss",
                f"{pos:.5f}",
                "-protocol_whitelist",
                "file",
                "-i",
                src.path,
                "-map",
                f"0:{src.vindex}",
                "-frames:v",
                "1",
                "-vf",
                chain,
                "-c:v",
                "png",
                "-threads",
                "1",
                "-f",
                "image2pipe",
                "pipe:1",
            ],
            timeout=45,
            capture=True,
            log=False,
        )
        if raw:
            return raw
    raise MediaError("Não foi possível gerar uma imagem deste vídeo.")


def player(path, start=0, duration=None, hdr=""):
    args = [
        tool("ffplay"),
        "-autoexit",
        "-hide_banner",
        "-loglevel",
        "error",
        "-x",
        "940",
        "-y",
        "540",
        "-ss",
        str(start),
        "-window_title",
        "Lume  |  " + Path(path).name,
    ]
    if duration:
        args += ["-t", str(duration)]
    if hdr:
        args += ["-vf", tonemap(hdr)]
    args += ["-protocol_whitelist", "file", "-i", str(path)]
    return sp.Popen(args, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL, creationflags=NO_WINDOW)


@dataclass
class Result:
    path: Path | None
    size: int
    encoder: str
    seconds: float
    note: str
    original: int
    start: float = 0.0
    span: float = 0.0
    estimate: int = 0
    before: bytes = b""
    after: bytes = b""

    @property
    def saved(self):
        return self.original - self.size if self.path else 0


def command(src, opt, device, q, output, start=0, span=0, step=0, mute=False, *, binary):
    video, audio = opt.rates(src)
    args = [
        binary,
        "-y",
        "-nostdin",
        "-hide_banner",
        "-v",
        "error",
        "-progress",
        "pipe:1",
        "-nostats",
        "-stats_period",
        "0.35",
    ]
    if start:
        args += ["-ss", f"{start:.6f}"]
    args += ["-protocol_whitelist", "file", "-i", src.path]
    if span:
        args += ["-t", f"{span:.6f}"]
    args += [
        "-map",
        f"0:{src.vindex}",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-sn",
        "-dn",
        "-vf",
        opt.filters(src, device),
        *encode_args(opt, device, q, video, step),
    ]
    if src.hdr and opt.codec == "hevc" and device == "cpu":
        pos = args.index("-x265-params") + 1
        args[pos] += (
            f":colorprim=bt2020:transfer={src.transfer}:colormatrix=bt2020nc"
            if opt.keep_hdr(src)
            else ":colorprim=bt709:transfer=bt709:colormatrix=bt709"
        )
    if opt.keep_hdr(src):
        args += ["-color_primaries", "bt2020", "-color_trc", src.transfer, "-colorspace", "bt2020nc"]
    elif src.hdr:
        args += ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    if step == 1:
        return args + ["-an", "-f", "null", "-"]
    if src.audio and not mute:
        args += [
            "-map",
            "0:a:0",
            "-c:a",
            "aac",
            "-b:a",
            f"{audio}k",
            "-ac",
            "1" if src.channels == 1 else "2",
            "-ar",
            "48000",
        ]
    else:
        args += ["-an"]
    if src.created:
        args += [
            "-metadata",
            "creation_time=" + src.created,
            "-metadata:s:v:0",
            "creation_time=" + src.created,
        ]
    if opt.codec == "hevc":
        args += ["-tag:v", "hvc1"]
    return args + ["-movflags", "+faststart", "-f", "mp4", output]


def measure(src, opt, path, start, span, runner, use_vmaf):
    # O original é redimensionado para a resolução de saída antes da comparação.
    # No caso HDR, usa-se uma representação SDR de ambos para avaliar os excertos.
    ref = opt.filters(src, "cpu", preview=True)
    dist = (tonemap(src.transfer) + "," if opt.keep_hdr(src) else "") + "format=yuv420p"
    metric = "libvmaf=n_threads=3:n_subsample=2:shortest=1" if use_vmaf else "ssim=shortest=1"
    graph = (
        f"[0:v:0]{dist},settb=AVTB,setpts=PTS-STARTPTS[dst];"
        f"[1:{src.vindex}]{ref},settb=AVTB,setpts=PTS-STARTPTS[ref];"
        f"[dst][ref]{metric}"
    )
    _, info = runner.run(
        [
            tool("ffmpeg"),
            "-hide_banner",
            "-nostdin",
            "-nostats",
            "-v",
            "info",
            "-i",
            path,
            "-ss",
            str(start),
            "-t",
            str(span),
            "-protocol_whitelist",
            "file",
            "-i",
            src.path,
            "-filter_complex",
            graph,
            "-an",
            "-f",
            "null",
            "-",
        ],
        timeout=170,
    )
    scores = re.findall(r"VMAF score:\s*([\d.]+)" if use_vmaf else r"All:([\d.]+)", info)
    if not scores:
        raise MediaError("Não foi possível avaliar o excerto.")
    return float(scores[-1])


def choose_quality(src, opt, dev, work, runner, report, *, binary):
    span = min(1.7, src.duration)
    starts = [0.0] if src.duration < 5 else [round((src.duration - span) * p, 4) for p in (0.18, 0.73)]
    trials = []
    use_vmaf = None
    samples = work / "ensaio.mp4"
    for idx, q in enumerate((21, 25, 30)):
        total, scores = 0, []
        for j, t in enumerate(starts):
            runner.check()
            k = idx * len(starts) + j
            report(k / (3 * len(starts)), f"A comparar amostras  ·  {k + 1} de {3 * len(starts)}")
            runner.run(
                command(src, opt, dev, q, samples, t, span, mute=True, binary=binary), cwd=work, timeout=300
            )
            total += samples.stat().st_size
            if use_vmaf is None:
                try:
                    score = measure(src, opt, samples, t, span, runner, True)
                    use_vmaf = True
                except MediaError:
                    use_vmaf = False
                    score = measure(src, opt, samples, t, span, runner, False)
            else:
                score = measure(src, opt, samples, t, span, runner, use_vmaf)
            scores.append(score)
        trials.append((q, total, min(scores)))
    valid = [item for item in trials if item[2] >= (93 if use_vmaf else 0.97)]
    chosen = min(valid, key=lambda a: a[1]) if valid else max(trials, key=lambda a: a[2])
    name = "VMAF" if use_vmaf else "SSIM"
    LOG.info("Amostras %s: %s", name, trials)
    return chosen[0], f"Análise {name} {chosen[2]:.3f} · Q {chosen[0]}"


def publish(temp, parent, stem):
    """Reserva o nome de destino em exclusivo, mesmo com duas instâncias em execução."""
    for i in range(1, 10001):
        suffix = "" if i == 1 else f" ({i})"
        target = parent / (stem + "_comprimido" + suffix + ".mp4")
        try:
            with target.open("xb"):
                pass
        except FileExistsError:
            continue
        try:
            os.replace(temp, target)
            return target
        except BaseException:
            target.unlink(missing_ok=True)
            raise
    raise MediaError("Não há um nome de ficheiro livre na pasta de destino.")


def validate(src, out, opt, runner, report):
    result = probe(out, runner)
    if result.codec != opt.codec or result.size < 128 or bool(result.audio) != bool(src.audio):
        raise MediaError("A verificação do codec ou do áudio falhou.")
    if (result.width, result.height) != opt.geometry(src):
        raise MediaError("A resolução ou a orientação final não corresponde ao previsto.")
    if result.hdr != opt.keep_hdr(src):
        raise MediaError("O formato de cor final não corresponde ao solicitado.")
    if abs(result.duration - src.duration) > max(0.55, src.duration * 0.004):
        raise MediaError("A duração do vídeo final difere da do original.")
    if opt.verify:
        runner.run(
            [
                tool("ffmpeg"),
                "-hide_banner",
                "-v",
                "error",
                "-nostdin",
                "-xerror",
                "-progress",
                "pipe:1",
                "-nostats",
                "-i",
                out,
                "-map",
                "0:v:0",
                "-map",
                "0:a:0?",
                "-f",
                "null",
                "-",
            ],
            duration=src.duration,
            progress=lambda r, b: report(0.89 + 0.105 * r, "A verificar vídeo e áudio"),
        )
    return result


class Processor:
    def __init__(self, hardware, runner, report=DUMMY):
        self.hw, self.runner, self.report = hardware, runner, report

    def process(self, src: Media, opt: Options, preview_dir=None):
        started = time.monotonic()
        check = self.runner.check
        check()
        if src.dv_only:
            raise MediaError(
                "Dolby Vision de perfil 5 sem camada HDR compatível. O original foi preservado."
            )
        st = src.path.stat()
        if (st.st_size, st.st_mtime_ns) != (src.size, src.mtime_ns):
            raise MediaError("O ficheiro mudou desde a análise. Remova-o da lista e volte a adicioná-lo.")
        opt.rates(src)
        parent = Path(preview_dir).resolve() if preview_dir else opt.out_dir(src).resolve()
        parent.mkdir(exist_ok=True, parents=True)
        if not preview_dir and opt.targeted and shutil.disk_usage(parent).free < opt.target(src):
            raise MediaError("Não há espaço livre suficiente na pasta de destino.")
        self.report(0, "A escolher o codificador")
        dev = self.hw.select(src, opt, self.runner)
        notes = []
        if dev == "cpu" and opt.device != "cpu":
            notes.append("GPU indisponível para este formato. Usou-se o CPU.")
        if src.hdr:
            notes.append("HDR de 10 bits" if opt.keep_hdr(src) else "Conversão de HDR para SDR")
        if src.other_tracks:
            notes.append("Só as primeiras faixas de vídeo e áudio foram incluídas.")
        if src.dolby:
            notes.append("Sem os metadados dinâmicos Dolby Vision.")
        start, span = 0, 0
        if preview_dir:
            span = min(6.0, src.duration)
            start = round((src.duration - span) * 0.40, 4)
        limit = span or src.duration
        with tempfile.TemporaryDirectory(prefix=".lume-", dir=parent) as folder:
            work = Path(folder)
            out = work / "copia.mp4"
            while True:
                check()
                try:
                    binary, compatibility = self.hw.engine(src, opt, dev)
                    q, summary = opt.quality, ""
                    base = 0
                    if opt.mode == "smart":
                        base = 0.25
                        q, summary = choose_quality(
                            src,
                            opt,
                            dev,
                            work,
                            self.runner,
                            lambda r, s, base=base: self.report(r * base, s),
                            binary=binary,
                        )
                    two = opt.targeted and dev == "cpu" and opt.codec in ("h264", "hevc")
                    passes = (1, 2) if two else (0,)
                    enc = encoder(opt.codec, dev)
                    LOG.info(
                        "Codificação %s, %s, %s",
                        enc,
                        "FFmpeg 8.1.1 • NVENC 13.0" if compatibility else "FFmpeg principal",
                        opt.mode,
                    )
                    end = 0.89 if opt.verify and not preview_dir else 0.98
                    for i, step in enumerate(passes):
                        label = (
                            enc
                            + ("  ·  NVENC 13.0" if compatibility else "")
                            + (f"  ·  passagem {step}/2" if two else "")
                        )
                        self.report(base + (end - base) * i / len(passes), label)

                        def advance(
                            fraction, size, base=base, end=end, i=i, step=step, passes=passes, label=label
                        ):
                            bits = ""
                            if step != 1 and fraction > 0.08 and size > 20000:
                                bits = "  ·  ≈ " + human(size / fraction)
                            self.report(base + (end - base) * (i + fraction) / len(passes), label + bits)

                        self.runner.run(
                            command(src, opt, dev, q, out, start, span, step, binary=binary),
                            cwd=work,
                            duration=limit,
                            progress=advance,
                        )
                    if compatibility:
                        notes.append("Modo de compatibilidade NVIDIA NVENC 13.0.")
                    if summary:
                        notes.append(summary)
                    break
                except MediaError:
                    if dev == "cpu":
                        raise
                    LOG.warning("Falha na GPU. Nova tentativa com o CPU.", exc_info=True)
                    notes.append("Falhou a codificação na GPU. Repetida no CPU.")
                    dev = "cpu"
                    self.report(0, "A repetir com o processador")
            check()
            if preview_dir:
                clip = probe(out, self.runner)
                point = min(span * 0.45, max(0, clip.duration - 0.1))
                before = frame(src, self.runner, start + point, 1280, 800)
                after = frame(clip, self.runner, point, 1280, 800)
                final = publish(out, parent, "excerto")
                return Result(
                    final,
                    clip.size,
                    enc,
                    time.monotonic() - started,
                    " · ".join(notes),
                    src.size,
                    start,
                    span,
                    round(clip.size * src.duration / span),
                    before,
                    after,
                )
            self.report(end, "A verificar a cópia")
            output = validate(src, out, opt, self.runner, self.report)
            check()
            if opt.skip_larger and output.size >= src.size:
                notes.append("A cópia não era mais pequena e foi descartada.")
                return Result(None, output.size, enc, time.monotonic() - started, " ".join(notes), src.size)
            stamp = src.path.stat()
            if (stamp.st_size, stamp.st_mtime_ns) != (src.size, src.mtime_ns):
                raise MediaError("O original mudou durante a compressão. A cópia não foi guardada.")
            try:
                os.utime(out, ns=(st.st_atime_ns, st.st_mtime_ns))
            except OSError:
                notes.append("Não foi possível manter a data de modificação.")
            if opt.targeted and abs(output.size - opt.target(src)) > 0.08 * opt.target(src):
                notes.append(f"Tamanho pretendido {human(opt.target(src))}. Obtido {human(output.size)}.")
            check()
            final = publish(out, parent, src.path.stem)
            self.report(1, "Concluído")
            return Result(final, output.size, enc, time.monotonic() - started, " ".join(notes), src.size)
