# 10. Planejamento atualizado e roteiro do vídeo

Copiar para o [Trello](https://trello.com/invite/b/68f8181a49a3aeec904c94da/ATTI34906261be9c357cf77e81b88f7a1da56F5CF5C5/trabalhos-fiap) e ajustar com o grupo.

## Código pronto, aguardando revisão do dono da frente
Baselines, avaliação e registro (Bernardo) · API e robô (David) · interface (Leticia) · OCR e imagens (Leonardo) · governança (Laura)

## Pendente na Sprint 2
| Tarefa | Responsável |
|---|---|
| Revisar sintéticos e preencher `revisado_por`; escrever ~60 exemplos por pessoa | Todos |
| Traduzir o deepset, revisar, remontar e congelar o teste | Bernardo |
| Treinar `deberta-lora-v1` e `v2` no Colab, avaliar, medir latência e textos longos | Bernardo |
| Fotos e escaneamentos reais para o OCR | Leonardo |
| Testar o robô com uma caixa IMAP de teste | David |
| Adequar ao template oficial, repositório privado e convite ao `fiap-tutoria` | Laura |
| Gravar o vídeo e colocar o link no README | Todos |

## Sprint 3
David: autenticação completa, rate limit, PostgreSQL, Docker Compose, web scraping. Leticia: portal React. Laura: avaliador LLM e RAG simulado. Leonardo: áudio. Bernardo: tráfego simulado e melhoria em hard negatives.

## Roteiro do vídeo (até 5 min, narração humana)
1. 0:00 Problema e o que mudou desde a Sprint 1.
2. 0:40 API no ar: um ataque, um texto legítimo e um hard negative; mostrar também um erro.
3. 1:50 Imagem com texto pequeno enviada pela interface.
4. 2:30 Robô processando e-mails e documentos; abrir `decisoes.csv`.
5. 3:20 Tabela de evolução, ROC e escolha dos limites.
6. 4:20 Limitações e próximos passos.
