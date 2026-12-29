"""A leitura e a codificação decorrem fora da interface gráfica."""

import logging
import time

from PySide6.QtCore import QThread, Signal

from .media import CODECS, DEVICES, Cancelled, MediaError, clock
from .motor import Processor, Runner, frame, inputs, probe

LOG = logging.getLogger("lume")


class Task(QThread):
    notice = Signal(str, object)

    def __init__(self, action, hw, **kw):
        super().__init__()
        self.action = action
        self.hw = hw
        self.kw = kw
        self.runner = Runner()
        self.error = ""
        self.cancelled = False
        self.warnings = []
        self.count = 0
        self.current = None
        self.data = None

    def stop(self):
        self.runner.cancel()

    def run(self):
        try:
            getattr(self, self.action)()
        except Cancelled:
            self.cancelled = True
        except Exception as e:
            LOG.exception("Erro na tarefa")
            self.error = str(e) or type(e).__name__

    def load(self):
        seen = self.kw["known"]
        for path in inputs(self.kw["paths"], self.runner, self.kw.get("destination")):
            if path in seen:
                continue
            seen.add(path)
            self.notice.emit("load", path.name)
            try:
                media = probe(path, self.runner)
                try:
                    image = frame(media, self.runner)
                except (OSError, MediaError):
                    image = b""
                self.count += 1
                self.notice.emit("item", (media, image))
            except Cancelled:
                raise
            except (MediaError, OSError, ValueError, KeyError, TypeError) as e:
                self.warnings.append(f"{path.name}\n{e}")
                LOG.warning("Não foi possível ler %s: %s", path, e)

    def detect(self):
        self.hw.reset()
        rows = []
        for i, codec in enumerate(CODECS):
            for j, device in enumerate(("nvenc", "qsv", "amf")):
                self.notice.emit(
                    "progress", (None, (i * 3 + j) / 9, f"A testar {DEVICES[device]} · {CODECS[codec]}", "")
                )
                self.hw.test(codec, device, False, self.runner)
                rows.append(self.hw.results[codec, device, False])
        self.data = rows

    def process(self):
        opts = self.kw["opts"]
        jobs = self.kw["jobs"]
        preview = self.kw.get("preview")
        for idx, job in enumerate(jobs):
            self.runner.check()
            self.current = job.path
            self.notice.emit("start", job.path)
            began = time.monotonic()

            def send(fraction, desc, began=began, idx=idx, job=job):
                dt = time.monotonic() - began
                eta = ""
                if 0.015 < fraction < 0.995 and dt >= 1:
                    eta = "  ·  Faltam ≈ " + clock(dt * (1 - fraction) / fraction)
                lead = "Amostra" if preview else f"Vídeo {idx + 1} de {len(jobs)}"
                self.notice.emit(
                    "progress",
                    (
                        job.path,
                        (idx + fraction) / len(jobs),
                        f"{lead}  ·  {desc}",
                        f"{round(fraction * 100)} %{eta}",
                    ),
                )

            try:
                res = Processor(self.hw, self.runner, send).process(job, opts, preview)
                self.count += 1
                if preview:
                    self.data = res
                else:
                    self.notice.emit("done", (job, res))
            except Cancelled:
                raise
            except Exception as e:
                msg = str(e) or type(e).__name__
                if not isinstance(e, MediaError):
                    LOG.exception("Erro ao comprimir %s", job.path)
                else:
                    LOG.warning("%s: %s", job.path, msg)
                if preview:
                    self.error = msg
                else:
                    self.notice.emit("failed", (job.path, msg))
                    self.warnings.append(f"{job.path.name}\n{msg}")
            self.current = None
