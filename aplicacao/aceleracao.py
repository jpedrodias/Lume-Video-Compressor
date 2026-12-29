"""Sondagem real dos codificadores e seleção do FFmpeg compatível por codec."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from .media import (
    CODECS,
    DEVICES,
    TOOLS,
    MediaError,
    Options,
    encode_args,
    encoder,
    tool,
)

LOG = logging.getLogger("lume")
NV13 = TOOLS.parent / "nvenc13" / "ffmpeg.exe"
GPUS = ("nvenc", "qsv", "amf")
VERSIONS = re.compile(r"Required\s*:\s*(\d+)\.(\d+)\s+Found\s*:\s*(\d+)\.(\d+)", re.I)


def mismatch(error):
    """Só ativa o modo alternativo perante uma incompatibilidade de API identificada."""
    m = VERSIONS.search(error)
    if not m or "nvenc" not in error.lower():
        return None
    major, minor, installed_major, installed_minor = map(int, m.groups())
    return (major, minor), (installed_major, installed_minor)


def explain(error):
    versions = mismatch(error)
    if versions:
        (x, y), (a, b) = versions
        return "Versão incompatível", f"Este FFmpeg requer NVENC {x}.{y}. O controlador fornece {a}.{b}."
    lower = error.casefold()
    if any(
        fragment in lower
        for fragment in (
            "amfrt64.dll",
            "nvcuda.dll",
            "nvencodeapi64.dll",
            "libcuda.so",
            "libamfrt",
            "cannot load libnvidia-encode",
        )
    ):
        return (
            "Sem controlador",
            "A biblioteca do controlador não está disponível. Pode não existir uma gráfica desta marca.",
        )
    if any(
        fragment in lower
        for fragment in (
            "unsupported codec",
            "codec not supported",
            "doesn't support",
            "not support this codec",
            "no encode device",
            "unsupported device",
            "does not support",
            "unsupported (-3)",
            "not supported",
        )
    ):
        return "Sem suporte", "O equipamento ou o controlador não aceita a codificação testada."
    if "excedeu o tempo" in lower:
        return "Sem resposta", "A inicialização excedeu o tempo de espera. Volte a testar."
    if "no capable devices found" in lower or "no device" in lower or "no devices" in lower:
        return "Indisponível", "O FFmpeg não encontrou um dispositivo que aceitasse este formato."
    return "Falhou", "Falhou a codificação da amostra. Consulte o diagnóstico técnico."


@dataclass(frozen=True)
class Check:
    codec: str
    device: str
    ten: bool
    binary: str | None
    status: str
    detail: str
    diagnostics: str
    compatibility: bool = False

    @property
    def available(self):
        return bool(self.binary)

    def report(self):
        title = f"{DEVICES[self.device]} · {CODECS[self.codec]} · {10 if self.ten else 8} bits"
        return f"{title}\n{self.status} — {self.detail}\n{self.diagnostics}"


def probe_args(binary, codec, device, ten):
    # Exigir bytes de vídeo evita um falso positivo se o processo acabar sem produzir imagens.
    fmt = "p010le" if ten else ("yuv420p" if device == "nvenc" else "nv12")
    mux = {"h264": "h264", "hevc": "hevc", "av1": "obu"}[codec]
    return [
        binary,
        "-hide_banner",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        "color=size=640x480:rate=25",
        "-frames:v",
        "3",
        "-an",
        "-vf",
        "format=" + fmt,
        *encode_args(Options(codec=codec), device, 24, 0),
        "-f",
        mux,
        "pipe:1",
    ]


class Hardware:
    """Guarda apenas o binário aprovado para a combinação concreta de GPU, codec e cor."""

    def __init__(self, preparar_nv13=None):
        self.preparar_nv13 = preparar_nv13
        self.reset()

    def reset(self):
        self.results = {}
        self.versions = None
        self.nv13_pronto = None

    def _probe(self, codec, device, ten, runner):
        normal = tool("ffmpeg")
        attempts = []
        last_error = ""
        # Uma incompatibilidade da API afeta todos os codecs. Reutiliza-se a indicação
        # de versão, mas cada codec continua a exigir um teste de codificação próprio.
        for compat in (False, True):
            runner.check()
            version = self.versions if device == "nvenc" else None
            if compat:
                if not version or version[1] < (13, 0):
                    break
                if self.preparar_nv13 and self.nv13_pronto is None:
                    self.nv13_pronto = self.preparar_nv13()
                    runner.check()
                if self.nv13_pronto is False:
                    last_error = "O pacote de compatibilidade NVENC 13.0 não foi instalado."
                    attempts.append(last_error)
                    break
                if not NV13.is_file():
                    last_error = "Falta ferramentas/nvenc13/ffmpeg.exe. Extraia novamente o ZIP completo."
                    attempts.append(last_error)
                    break
                binary = str(NV13)
                label = "FFmpeg 8.1.1 · NVENC 13.0"
            else:
                if version and version[1] >= (13, 0):
                    attempts.append(f"O controlador disponibiliza NVENC {version[1][0]}.{version[1][1]}.")
                    continue
                binary = normal
                label = "FFmpeg 9.1"
            try:
                payload, _ = runner.run(
                    probe_args(binary, codec, device, ten), timeout=20, capture=True, log=False
                )
                if not payload:
                    raise MediaError("O codificador não devolveu dados de vídeo.")
                attempts.append(f"{label} · {encoder(codec, device)} · {len(payload)} bytes codificados.")
                status = "Disponível · 13.0" if compat else "Disponível"
                detail = f"Teste concluído com {encoder(codec, device)}. " + (
                    "Modo de compatibilidade NVENC 13.0 ativo." if compat else "Utiliza o FFmpeg principal."
                )
                return Check(codec, device, ten, binary, status, detail, "\n".join(attempts), compat)
            except MediaError as e:
                last_error = str(e)
                attempts.append(f"{label}\n{last_error}")
                if not compat and device == "nvenc":
                    pair = mismatch(last_error)
                    if pair and pair[0] > pair[1]:
                        self.versions = pair
        status, detail = explain(last_error)
        return Check(codec, device, ten, None, status, detail, "\n".join(attempts))

    def test(self, codec, device, ten, runner):
        runner.check()
        key = (codec, device, ten)
        if key not in self.results:
            trial = self._probe(codec, device, ten, runner)
            self.results[key] = trial
            LOG.info("Teste de aceleração\n%s", trial.report())
        return self.results[key].available

    def select(self, src, opt, runner):
        if opt.device == "cpu":
            return "cpu"
        for dev in GPUS if opt.device == "auto" else [opt.device]:
            if self.test(opt.codec, dev, opt.keep_hdr(src), runner):
                return dev
        return "cpu"

    def engine(self, src, opt, device):
        if device == "cpu":
            return tool("ffmpeg"), False
        check = self.results.get((opt.codec, device, opt.keep_hdr(src)))
        if not check or not check.available:
            raise MediaError("O dispositivo não concluiu o teste de codificação.")
        return check.binary, check.compatibility
