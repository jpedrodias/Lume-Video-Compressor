"""Componentes de vídeo do executável. Verificar nunca estabelece uma ligação."""

import json
import shutil
import tempfile
from pathlib import Path

from scripts.dependencias import LOCK, manifesto, sha, transferir

from .ambiente import FERRAMENTAS
from .media import MediaError
from .motor import Runner


class Pacote:
    def __init__(self, grupo, raiz=FERRAMENTAS):
        if grupo not in ("ffmpeg", "nvenc13"):
            raise ValueError(grupo)
        self.grupo = grupo
        self.destino = raiz / grupo
        plano = json.loads(LOCK.read_text(encoding="utf-8"))
        self.arquivo = plano[grupo]
        self.extrator = plano["seven"]
        self.total = self.arquivo["size"] + self.extrator["size"]
        self.ficheiros = {
            nome.split("/", 1)[1]: soma
            for nome, soma in manifesto().items()
            if nome.startswith(grupo + "/")
        }
        essenciais = {"ffmpeg.exe", "README.txt", "LICENSE"}
        if grupo == "ffmpeg":
            essenciais.update(("ffprobe.exe", "ffplay.exe"))
        if not essenciais <= self.ficheiros.keys() or any("/" in n for n in self.ficheiros):
            raise ValueError("Manifesto das ferramentas incompleto.")

    def pendentes(self):
        pasta = self.destino
        if pasta.resolve() != pasta or pasta.is_symlink() or pasta.is_junction():
            raise MediaError("A pasta de ferramentas foi redirecionada. Utilize uma pasta local.")
        if not pasta.exists():
            return list(self.ficheiros)
        if not pasta.is_dir():
            raise MediaError("Existe um ficheiro no lugar da pasta de ferramentas.")
        # Não misturar DLL desconhecidas com os binários validados nem apagar dados alheios.
        for item in pasta.iterdir():
            if item.name not in self.ficheiros or item.is_symlink() or not item.is_file():
                raise MediaError(
                    f"A pasta {pasta} contém elementos inesperados. "
                    "Mova-os para outra pasta e volte a tentar."
                )
        return [
            nome for nome, soma in self.ficheiros.items()
            if not (pasta / nome).is_file() or sha(pasta / nome) != soma
        ]

    def _descarregar(self, pasta, runner, progresso):
        nome = self.arquivo["url"].rsplit("/", 1)[1]
        arquivo, extrator = pasta / nome, pasta / "7zr.exe"
        base = 0
        for spec, destino in ((self.arquivo, arquivo), (self.extrator, extrator)):
            runner.check()
            with destino.open("xb") as out:
                transferir(
                    spec, spec["url"], out, timeout=15, verificar=runner.check,
                    progresso=lambda n: progresso("A descarregar " + destino.name, base + n),
                )
            runner.check()
            if sha(destino) != spec["sha256"]:
                raise MediaError("A verificação do arquivo falhou.")
            base += spec["size"]
        progresso("A extrair os ficheiros verificados…", self.total)
        entradas = [
            f"{arquivo.stem}/{'' if item in ('README.txt', 'LICENSE') else 'bin/'}{item}"
            for item in self.ficheiros
        ]
        runner.run(
            [extrator, "x", "-y", "-bso0", f"-o{pasta / 'origem'}", arquivo, *entradas],
            cwd=pasta, timeout=120,
        )
        return pasta / "origem" / arquivo.stem

    def instalar(self, origem, runner: Runner, progresso):
        """Só a escolha explícita de descarregar passa origem=None."""
        runner.check()
        faltam = self.pendentes()
        if not faltam:
            return
        raiz = self.destino.parent
        raiz.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".lume-instalar-", dir=raiz) as tmp:
            pasta = Path(tmp)
            if origem is None:
                origem = self._descarregar(pasta, runner, progresso)
            elif (origem / self.grupo).is_dir():
                origem = origem / self.grupo
            nova = pasta / "verificada"
            nova.mkdir()
            progresso("A verificar os ficheiros…", self.total)
            for nome, soma in self.ficheiros.items():
                runner.check()
                src = origem / nome
                if nome not in ("README.txt", "LICENSE") and (origem / "bin").is_dir():
                    src = origem / "bin" / nome
                if not src.is_file() or src.is_symlink():
                    raise MediaError(f"Falta {nome}. Escolha a pasta completa da versão indicada.")
                alvo = nova / nome
                shutil.copyfile(src, alvo)
                if sha(alvo) != soma:
                    raise MediaError(f"A soma SHA-256 de {nome} não corresponde à versão prevista.")
            runner.check()
            # Só publicar após verificar o conjunto completo. A reserva fica fora dos
            # temporários para sobreviver também a uma falha ao repor a pasta antiga.
            if not self.pendentes():
                return
            runner.check()
            if not self.destino.exists():
                nova.rename(self.destino)
                return
            reserva = Path(tempfile.mkdtemp(prefix=".lume-anterior-", dir=raiz))
            antiga = reserva / self.grupo
            try:
                self.destino.rename(antiga)
                try:
                    nova.rename(self.destino)
                except OSError:
                    antiga.rename(self.destino)
                    raise
                for nome in self.ficheiros:
                    (antiga / nome).unlink(missing_ok=True)
                antiga.rmdir()
            finally:
                if not antiga.exists():
                    reserva.rmdir()
