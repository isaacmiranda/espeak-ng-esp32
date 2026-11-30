<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Esqueleto do protocolo do estudo de escuta (rascunho, não submetido)

**Estado:** rascunho do assistente para o responsável revisar. Nada aqui foi submetido ao CEP, nenhum participante foi
contatado e nenhum dado foi coletado. Todo `[DECIDIR]` é decisão sua. Não há CAAE: a FR-LST-06 só libera a coleta com o
número do CAAE do protocolo aprovado registrado na FSD. O enquadramento (Res. CNS 466/2012 ou 510/2016) e os modelos
de documento são os do **CEP da sua instituição**: confirme com ele antes de redigir a versão final.

## 1. Pergunta e hipóteses

- **Pergunta:** a fala em português do Brasil do eSpeak NG no ESP32-S3 é inteligível para ouvintes, e como isso se compara
  entre ouvintes que enxergam e ouvintes cegos ou de baixa visão, para palavras comuns e frases sem sentido?
- **Sem hipótese de resultado.** Nenhuma afirmação de inteligibilidade existe antes deste estudo. As estimativas por
  reconhecimento automático (whisper.cpp) são rotuladas como "estimativa por reconhecimento automático; não é medida de
  inteligibilidade com ouvintes" e não substituem o estudo.
- **Decidido pelo responsável (2026-11-30):** estudo **descritivo**, sem hipótese confirmatória e sem pré-registro de
  diferença entre grupos.

## 2. Desenho

- **Material** (já no repositório, `tests/corpus/listen/pt-br.tsv`): 200 palavras (lista Leipzig `por_news_2022_10K`,
  CC BY 4.0, rotulada "português (Leipzig), não específica de pt-BR"), 50 frases semanticamente imprevisíveis
  (Benoit et al., 1996; `tools/corpus/sus.py`) e 30 frases do dia a dia.
- Vocabulário clínico e nomes de fármacos **não** fazem parte deste estudo (FSD §1.4, fora do escopo).
- **Condições (decidido, 2026-11-30):** a voz pt-BR padrão do eSpeak NG a **140, 175 e 220 ppm**, as mesmas do ASR, para
  comparar o ASR com ouvintes na mesma condição. **Sem sintetizador de referência.**
- **Ordem:** quadrado latino por condição (FR-LST-02), gerado pela ferramenta; cada ouvinte recebe listas diferentes
  por condição, para espalhar o viés individual.
- **Medidas (decidido, 2026-11-30):** palavras corretas por item (taxa de erro de palavras) e **nota de esforço de escuta de
  1 a 7 por bloco de frases**. Pontuação por normalização automática com as mesmas regras fixas do ASR e conferência por um
  segundo avaliador em uma amostra `[DECIDIR]` (tamanho da amostra).
- **Instrumento:** a ferramenta guiada de escuta (FR-LST-07..19), local, sem internet; as respostas ficam em arquivo
  sem identificação direta.

## 3. Participantes

- **Grupos (decidido, 2026-11-30):** três, pequenos: ouvintes sem deficiência visual (controle); cegos; baixa visão.
  Audição: **triagem por autorrelato** (decidido), sem audiometria; o relatório diz que a audição não foi medida.
- **Tamanho (decidido, 2026-11-30):** **10 por grupo, 30 no total**. Justificativa: estudo exploratório e descritivo, sem
  cálculo de poder; o recrutamento de cegos e de baixa visão é o limite prático.
- **Critérios de inclusão e exclusão:** proposta minha, `[DECIDIR]` confirmar: 18 anos ou mais; português do Brasil como
  língua principal; sem perda auditiva conhecida e não corrigida (autorrelato); familiaridade com leitores de tela é
  registrada, não é critério.
- **Recrutamento (decidido, 2026-11-30):** associações de pessoas com deficiência visual (cartas de anuência) e
  divulgação aberta para o grupo sem deficiência visual. `[DECIDIR]` quais associações. **Nenhum contato antes da
  aprovação do CEP.**
- **População potencialmente vulnerável:** tratar acessibilidade do consentimento (leitura em voz alta, formato
  acessível, possibilidade de assinar de outra forma) e do local.

## 4. Riscos, benefícios e segurança

- **Risco principal:** desconforto ou cansaço auditivo. Volume máximo fixado na bancada e ajuste inicial com frase de
  calibração (FR-LST-10); pausas; o ouvinte pode parar a qualquer momento sem justificar.
- **Benefício:** nenhum direto; o ganho é conhecimento sobre acessibilidade de fala embarcada em pt-BR.
- Nenhum aparelho é aplicado ao corpo; nenhum dado de saúde é coletado além do necessário para o grupo e a triagem
  auditiva autorreferida (decidido).

## 5. Dados, privacidade e LGPD

- **Nenhum dado identificável entra no git.** Respostas ficam com um código por participante; **não há tabela ligando o
  código à pessoa**, salvo o próprio TCLE assinado, guardado à parte, fora do repositório, com acesso restrito `[DECIDIR]`
  (onde).
- **Decidido (2026-11-30):** **sem gravação de áudio**; a resposta é digitada pelo participante ou ditada e anotada pelo
  pesquisador. Guarda de **5 anos**, `[DECIDIR]` confirmar o prazo com o CEP; descarte `[DECIDIR]` (como); dados anonimizados
  podem ser compartilhados (decidido). Base legal e finalidade na LGPD `[DECIDIR]` com o encarregado da instituição.

## 6. Consentimento

- TCLE com linguagem simples, versão acessível (leitor de tela e leitura em voz alta), contatos do pesquisador e do CEP,
  direito de desistir. A dispensa de TCLE, se for o caso, precisa de justificativa ao CEP.
- **Decidido (2026-11-30):** o **pesquisador responsável** conduz a sessão, lê o TCLE em voz alta a quem preferir e opera a
  ferramenta de escuta.

## 7. Análise

- Descritiva por grupo e condição; intervalos de confiança `[DECIDIR]` (método); comparação entre grupos só se o desenho
  permitir. O relatório separa o que foi medido do que não foi e repete a ressalva sobre o ASR.

## 8. Cronograma e pessoas

- **Enquadramento ético (decidido, 2026-11-30):** o texto é redigido **sem citar o número da resolução**; o responsável
  confirma com o CEP da instituição (466/2012 ou 510/2016) antes de submeter.
- `[DECIDIR]` (só você sabe) pesquisador responsável e instituição proponente, orientador se houver, CEP de destino
  (Plataforma Brasil), prazo (a aprovação costuma levar meses), local da coleta e duração prevista da sessão (medir em
  piloto sem participantes externos).

## 9. O que o assistente pode e não pode fazer daqui

- Pode: preparar o corpus, a ferramenta, os modelos de documento e a análise, e manter este esqueleto.
- Não pode: submeter, contatar participantes, ou afirmar qualquer resultado de inteligibilidade antes do estudo aprovado
  e concluído.
