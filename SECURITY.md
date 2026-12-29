# Security and privacy · Segurança e privacidade

Use **Security → Report a vulnerability** on GitHub if the repository has private reporting enabled. If it is unavailable, ask the maintainer to enable private reporting without posting the details publicly. Include the affected version, operating system and a minimal description. Do not upload personal videos, addresses, tokens or full logs.

The desktop app processes files locally. The source setup contacts the package hosts listed in [scripts/dependencias.json](scripts/dependencias.json). The local settings, history and logs can contain full file paths. They live in `dados` or `%LOCALAPPDATA%\Lume\dados`.

For ordinary bugs, use the public issue form after removing identifying information. For build issues, include only relevant error messages. Checksums help detect file changes. The executable is unsigned.

## Português

Para comunicar uma vulnerabilidade, usa **Security → Report a vulnerability** se a opção estiver disponível. Se não estiver, pede ao responsável pelo repositório que ative o canal privado, sem divulgar pormenores em público. Indica a versão, o sistema operativo e uma descrição mínima do problema.

A preparação inicial do código-fonte contacta os fornecedores indicados no manifesto. A utilização da aplicação é local. As preferências, o histórico e os registos podem incluir caminhos completos. Não partilhes vídeos pessoais, credenciais, endereços ou registos integrais. Para erros de utilização, remove os dados pessoais antes de preencher o formulário público.
