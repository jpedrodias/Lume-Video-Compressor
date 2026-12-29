"""Descrição do vídeo, perfis de compressão e parâmetros de codificação."""

from __future__ import annotations

import json
import math
import os
import shutil
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from .ambiente import EMPACOTADO, ROOT

TOOLS = ROOT / "ferramentas" / "ffmpeg"
EXTENSIONS = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".3gp", ".mts", ".m2ts", ".mpg", ".mpeg"}
CODECS = {"h264": "H.264 / AVC", "hevc": "H.265 / HEVC", "av1": "AV1"}
SOFTWARE = {"h264": "libx264", "hevc": "libx265", "av1": "libsvtav1"}
DEVICES = {
    "auto": "Automático · preferir GPU",
    "cpu": "CPU · Processador",
    "nvenc": "NVIDIA · NVENC",
    "qsv": "Intel · Quick Sync",
    "amf": "AMD · AMF",
}
PRESETS = {
    # título, codec, limite de resolução, fps máximos, quantizador, áudio, descrição
    "movel": (
        "Telemóvel · reduzir 90 %",
        "h264",
        1080,
        30,
        23,
        128,
        "Procura obter 10 % do tamanho do original, até 1080p e 30 fps.",
    ),
    "equilibrado": (
        "Equilibrado",
        "h264",
        1080,
        0,
        23,
        128,
        "Até 1080p, com a fluidez do original e ampla compatibilidade.",
    ),
    "youtube": (
        "Partilha · YouTube 720p",
        "h264",
        720,
        30,
        24,
        128,
        "MP4 até 720p e 30 fps. Aproxima o formato de partilha do YouTube.",
    ),
    "smart": (
        "Inteligente",
        "hevc",
        1080,
        0,
        25,
        128,
        "Testa três níveis de compressão em excertos e compara a qualidade.",
    ),
    "alta": (
        "Alta qualidade",
        "hevc",
        0,
        0,
        21,
        192,
        "Mantém a resolução e a cadência. Usa H.265 com mais detalhe.",
    ),
    "arquivo": (
        "Arquivo",
        "hevc",
        0,
        0,
        18,
        192,
        "Compressão suave, com perdas. Conserva a resolução e os fps.",
    ),
    "maximo": (
        "Máxima redução",
        "hevc",
        720,
        30,
        30,
        96,
        "Prioriza o espaço livre. Poderá perder detalhe em cenas rápidas.",
    ),
    "livre": (
        "Personalizado",
        "h264",
        0,
        0,
        23,
        128,
        "Escolha o formato, os limites e a qualidade da cópia.",
    ),
}
MODES = {
    "quality": "Qualidade visual",
    "percent": "Redução em %",
    "size": "Tamanho em MB",
    "smart": "Análise inteligente",
}


def tool(name: str) -> str:
    # No Windows nunca consultar o PATH, mesmo que a ferramenta esteja em falta.
    path = TOOLS / (name + ".exe")
    if os.name == "nt" or EMPACOTADO:
        if not path.is_file():
            raise MediaError(f"Falta {path.name}. Extraia novamente o ZIP completo.")
        return str(path)
    # Apenas para desenvolvimento e testes automatizados em POSIX.
    resolved = shutil.which(name)
    if not resolved:
        raise MediaError("Não foi encontrada a ferramenta de teste " + name)
    return resolved


class MediaError(Exception):
    pass


class Cancelled(Exception):
    pass


def human(n: float) -> str:
    for unit in ["B", "kB", "MB", "GB", "TB"]:
        if n < 1000 or unit == "TB":
            return f"{n:.{0 if unit == 'B' else 1}f} {unit}".replace(".", ",")
        n /= 1000


def clock(seconds: float) -> str:
    t = int(max(0, round(seconds)))
    return (f"{t // 3600}:" if t >= 3600 else "") + f"{t // 60 % 60:02}:{t % 60:02}"


def number(value, default=0.0):
    try:
        x = float(Fraction(str(value)))
        return x if math.isfinite(x) else default
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return default


@dataclass(frozen=True)
class Media:
    path: Path
    size: int
    duration: float
    width: int
    height: int
    fps: float
    codec: str
    audio: str
    vindex: int
    transfer: str
    created: str
    channels: int
    mtime_ns: int
    rotation: int = 0
    dolby: bool = False
    dv_only: bool = False
    other_tracks: int = 0
    sar: float = 1.0

    @property
    def hdr(self):
        return self.transfer in ("smpte2084", "arib-std-b67") or self.dv_only

    @property
    def short(self):
        fps = (
            (f"  ·  {self.fps:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " fps") if self.fps else ""
        )
        return (
            f"{self.width} × {self.height}{fps}  ·  {CODECS.get(self.codec, self.codec.upper()).split(' /')[0]}"
            + ("  ·  HDR" if self.hdr else "")
            + ("  ·  sem som" if not self.audio else "")
        )

    @classmethod
    def parse(cls, path, raw):
        info = json.loads(raw)
        streams = info.get("streams", [])
        vs = [
            s
            for s in streams
            if s.get("codec_type") == "video"
            and not s.get("disposition", {}).get("attached_pic")
            and s.get("width", 0) > 0
        ]
        if not vs:
            raise MediaError("O ficheiro não contém uma faixa de vídeo legível.")
        v = vs[0]
        fmt = info.get("format", {})
        audio = [s for s in streams if s.get("codec_type") == "audio"]
        aud = audio[0] if audio else {}
        tags = v.get("tags", {})
        meta = fmt.get("tags", {})
        side = v.get("side_data_list", [])
        rotation = (
            int(number(next((s["rotation"] for s in side if "rotation" in s), tags.get("rotate")))) % 360
        )
        width, height = v["width"], v["height"]
        sar = number(v.get("sample_aspect_ratio", "1:1").replace(":", "/"), 1) or 1
        if rotation in (90, 270):
            width, height, sar = height, width, 1 / sar
        duration = number(v.get("duration")) or number(fmt.get("duration"))
        if min(width, height) < 2 or duration <= 0:
            raise MediaError("Não foi possível determinar a resolução ou a duração do vídeo.")
        stat = path.stat()
        dv = next((s for s in side if "dv_profile" in s), {})
        return cls(
            path,
            stat.st_size,
            duration,
            width,
            height,
            number(v.get("avg_frame_rate")) or number(v.get("r_frame_rate")),
            v.get("codec_name", "?"),
            aud.get("codec_name", "som" if audio else ""),
            v["index"],
            v.get("color_transfer", ""),
            meta.get("creation_time") or tags.get("creation_time", ""),
            aud.get("channels", 0),
            stat.st_mtime_ns,
            rotation,
            bool(dv),
            int(dv.get("dv_profile", 0)) == 5,
            len(vs) - 1 + max(0, len(audio) - 1) + sum(s.get("codec_type") == "subtitle" for s in streams),
            sar,
        )


@dataclass(frozen=True)
class Options:
    profile: str = "equilibrado"
    codec: str = "h264"
    limit: int = 1080
    fps: int = 0
    quality: int = 23
    audio: int = 128
    device: str = "auto"
    mode: str = "quality"
    percent: int = 90
    mb: float = 100
    destination: str = ""
    verify: bool = True
    skip_larger: bool = True
    hdr_mode: str = "auto"

    @property
    def targeted(self):
        return self.mode in ("percent", "size")

    def out_dir(self, src: Media):
        return Path(self.destination) if self.destination else src.path.parent / "Comprimidos"

    def keep_hdr(self, src: Media):
        return src.hdr and self.codec != "h264" and self.hdr_mode != "sdr"

    def geometry(self, src: Media):
        # Representação em píxeis quadrados, sem ampliar um eixo de origem.
        w, h = src.width * min(1.0, src.sar), src.height / max(1.0, src.sar)
        factor = min(1.0, self.limit / min(w, h), self.limit * (16 / 9) / max(w, h)) if self.limit else 1.0
        return tuple(max(2, min(int(n) // 2 * 2, 2 * round(n * factor / 2))) for n in (w, h))

    def target(self, src: Media):
        if self.mode == "percent":
            return round(src.size * (100 - self.percent) / 100)
        if self.mode == "size":
            return round(self.mb * 1_000_000)
        return None

    def rates(self, src: Media):
        """Devolve kbit/s de vídeo e áudio. Reserva espaço para o contentor MP4."""
        if not self.targeted:
            return 0, self.audio if src.audio else 0
        size = self.target(src)
        if size <= 0 or size >= src.size:
            raise MediaError("Escolha um tamanho inferior ao do original ou use o modo de qualidade.")
        total = (size * 0.987 - 2500) * 8 / src.duration / 1000
        audio = min(self.audio, max(48, int(total * 0.23 // 8) * 8)) if src.audio else 0
        if total - audio < 65:
            raise MediaError(
                "O tamanho é demasiado pequeno para a duração. Aumente o tamanho ou reduza a percentagem."
            )
        return int(total - audio), audio

    def filters(self, src: Media, device: str, preview=False):
        w, h = self.geometry(src)
        chain = []
        if self.fps and src.fps > self.fps * 1.001:
            chain.append("fps=" + str(self.fps))
        ten = self.keep_hdr(src) and not preview
        if src.hdr and not ten:
            chain.append(tonemap(src.transfer))
        if (w, h) != (src.width, src.height):
            chain.append(f"scale={w}:{h}:flags=lanczos")
        chain.append("setsar=1")
        if ten:
            fmt = "yuv420p10le" if device == "cpu" else "p010le"
        else:
            fmt = "nv12" if device in ("qsv", "amf") else "yuv420p"
        chain.append("format=" + fmt)
        return ",".join(chain)


def tonemap(transfer):
    trc = "arib-std-b67" if transfer == "arib-std-b67" else "smpte2084"
    return (
        f"zscale=pin=2020:min=2020_ncl:tin={trc}:t=linear:npl=100,format=gbrpf32,"
        "zscale=p=709,tonemap=tonemap=mobius:desat=2,zscale=t=709:m=709:r=tv,format=yuv420p"
    )


def encoder(codec, device):
    return SOFTWARE[codec] if device == "cpu" else codec + "_" + device


def encode_args(opt: Options, device: str, q: int, bitrate: int, step=0):
    """Parâmetros por implementação. As escalas de qualidade são aproximadas."""
    codec = opt.codec
    args = ["-c:v", encoder(codec, device)]
    if device == "cpu":
        args += ["-preset", "8" if codec == "av1" else "medium"]
        if codec == "av1":
            args += ["-svtav1-params", "lp=4"]
        if codec == "hevc":
            hp = "log-level=error:pools=4"
            if step:
                hp += f":pass={step}:stats=taxa.log"
            args += ["-x265-params", hp]
        if step and codec == "h264":
            args += ["-pass:v:0", str(step), "-passlogfile:v:0", "taxa"]
        if not bitrate:
            args += ["-crf", str(q + 7 if codec == "av1" else q)]
    elif device == "nvenc":
        args += ["-preset", "p5", "-rc", "vbr"]
        if not bitrate:
            args += ["-cq", str(q), "-b:v", "0"]
    elif device == "qsv":
        args += ["-preset", "medium"]
        if not bitrate:
            args += ["-global_quality", str(q)]
    elif device == "amf":
        args += ["-quality", "quality"]
        if not bitrate:
            qp = q * 4 if codec == "av1" else q
            args += ["-rc", "cqp", "-qp_i", str(qp), "-qp_p", str(qp)]
        else:
            args += ["-rc", "vbr_peak"]
    if bitrate:
        args += ["-b:v", f"{bitrate}k"]
        if device != "cpu":
            args += ["-maxrate", f"{2 * bitrate}k", "-bufsize", f"{4 * bitrate}k"]
    return args
