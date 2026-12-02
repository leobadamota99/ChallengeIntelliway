# 8. Planejamento das próximas etapas

## Responsabilidades

Cada integrante é **dono** de uma frente, ligada a uma disciplina do curso, e responde por ela do começo ao fim. Ser dono não quer dizer trabalhar sozinho: toda entrega importante é revisada por outra pessoa do grupo (coluna "Revisor").

| Integrante | Frente principal | Disciplinas | Revisor |
|---|---|---|---|
| **Bernardo Naves Doti Avelar** | Motor de detecção: dataset, baselines, fine-tuning, métricas e limites | PCV (NLP) | Laura |
| **David Eduardo da Silva Correia** | API, banco, Docker e robô RPA | AIRPA + arquitetura | Leticia |
| **Laura de Andrade Castilho** | IA generativa (sintéticos, avaliador LLM, RAG simulado), governança e coordenação das entregas | GAN + GBA | Bernardo |
| **Leticia Grossi Dornelas** | Portal administrativo (React) e deploy | FEMD | David |
| **Leonardo Borges Alves da Mota** | Fluxo de imagem/PDF (OCR) e de áudio (transcrição) | VC + PCV (fala) | Bernardo |

Algumas tarefas são de todos: escrever e revisar exemplos do dataset, testar a API e revisar a documentação de cada Sprint.

## Visão geral das Sprints

| Sprint | Foco | O que precisa estar pronto no fim |
|---|---|---|
| **1 · Fundações** (atual) | Entender o problema e planejar | Esta documentação: problema, User Stories, dados, estratégia do motor, arquitetura, contrato da API, wireframes, riscos e planejamento |
| **2 · Inteligência** | Motor e primeira versão da API | Dataset v1 dividido, baselines e DeBERTa ajustado com tabela de evolução, limites definidos, `POST /v1/analyze` funcionando com texto, OCR básico integrado |
| **3 · Serviço** | API completa e portal MVP | Autenticação, rate limit e erros na API, arquivos (imagem, PDF, áudio), textos longos, portal com login, painel, histórico e revisão, avaliador LLM v1, robô RPA ponta a ponta, Docker Compose |
| **4 · Produção** | Refinamento, governança e entrega final | Perfis de acesso, exportação, trecho malicioso no portal, retreino com dados do portal (deberta-lora-v3), relatório do modelo, testes automatizados, deploy e demo final |

## Tarefas por Sprint

### Sprint 1: Fundações (atual)

| Tarefa | Responsável |
|---|---|
| Entendimento do problema e modelo de ameaça | Laura |
| Seleção e detalhamento das User Stories | Todos (consolidado por Laura) |
| Plano do dataset e exemplos ilustrativos | Bernardo |
| Pré-processamento e estratégia do motor | Bernardo |
| Arquitetura, contrato da API e fluxo do robô RPA | David |
| Fluxo de imagem (OCR) e plano de áudio | Leonardo |
| Wireframes do portal e navegação | Leticia |
| Riscos e governança | Laura |
| README e entrega | Laura (coordenação) |

### Sprint 2: Inteligência

| Tarefa | Responsável | User Story |
|---|---|---|
| Traduzir o `deepset/prompt-injections` e revisar uma amostra | Bernardo | US-MOT-01 |
| Escrever exemplos próprios e hard negatives (~60 por pessoa) | Todos | US-MOT-01 |
| Gerar e revisar os exemplos sintéticos | Laura | US-MOT-01 |
| Deduplicar e dividir em treino/validação/teste por `grupo_id` e congelar o teste | Bernardo | US-MOT-01 |
| Baseline de regras e baseline TF-IDF + Regressão Logística | Bernardo | US-MOT-02 |
| Avaliar o DeBERTa original e fazer o fine-tuning com LoRA (v1 e v2) no Colab | Bernardo | US-MOT-02 |
| Notebook de avaliação: métricas, ROC, escolha dos limites e tabela de evolução | Bernardo | US-MOT-03 |
| Estrutura da API em FastAPI, `POST /v1/analyze` com texto e `GET /health` | David | US-API-01, 03 |
| Banco PostgreSQL com a tabela `analises` e gravação de cada análise | David | US-API-01 |
| Pipeline de OCR (OpenCV + Tesseract) e conjunto de ~20 imagens de teste | Leonardo | US-MOT-04 |
| Montar a base de documentos do RAG simulado | Laura | Seção 11.1 |
| Front simples consumindo a API (tela de teste de análise) | Leticia | — |

### Sprint 3: Serviço

| Tarefa | Responsável | User Story |
|---|---|---|
| Autenticação por API key, rate limit, validação e padrão de erros | David | US-API-02, 03 |
| Upload de arquivos (multipart), conferência do tipo real e respostas 415/422 | David + Leonardo | US-MOT-04 |
| Divisão de textos longos em janelas e `flagged_segments` na resposta | Bernardo | P2 |
| Transcrição de áudio com faster-whisper e ~15 áudios de teste gerados com Piper | Leonardo | US-MOT-05 |
| Avaliação separando erros de OCR/transcrição de erros do motor | Leonardo | US-MOT-04, 05 |
| Avaliador LLM v1: prompt, saída em JSON e job em lote | Laura | US-ADM-04 |
| Rotas `/admin/*` (login JWT, histórico, detalhe, métricas, revisão) | David | US-ADM-01 a 04 |
| Portal MVP: login, painel, histórico, detalhe e revisão humana | Leticia | US-ADM-01 a 04 |
| Robô RPA ponta a ponta (e-mail e web → API → seguir, reter ou descartar) | David | Seção 11.1 |
| Demonstração do RAG simulado consultando a API | Laura | Seção 11.1 |
| Docker Compose com api, db, portal e avaliador | David | US-ENT-01 |
| Script de tráfego simulado para popular o portal | Bernardo | US-ADM-02 |

### Sprint 4: Produção

| Tarefa | Responsável | User Story |
|---|---|---|
| Perfis analista/administrador no portal e no backend | Leticia + David | US-ADM-01 |
| Exportação CSV/JSON com filtros | David | US-ADM-05 |
| Destaque do trecho malicioso no detalhe | Leticia | P2 |
| Indicadores de deriva e desempenho por origem e idioma no painel | Leticia + Laura | US-ADM-02 |
| Retreino com os dados exportados (deberta-lora-v3) e comparação com a versão anterior | Bernardo | US-MOT-02, 03 |
| Conferência de uma amostra dos rótulos do LLM e avaliação do avaliador | Laura | US-ADM-04 |
| Mascaramento de dados pessoais, rotina de retenção e trilha de auditoria | David + Laura | RNF-GOV-01 |
| Testes automatizados da API e do motor | David + Bernardo | RNF-TST-01 |
| Medição de latência (P50/P95) e documentação | Leonardo | RNF-PERF-01 |
| Relatório do modelo e fichas das versões | Bernardo + Laura | US-ENT-02 |
| Deploy do portal em ambiente acessível à banca | Leticia | Seção 11 |
| README final, vídeo e demonstração ponta a ponta | Todos | US-ENT-02 |

## Organização do trabalho

- **Kanban no Trello** com as colunas *Backlog → A fazer (Sprint atual) → Fazendo → Em revisão → Feito*. Cada cartão tem responsável, etiqueta da frente (Motor, API, Portal, OCR/Áudio, IA Generativa, Governança) e o ID da User Story, quando houver.
- **Uma tarefa só vai para "Feito"** depois de revisada pelo revisor da frente.
- **Reunião rápida semanal** para atualizar o quadro e destravar o que estiver parado.
- **Repositório:** cada frente trabalha em sua própria branch, e as mudanças entram na `main` por pull request revisado.

## Riscos do cronograma

| Risco | Plano |
|---|---|
| O fine-tuning não melhorar o suficiente em português | Plano B já previsto: testar mDeBERTa ou BERTimbau na própria Sprint 2 |
| Limite de uso da GPU gratuita do Colab | Treinos curtos com LoRA, checkpoints salvos no Google Drive e treinos distribuídos entre contas do grupo |
| Atraso no portal travar a demonstração | O Swagger e o robô RPA já demonstram a API sozinhos. O portal entra por cima. |
| Custo do LLM avaliador | Usar um modelo barato e rodar sob demanda na demonstração. A Batch API fica documentada como opção para produção. |
