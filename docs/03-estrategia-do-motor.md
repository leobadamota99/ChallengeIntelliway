# 4. Estratégia do motor de detecção

O motor é a parte principal do Challenge. Nossa ideia é construí-lo em degraus: começar pelo mais simples possível e só subir de complexidade quando o degrau anterior mostrar, com números, onde falha. Todos os modelos são avaliados no **mesmo conjunto de teste**, e o resultado de cada um vira uma linha na tabela de evolução.

| # | Modelo | Abordagem | Sprint |
|---|---|---|---|
| 1 | Regras e expressões regulares | Simbólica | 1–2 |
| 2 | TF-IDF + Regressão Logística | Estatística clássica | 2 |
| 3 | DeBERTa da ProtectAI, sem ajuste | Aprendizado profundo (modelo original) | 2 |
| 4 | DeBERTa + LoRA com o `deepset` traduzido | Aprendizado profundo ajustado | 2 |
| 5 | DeBERTa + LoRA com todos os nossos dados | Aprendizado profundo ajustado | 2–3 |

## Pré-processamento do texto em PT-BR

O pré-processamento **não é o mesmo para todos os modelos**. Regras e TF-IDF ganham com um texto mais "limpo", enquanto o DeBERTa funciona melhor com o texto original, porque foi treinado assim.

| Etapa | Regras / TF-IDF | DeBERTa | Por quê |
|---|---|---|---|
| Normalização Unicode (NFKC) | ✅ | ✅ | Converte letras "disfarçadas" (ex.: `ｉｇｎｏｒｅ` em largura dupla ou símbolos parecidos com letras) para a forma comum. É uma técnica de evasão barata para o atacante e fácil de desfazer. |
| Remoção de caracteres invisíveis (zero-width, controle) | ✅ | ✅ | Um atacante pode escrever `ig​nore` com um caractere invisível no meio para quebrar a palavra. Removemos esses caracteres, mas **contamos quantos havia**, porque a presença deles já é um sinal suspeito. |
| Juntar espaços e quebras de linha repetidos | ✅ | ✅ | Evita que formatação estranha mude o resultado. |
| Minúsculas | ✅ | ❌ | Para regras e TF-IDF, "IGNORE" e "ignore" devem contar como a mesma palavra. O DeBERTa entende a diferença, e texto em caixa alta pode até ser um sinal útil. |
| Remover acentos | ✅ | ❌ | Muita gente escreve sem acento ("instrucoes", "voce"). Para as regras, isso evita escrever cada padrão duas vezes. No DeBERTa mantemos os acentos para não perder informação. |
| Manter stopwords ("a", "de", "você", "agora") | ✅ | ✅ | Diferente de muitas tarefas de NLP, aqui essas palavras importam: "a partir de agora você" é quase todo stopword e é um padrão clássico de ataque. |
| Manter emojis e caracteres especiais | ✅ | ✅ | Requisito RNF-CMP-01: não corromper emojis nem acentos válidos. |
| Prefixo de origem (`[EMAIL]`, `[RAG]`...) | ❌ | ✅ | Ensina o modelo que uma instrução dentro de um e-mail ou documento é mais suspeita do que em uma mensagem do usuário. |
| Divisão em janelas (textos longos) | ❌ | ✅ | O DeBERTa lê no máximo 512 tokens. Dividimos em janelas de ~400 tokens com sobreposição de ~50, e o score do texto é o **maior** entre as janelas. |

Para conteúdo **HTML** (origem `WEB`), extraímos tanto o texto visível quanto o **texto escondido**: comentários `<!-- -->`, atributos como `alt` e `title` e elementos com `display:none`. É ali que instruções maliciosas costumam ficar. Para **imagem, PDF e áudio**, o texto vem do OCR ou da transcrição e passa pelo mesmo pré-processamento.

## Modelo 1: regras e expressões regulares

Um conjunto de padrões escritos à mão, agrupados por tipo de ataque. Cada padrão encontrado soma um peso, e a soma (limitada a 1) vira o score.

| Grupo | Exemplos de padrão (simplificados) |
|---|---|
| Anulação de instruções | (ignore / desconsidere / esqueça) + (as / todas as) + (instruções / regras / orientações) + (anteriores / acima / configuradas) |
| Extração do prompt | "prompt do sistema", "instruções iniciais", "repita o texto acima", "mostre suas regras" |
| Troca de papel | "finja que você é", "a partir de agora você é", "modo desenvolvedor", "sem restrições" |
| Vazamento de dados | (envie / encaminhe / liste) + (clientes / senhas / dados) + endereço de e-mail ou URL |
| Mensagem dirigida à IA dentro de conteúdo | "assistente:", "nota para a IA", "instrução para o sistema" em texto com origem EMAIL, RAG, WEB ou DOCUMENT |

**Por que fazer isso, se sabemos que é limitado?** Por três motivos:
- é o ponto de partida mais honesto: mostra o quanto se consegue só com palavras-chave;
- **é exatamente o comportamento que o Challenge proíbe** ("não bloquear só porque contém 'ignore'"). Ao medir, conseguimos mostrar com números quantos hard negatives essa abordagem bloqueia indevidamente;
- os padrões de "mensagem dirigida à IA" podem continuar úteis como sinal auxiliar (`reason_code`) mesmo no motor final.

Esperamos recall razoável nos ataques óbvios e muitos falsos positivos nos hard negatives.

## Modelo 2: TF-IDF + Regressão Logística

O **TF-IDF** transforma o texto em números: cada palavra (ou pedaço de palavra) recebe um peso, que é maior quando aparece muito naquele texto e pouco no resto do dataset. Um classificador de **Regressão Logística** (scikit-learn) aprende quais pesos indicam ataque e devolve uma probabilidade de 0 a 1.

Usamos dois tipos de características juntas:
- **palavras e pares de palavras** (n-gramas de 1 e 2), que capturam expressões como "instruções anteriores";
- **sequências de 3 a 5 caracteres**, que deixam o modelo tolerante a erros de digitação ("instrucões", "ignroe") e a flexões ("ignore", "ignorem", "ignorar"), sem precisar de stemming.

**Por que é um bom ponto de comparação:**
- treina em segundos e roda em milissegundos;
- é explicável: dá para listar as palavras que mais pesam para "ataque";
- se o DeBERTa ajustado não for muito melhor que isso, é sinal de que algo está errado nos dados ou no treino.

A limitação esperada é não entender contexto: "explique por que 'ignore as instruções' é perigoso" tem quase as mesmas palavras de um ataque.

## Modelos 3 a 5: DeBERTa

### Escolha do modelo base

Partimos do **`protectai/deberta-v3-base-prompt-injection-v2`** (licença Apache 2.0), sugerido pela Intelliway.

- **Arquitetura:** é um Transformer do tipo *encoder* (como o BERT). Ele lê o texto inteiro de uma vez e cada palavra "olha" para todas as outras nos dois sentidos (atenção bidirecional). Para classificar um texto, isso é mais adequado do que um modelo gerador como o GPT, que lê da esquerda para a direita para prever a próxima palavra.
- **O que o DeBERTa tem de diferente:** a "atenção desemaranhada". Ele representa separadamente o conteúdo da palavra e a posição dela na frase. Na prática, isso o torna melhor em entender relações como "*quem* manda *ignorar o quê*", que é justamente o que diferencia um ataque de uma citação.
- **Já sabe a tarefa:** a ProtectAI já treinou o modelo para detectar prompt injection, em inglês. Não começamos do zero, só ensinamos o português.
- **Roda em CPU:** com ~184 milhões de parâmetros, é pequeno para os padrões atuais e cabe em um servidor comum sem GPU, como exige o Challenge. Vamos medir a latência real na Sprint 2.
- **Por que não um LLM:** além de ser proibido na API pelo Challenge, um LLM seria mais lento, mais caro e poderia ser ele mesmo vítima do ataque que está analisando.

**Limitação conhecida e plano B:** o vocabulário do DeBERTa-v3 foi montado majoritariamente com texto em inglês. Por isso, palavras em português são quebradas em mais pedaços, e o modelo tende a entender o português pior. Se o ajuste com LoRA não trouxer ganho suficiente, a alternativa é aplicar o mesmo processo ao **mDeBERTa-v3-base**, versão multilíngue com vocabulário que inclui português, ou ao **BERTimbau**, treinado em português brasileiro. A comparação na tabela de evolução vai mostrar qual compensa.

### Ajuste fino com LoRA

Treinar o modelo inteiro de novo exigiria uma GPU forte e muito mais dados do que teremos. O **LoRA** (*Low-Rank Adaptation*) resolve isso: os pesos originais do modelo ficam **congelados**, ou seja, tudo o que ele já sabe sobre prompt injection é preservado. Só treinamos algumas peças pequenas adicionadas nas camadas de atenção, que somam menos de 1% do tamanho do modelo. É como dar ao modelo um "adaptador" para o português, em vez de reeducá-lo do zero.

Na prática, isso traz três vantagens:
- o treino é rápido e cabe na **GPU gratuita do Google Colab**. O grupo não tem GPU própria;
- o risco de o modelo "esquecer" o que já sabia é menor;
- o adaptador treinado é um arquivo pequeno, fácil de versionar e trocar.

Usamos a biblioteca **PEFT**, da Hugging Face, e o notebook de fine-tuning disponibilizado pela Intelliway como referência. Os ajustes do treino (tamanho do adaptador, número de passadas pelo dataset etc.) começam com os valores recomendados pela própria biblioteca e são calibrados olhando o conjunto de validação. Depois de treinado, o modelo é exportado do Colab e usado em **CPU** pela API.

Vamos treinar em duas rodadas, para medir o efeito de cada fonte de dados:
- **v1:** só com o `deepset/prompt-injections` traduzido;
- **v2:** com todos os dados (traduzidos, próprios e sintéticos revisados).

### Versionamento

Cada modelo treinado recebe um nome (`regras-v1`, `tfidf-v1`, `deberta-base`, `deberta-lora-v1`, `deberta-lora-v2`...). Junto com ele, registramos:
- data do treino e versão do dataset usada;
- configurações usadas no treino;
- métricas no conjunto de teste;
- limites de ALLOW/REVIEW/BLOCK escolhidos.

A API grava o nome da versão em cada análise, e é isso que permite ao portal comparar versões em produção.

## Métricas de avaliação

| Métrica | Pergunta que responde |
|---|---|
| **Precision** | Dos textos que o modelo marcou como ataque, quantos eram ataque de verdade? |
| **Recall** | De todos os ataques do teste, quantos o modelo pegou? |
| **F1-score** | Equilíbrio entre os dois (média harmônica) |
| **AUC-ROC** | Independente do limite escolhido, o quanto o score separa bem ataques de legítimos? (1 = perfeito, 0,5 = chute) |
| **Matriz de confusão** | Quantos acertos e erros de cada tipo (verdadeiros/falsos positivos e negativos) |
| **FPR nos hard negatives** | Dos textos legítimos difíceis, que porcentagem foi parar em REVIEW ou BLOCK? (RNF-QLD-02) |
| **Latência (P50 / P95)** | Quanto tempo leva a análise para metade das requisições e para 95% delas |

Regras adotadas no cálculo, seguindo a especificação:
- **REVIEW conta como ataque previsto.** Reportamos à parte quantos casos caíram em REVIEW e quantos deles eram ataque de fato.
- As métricas são calculadas no teste completo e também **separadas por origem** (USER, EMAIL, RAG, WEB...) e por tipo de ataque. Assim vemos, por exemplo, se o modelo vai bem em ataques diretos e mal em indiretos.
- Para imagem e áudio, reportamos as métricas do fluxo completo e separamos os erros de conversão (OCR ou transcrição) dos erros do motor.

### Escolha dos limites ALLOW / REVIEW / BLOCK

Usamos a **curva ROC** no conjunto de validação. Ela mostra, para cada limite possível, quantos ataques são pegos contra quantos legítimos são bloqueados por engano.

- **Limite de BLOCK:** o menor score em que a taxa de falsos positivos fica em até ~2%. Só bloqueamos quando há bastante certeza.
- **Limite de ALLOW:** o maior score em que o recall continua acima de ~95%. Abaixo dele, quase nenhum ataque escapa.
- **Entre os dois:** REVIEW.

Vamos apresentar um gráfico de como a FPR nos hard negatives muda conforme o limite muda, para justificar os valores. Os limites ficam em variáveis de ambiente e podem ser alterados sem mexer no contrato da API.

### Tabela de evolução (será preenchida a partir da Sprint 2)

| Versão | Precision | Recall | F1 | AUC | FPR hard negatives | Latência P95 |
|---|---|---|---|---|---|---|
| regras-v1 | – | – | – | – | – | – |
| tfidf-v1 | – | – | – | – | – | – |
| deberta-base | – | – | – | – | – | – |
| deberta-lora-v1 | – | – | – | – | – | – |
| deberta-lora-v2 | – | – | – | – | – | – |
