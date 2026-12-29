# Contributing · Como contribuir

English and Portuguese are both welcome. For a first change, pick one reproducible problem and describe the result you expect. Use the issue forms for bugs or suggestions and [report security problems privately](SECURITY.md).

## Development on Windows x64

1. Fork the repository, clone your fork into a short local path and create a branch.
2. Run `Obter_ferramentas.bat` once. It uses Windows PowerShell for the initial Python download. Everything is verified locally against the pinned hashes.
3. Run `Iniciar.bat` and reproduce the problem using generated or non-private video. Add a regression test when changing behaviour.
4. Run the checks below from the root in `cmd.exe`. A build also tests the packaged app in a clean working directory.

```bat
ferramentas\python\python.exe -I -B testes\repositorio.py
Testar.bat --sem-pausa
Construir_EXE.bat --sem-pausa
```

Keep the interface in European Portuguese. Keep both READMEs aligned. If you add a distributed file, include it in `FILES` in [scripts/distribuir.py](scripts/distribuir.py). Read [AGENTS.md](AGENTS.md) for the architecture, encoder selection and release checks.

## Before opening a pull request

- Tell us which Windows version, GPU and codecs you tested. Mark simulations and skipped checks.
- Keep the CPU path functional. Never overwrite an original video. A cancelled job must leave completed copies intact.
- Keep video processing offline. Allow downloads only after explicit consent in the tools dialog or during developer setup.
- Check `git diff --cached --stat` for media, logs, local folders, credentials and downloaded tools. Do not attach real user videos or unredacted diagnostics.
- Pin changed dependency versions and verify their provenance. Update the requirements, manifest, source references and test cases together.
- Contribute only material you can share under the [project licence](LICENSE). Keep third-party notices intact.

## Guia rápido em português

Podes apresentar uma sugestão, comunicar um erro ou enviar uma alteração em português. Descreve o problema, o que esperavas e o que aconteceu. Para começar, faz uma cópia do repositório, cria um ramo e executa `Obter_ferramentas.bat`. Usa os três comandos acima para validar as alterações.

Conserva os originais, o funcionamento local e a alternativa de codificação no CPU. Distingue os testes em gráficas reais dos casos simulados. Remove caminhos pessoais e dados privados das capturas. Se acrescentares ficheiros ao projeto, atualiza a lista de distribuição. Consulta o [guia de publicação](docs/PUBLICAR.md) para testar uma versão completa.
