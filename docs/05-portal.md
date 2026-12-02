# 6. Portal administrativo: wireframes

O portal é onde o modelo é avaliado com dados reais. Ele é feito em **React** e conversa apenas com as rotas `/admin/*` do backend. Ele nunca acessa o banco ou o motor diretamente. Os wireframes abaixo são de baixa fidelidade: mostram **o que** aparece em cada tela e onde, não o visual final. Os números são ilustrativos.

## Navegação

```mermaid
flowchart LR
    L["Login"] -->|"JWT válido"| P["Painel de desempenho"]
    P <--> H["Histórico"]
    P <--> R["Revisão humana"]
    H -->|"clique na linha"| D["Detalhe da análise"]
    R -->|"abrir detalhe"| D
    D -->|"caso divergente:<br/>revisar"| R
    H -->|"botão Exportar<br/>(administrador)"| E["Exportação CSV / JSON"]
    P -->|"menu<br/>(administrador)"| U["Usuários e chaves de API"]
```

Todas as telas têm o mesmo menu lateral: Painel, Histórico, Revisão (com o número de casos pendentes), Exportação e Usuários e chaves. Os dois últimos só aparecem para o **administrador**. Sem token válido, qualquer rota volta para o login.

## Telas

### 1. Login

![Wireframe da tela de login](wireframes/01-login.svg)

Usuário e senha geram um token JWT com o perfil (analista ou administrador). Em caso de erro, a mensagem é genérica ("usuário ou senha inválidos"), para não revelar se o usuário existe.

### 2. Painel de desempenho

![Wireframe do painel de desempenho](wireframes/02-painel.svg)

Responde à pergunta do product owner: **o modelo está acertando?** Tem filtros de período, versão e origem no topo e, abaixo:

| Bloco | O que mostra | Requisito |
|---|---|---|
| Cards de resumo | Total de análises, % de ALLOW/REVIEW/BLOCK, latência P50/P95, concordância modelo × LLM e casos aguardando revisão | US-ADM-02, seção 9.1 |
| Decisões ao longo do tempo | Barras empilhadas por dia | US-ADM-02 |
| Distribuição do risk_score | Histograma com os dois limites marcados | Seção 9.1 |
| Qualidade | Acerto, precision, recall, F1 e matriz de confusão, só sobre as análises que já têm rótulo final | US-ADM-02 |
| Comparação entre versões | As mesmas métricas lado a lado para cada versão do modelo | US-ADM-02 |
| Faixa REVIEW | Quantos casos caíram em REVIEW e quantos eram ataque de fato (mostra se a faixa de incerteza está bem calibrada) | Seção 5.1 |
| Deriva | Alerta quando o score médio de uma origem muda muito em relação à semana anterior | US-ADM-02 |
| Andamento da rotulagem | Quantas análises foram rotuladas por concordância, quantas por humano e quantas estão pendentes, além do botão para rodar o avaliador LLM (administrador) | US-ADM-02, US-ADM-04 |
| Desempenho por origem | F1 por `source_type`, com filtro por idioma | US-ADM-02 |

### 3. Histórico

![Wireframe do histórico de análises](wireframes/03-historico.svg)

Uma tabela com todas as colunas mínimas da seção 9.2 da especificação: data/hora, trace ID, trecho do texto, origem, decisão, score, motivo, avaliação do LLM ("pendente" se ainda não avaliada), rótulo final e origem do rótulo, versão, latência e status da revisão. Pode ser filtrada por período, decisão, origem, versão e status, e tem busca por texto ou trace ID. As linhas com divergência aguardando revisão ficam destacadas. O botão **Exportar** (administrador) baixa CSV ou JSON respeitando os filtros ativos.

### 4. Detalhe da análise

![Wireframe do detalhe de uma análise](wireframes/04-detalhe.svg)

Mostra o texto completo com os **trechos suspeitos destacados** (diferencial P2), a decisão do modelo com score e motivos, a avaliação do LLM com a justificativa e o rótulo final com a origem. Os metadados enviados pelo consumidor também aparecem aqui. Para imagens e áudios, aparece o texto extraído e a etapa de conversão usada.

### 5. Revisão humana

![Wireframe da revisão humana](wireframes/05-revisao.svg)

À esquerda fica a fila de casos em que o modelo e o LLM discordaram, com a indicação de possível falso positivo ou falso negativo. À direita, o caso selecionado: o texto, o que o modelo disse, o que o LLM disse e os botões **"É ataque"** e **"É legítimo"**. O analista também pode marcar o caso como "sem valor de treino" e deixar um comentário. Ao salvar, registramos o rótulo final, a origem "humano", quem revisou e quando, e o próximo caso abre automaticamente.

## Como o portal consome os dados

| Tela | Chamada ao backend | De onde vêm os dados |
|---|---|---|
| Login | `POST /admin/auth/login` | Tabela `usuarios` |
| Painel | `GET /admin/metrics?inicio=&fim=&versao=&origem=` | Agregações sobre `analises` + `rotulos` + `avaliacoes_llm` |
| Histórico | `GET /admin/analyses?pagina=&decisao=&origem=&versao=&status=&busca=` | `analises` com os rótulos e as avaliações |
| Detalhe | `GET /admin/analyses/{trace_id}` | Um registro completo, com os trechos sinalizados |
| Revisão | `GET /admin/analyses?status=pendente` e `POST /admin/analyses/{trace_id}/review` | Lê a fila e grava em `rotulos` |
| Avaliador | `POST /admin/evaluations/run` | Dispara o job do LLM sobre as análises sem avaliação |
| Exportação | `GET /admin/export?format=csv\|json&inicio=&fim=&versao=` | Análises com rótulo final, exceto as "sem valor de treino" |

Toda chamada leva o JWT no cabeçalho. O backend confere o perfil antes de responder, então esconder um botão na tela não é a única proteção. O cálculo das métricas (precision, recall etc.) é feito no backend, e o React só desenha os gráficos, com a biblioteca Recharts.
