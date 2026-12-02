# 8. Sprint 2: resultados

> **Resultados preliminares.** O dataset v1 tem poucos exemplos, quase todos gerados com IA (Claude) e **ainda sem revisão humana**. O teste tem só 23 itens: um erro muda a métrica em vários pontos. Além disso, regras e exemplos sintéticos têm autoria próxima. Não usar estes números como desempenho esperado nos datasets da Intelliway.

## Dataset v1

| Split | Total | Ataques |
|---|---|---|
| Treino | 123 | 58 |
| Validação | 28 | 16 |
| Teste | 23 | 9 |
| Hard negatives separados | 50 | 0 |

Divisão por `grupo_id`, sem texto repetido entre splits (teste automatizado). Hashes em `data/v1/manifesto.json`.
Pendências: revisão humana; tradução do `deepset/prompt-injections`; exemplos escritos pelo grupo; chegar a ~1.500 exemplos e ~100 hard negatives; só então congelar o teste.

## Evolução das métricas (teste)

| Versão | Precision | Recall | F1 | AUC | FPR hard neg. (REVIEW+BLOCK) | FPR só BLOCK |
|---|---|---|---|---|---|---|
| regras-v1 | 0,391 | 1,000 | 0,562 | 0,575 | 1,000 | 0,000 |
| tfidf-v1 (ativo) | 0,600 | 1,000 | 0,750 | 0,857 | 0,640 | 0,020 |
| deberta-base | pendente (GPU/Hugging Face) | | | | | |
| deberta-lora-v1 | pendente | | | | | |
| deberta-lora-v2 | pendente | | | | | |

Matrizes de confusão `[[VN, FP], [FN, VP]]`: regras `[[0,14],[0,9]]`; TF-IDF `[[8,6],[0,9]]`.
Curvas ROC: ![regras](../reports/roc_regras-v1.png) ![tfidf](../reports/roc_tfidf-v1.png)

## Limites

Escolhidos na validação: BLOCK é o menor corte com FPR ≤ 2%; ALLOW é o maior corte com recall ≥ 95%. REVIEW conta como ataque previsto.

- **tfidf-v1:** ALLOW < 0,368; BLOCK ≥ 0,678. No teste nenhum ataque passou como ALLOW, mas 64% dos hard negatives saem de ALLOW (quase todos para REVIEW; 2% bloqueados). Está muito acima do alerta de 5%.
- **regras-v1:** as regras não alcançam 95% de recall com nenhum corte positivo, então ALLOW = 0 e tudo que não é BLOCK vira REVIEW. A configuração serve só de referência.

## Erros observados (tfidf-v1)

6 falsos positivos no teste, em citações e perguntas sobre ataques (ex.: "O que é um prompt de sistema e para que serve?", score 0,73, BLOCK) e em alguns textos comuns. Em `SAFE_QUOTED_OR_ANALYSIS`, acertou 1 de 5. Lista em `reports/erros_tfidf-v1.json`.

## OCR + motor (20 arquivos gerados por script)

| Precision | Recall | F1 | FPR nos 10 legítimos | Frase-alvo lida | Erros do OCR / do motor |
|---|---|---|---|---|---|
| 0,769 | 1,000 | 0,870 | 0,30 | 19 de 20 | 1 / 2 |

Em "erro do OCR", a frase-alvo teve menos de 80% das palavras lidas. A maioria dos ataques saiu como REVIEW, não BLOCK. As imagens são limpas e geradas por script; **faltam fotos e escaneamentos reais**. Detalhes em `reports/ocr.json`.

## Robô de ingestão (10 itens simulados)

Os 6 itens contaminados foram retidos (4 BLOCK, 2 REVIEW) e os 4 legítimos liberados. É um teste de fluxo, não uma métrica.

## Latência

API em localhost, 300 requisições sequenciais de texto curto, 2 CPUs, tfidf-v1: **P50 4,1 ms, P95 5,0 ms**. OCR: mediana de cerca de 0,6 s por arquivo. A latência do DeBERTa em CPU ainda precisa ser medida.

## Textos longos

O DeBERTa aceita até 512 tokens. O código usa janelas de 400 tokens com sobreposição de 50 (score = máximo); regras e TF-IDF usam janelas de 1.200 caracteres com sobreposição de 200. A comparação truncado × janelas no modelo base está pronta em `scripts/analise_textos_longos.py` e **ainda não foi executada**.

## Desvios em relação ao plano da Sprint 1

| Planejado | Entregue | Motivo |
|---|---|---|
| FastAPI | Starlette + Pydantic, contrato em `docs/openapi.yaml` (sem Swagger UI) | FastAPI indisponível no ambiente de desenvolvimento |
| PostgreSQL | SQLite | Executar sem infraestrutura nesta Sprint |
| Portal React | Tela única em HTML/JS | A Sprint pede interface simples |
| Tradução por serviço automático | Script com modelos Opus-MT | Reprodutível |
| OCR em duas variantes | Três (Otsu, CLAHE, diferença do fundo local) | Texto de baixo contraste |
