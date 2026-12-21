# Third-party notices

The project MIT license covers original project code. External software and data retain their licenses. This inventory is based on local distribution metadata and the npm lockfile. No third-party binaries are distributed as source files in this project.

| Package or resource | Version or scope | License |
|---|---|---|
| FastAPI, Pydantic | 0.168.0, 2.14.4 | MIT |
| Starlette, Uvicorn | 1.10.0, 0.56.0 | BSD-3-Clause |
| python-dotenv | 1.2.4 | BSD-3-Clause |
| [pySigma](https://github.com/SigmaHQ/pySigma) | 1.5.1 | LGPL-2.1-only |
| PyYAML | 6.0.4 | MIT |
| ReportLab | 4.5.1 | BSD |
| DiskCache | 5.6.3, via pySigma | Apache-2.0 |
| React, React DOM, Vite | 19.3.1, 19.3.1, 7.3.8 | MIT |
| Lucide React | 0.577.0 | ISC |
| TypeScript, Playwright Core | 5.9.3, 1.66.0 | Apache-2.0 |
| Biome, tsx | 2.6.11, 4.23.16 | MIT OR Apache-2.0, MIT |
| pytest, httpx2 | 9.2.0, 2.18.1 | MIT, BSD-3-Clause |

The project imports the unmodified pySigma package. Preserve its license, replacement rights and applicable source notices if packaging it for distribution. Other transitive dependencies have separate notices, including certifi under MPL-2.0 and Pillow under MIT-CMU. Review the installed package license files and preserve all applicable notices before distributing any bundle. PyMuPDF was used only to inspect PDFs during development and is not imported by the app. Bandit, pip-audit and Ruff are separate audit tools.

ATT&CK® and MITRE ATT&CK® are registered trademarks of The MITRE Corporation. © 2026 The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation. See the [local license](MITRE-LICENSE.txt), [official terms](https://attack.mitre.org/resources/terms-of-use/) and [mapping source table](PHASES-2-4.md). The project contains local summaries and technique metadata. MITRE does not endorse this project. The Sigma examples are local educational templates rather than imported community rules.
