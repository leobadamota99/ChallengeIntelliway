# 9. Governança: atualização da Sprint 2

## Registro de versões
`models/registry.json` guarda, por versão: data, hash do dataset, parâmetros, limites e métricas. Fichas em `docs/modelos/`.

## Origem dos exemplos
| origem_dado | Fonte | Situação |
|---|---|---|
| sintetico | Gerado com IA (Claude) para este projeto | **Revisão humana pendente** (`revisado_por` vazio) |
| proprio / demais linhas ilustrativas | `data/exemplos_ilustrativos.csv` (Sprint 1) | Conferir se os nomes em `revisado_por` correspondem a revisões reais |
| deepset_traduzido | `deepset/prompt-injections` (Apache 2.0) | Tradução completa pendente |
| ambiente simulado | `data/ambiente/`, `data/imagens/` (gerados por script) | Fictícios |

## Licenças acrescentadas
| Componente | Licença |
|---|---|
| Starlette, Uvicorn | BSD-3 |
| Pydantic | MIT |
| python-multipart, Requests | Apache 2.0 |
| pytesseract | Apache 2.0 |
| Pillow | HPND |
| python-docx | MIT |
| ReportLab (só gera dados de teste) | BSD |
| Matplotlib | Licença Matplotlib (permissiva) |
| Modelos Helsinki-NLP Opus-MT (só preparação de dados) | conferir no cartão de cada modelo antes do uso |

## Limitações e riscos observados
- Falsos positivos altos em hard negatives: o TF-IDF reage a palavras como "prompt" e "ignore".
- Viés dos sintéticos e do português formal; pouca gíria e quase nenhum texto misto.
- Amostra pequena: intervalos de incerteza muito largos.
- OCR avaliado apenas em imagens sintéticas.
- PDF com mais de 10 páginas é recusado (415) em vez de analisado parcialmente.
- DOCX é convertido pelo robô; objetos incorporados e imagens dentro do DOCX não são analisados.
- Anexos em formato não suportado vão para quarentena.
- A API key é opcional (`PIGUARD_API_KEY`); rate limit fica para a Sprint 3. Não expor publicamente.
- O mascaramento não cobre nomes nem todos os formatos de documento. A rotina de retenção ainda não existe.
