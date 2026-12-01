# Próximos passos (retomada de sessão)

Documento de **retomada**: onde o trabalho está e o que fazer a seguir, para uma sessão nova começar sem perguntar.
A posição **derivada** (testes, requisitos, portões) está em [`testing/test-plan.yaml`](../../../testing/test-plan.yaml) e
na [FSD](../../Functionality/FSD.md); este arquivo só aponta e lista o que o plano não diz. **Quem encerra uma sessão
atualiza este arquivo.** Última atualização: 2026-12-01, sessão encerrada a pedido do responsável (ele foca em outro projeto; nada em andamento). Host: 202 testes, lint e reuse limpos; **4 commits locais sem push**; runner `bench-notebook-dev` **parado** em 2026-12-01 (offline no GitHub; religar com `tools/bench/runner/register.sh` só na hora da tag).

## Como abrir a sessão

1. Leia `CLAUDE.md`, [`AI-Workflow.md`](../AI-Workflow.md) e **O que a madrugada fez** abaixo. A fila da madrugada acabou;
   o que sobra depende do responsável (seção "Ações que são do responsável") ou é do passo "Depois da fila".
2. Posição: Fase 3, **onda 1** (só testes `standard`; `deviation` e `negative` já escritos ficam, mas não escreva novos).
3. **A placa é muda (decisão dele, 2026-11-27).** `bench.yaml` tem `audio.bench_sound: forbidden`; o driver recusa `say` sem
   `--mute`, `play` e a gravação de `espk_waveshare`. Não contorne, não edite para `allowed`. Use `--mute`, `pcm`, `synth`.
4. Confira a árvore: `git status`, `git log --oneline -5`. **4 commits locais estão sem push** (`af76c48`, `2dd49aa`, `9f48438`, `abb7e64`; o resto está no `origin/main`);
   `git push` só quando ele pedir. **Primeira pergunta ao retomar: "Posso fazer o push?"** O runner está **parado** (religar só na hora da tag: `tools/bench/runner/register.sh`). Leia o que está na placa antes de gravar (`python -m bench wait-event dut '^ESPK boot' --timeout 15 --reset`):
   deve ser o firmware de pesquisa (`espk_research`); ela é compartilhada com o AlertAlergo V3.
5. Builds de exemplos e ESP-IDF 6.1.1 já rodaram (ver abaixo); `/tmp` é tmpfs de 512 MB e enche: testes pesados usam
   `~/.cache/espk/tmp`.

## Onde estamos

- **Portões abertos:** Load defined, AI harnessed, DUT ready (veredito `OPEN` em `testing/test-plan.yaml` → `gates`).
  Os de Ready for shipment e Shipped esperam o fim da onda.
- **Testes:** 130 de 131 declarados `successful` (o resto: TC-SYN-11-heap `failed` por vazamento do upstream). Suíte da placa com o firmware sem wrap (`b3aab21`): 41 passam, 15 pulados, 1 xfail.
  ainda não rodou). Suítes: `pytest -q tools/bench tests/host` (≈ 200; de 5 a 30 min conforme a carga do notebook) e `pytest tests/target tests/bench --run-bench` (≈ 8 min).
- **Prova central já feita (F2):** a placa produz o mesmo PCM que o upstream no host, bit a bit, em 100 de 100 itens do
  corpus de verificação, depois de redirecionar as `isw*` para o `ucd-tools` (FR-ENG-04). Sem o redirecionamento, a
  placa soletra as letras acentuadas (#1611).
- **FR-ENG-05 (modo intacto) feito:** variante `research/firmware/sdkconfig.intact.defaults` (`-B build-intact -D SDKCONFIG=build-intact/sdkconfig "-DSDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.intact.defaults"`); ELF sem `__wrap_isw*`; na placa a divergência de R1 começa no primeiro item acentuado e **se espalha** (100 de 100 itens divergem, inclusive inglês depois do primeiro acento, pelo estado do motor); inglês sem acento desde um reset é igual a R1.
- **Volume (FR-RES-07, 08, 09):** `volume` sem argumento responde `ESPK volume ok=<n>`, argumento ruim `err=range`, `listen close` volta ao padrão 5 (propostas minhas, ainda sem aceite). O guarda do driver barra `volume` > 10 antes da placa; o teste de 11 é do host.
- **Cancelar (JRN-06) verde** (`a55a70d`): `cancel` no meio de uma fala de 985 bytes → `ESPK cancelled id=<n> cancel_ms=5`; `cancel_ms` é proposta minha (medida no chip, da chamada ao evento). Os pedidos tirados da fila também recebem `cancelled` (para o dono liberar o contexto); um `say` durante `CANCELLING` fala logo depois do `CANCELLED` (a tabela não diz; proposta).\n- **`.bss` do motor na PSRAM (FR-MEM-02, `CONFIG_ESPK_BSS_IN_PSRAM`, padrão ligado):** fragmento `components/espeak-ng/linker.lf` (precisa de `LDFRAGMENTS` no CMake); a RAM interna livre depois do boot subiu de 250 KB para 341 KB. O teste do host lê o ELF (`ESPK_BUILD` aponta outro diretório de build).
- **Variantes de build (`scripts/variants.sh [nome...]`, um build completo cada, ~10 min):** `intact`, `sync`, `nolabel`, `nosubtype`, `nopsram`, cada uma com o seu teste (`ESPK_<NOME>_BUILD`). Provam FR-ENG-05, FR-ASY-08, FR-DAT-01/02 e FR-MEM-01. Depois de rodar variantes, a placa fica com a última: regrave o artefato normal. Um build sem PSRAM não linka `esp_psram`: o componente trata como "sem PSRAM".
- **Capacidade (FR-CAP-01..10):** `components/espeak-ng/tools/capacity.py` valida idiomas, voz inicial, tamanho da imagem × partição, orçamento de PSRAM e o aviso de 90 %, e emite o relatório; o CMake do componente a roda no configure (com `ESPK_DATA_DIR`), grava `build/espeak.img` e `build/espk_capacity.json` e passa o pico ao `espk_init` (`ESPK_PSRAM_PEAK_BYTES`). A RAM estática interna vem do `.map` (`--map`); o relatório pós-link ainda não é automático. Medido: imagem `pt-br en` = 904 477 B, pico 827 224 B, RAM estática interna do componente 482 B.
- **Achados da capacidade para o responsável:** (1) a imagem de **todos** os idiomas tem 18,3 MB e **não cabe** na partição `espeak` de 9,9 MB do §2.2; (2) o upstream 1.52.0 lista as vozes `xex`, `fo` e `kaa` sem dicionário compilado nos próprios dados, e o `--all` as deixa de fora com aviso.
- **R2 (`tools/ref/r2.py`, FR-REF-05..07):** compara o `espeak-ng` 1.52.0+dfsg-5build1 do sistema com o R1; API e CLI (PCM e fonemas). Em 141 vozes pela API: 45 divergências, todas de `fo`, `kaa`, `xex` (o R1 não tem o dicionário dessas três; o pacote do Ubuntu compila) e atribuídas em `tools/ref/r2-causes.tsv`. A passagem `--all --cli` (uns 8 mil processos) não foi rodada aqui, e **o passo no CI hospedado não foi ligado**: precisa do pacote do sistema com versão exata no runner (decisão do responsável, abaixo).
- **Marcadores e comandos de pesquisa novos (propostas minhas):** `ESPK queued id= queue_us=` (resposta do `say`), `synth <texto>` → `ESPK sync sha256=` (caminho síncrono), `taskinfo` → `stack= psram= hwm=` ou `task=none`, `cancel` → `ESPK cancel err=` só em erro. Variantes de build: `sdkconfig.intact.defaults`, `sdkconfig.sync.defaults` (`-B build-intact` / `-B build-sync`, mesmo formato do intacto).
- **JRN-03 verde** (`174a978`): `say` sem `--mute` por `research/firmware/components/audio_es8311` (I2C SDA 13/SCL 14, ES8311 0x18), `start` antes de `done`, `underrun` por estimativa (escrita que chega com o alto-falante já seco). Volume 5 é inaudível; a escuta do responsável (30 não, 70 sim, baixa) provou o caminho: `audio-out: yes`. A placa tem o firmware de `174a978`.
- **Capacidades ainda `unproven`:** `release-verification` (o runner).

## Fila autônoma da noite de 2026-11-30 (o responsável volta às 08:00 de 2026-12-01)

Regras: nada que seja ato dele (push, tag, enviar texto, registrar/alterar GitHub, som, placa); um processo pesado por vez
(o notebook divide a CPU com o build do `alertalergo-v3-epaper397`); tudo commitado localmente, **sem push**.

1. **Verificar o pacote do Registro** (em curso): `hello` construído a partir da pasta de `package-component.sh` **sem**
   `ESPK_DATA_DIR` (o `CMakeLists` agora usa o `espeak-ng-data` ao lado quando a variável não existe); `compote component pack`
   sobre a pasta (manifesto, tamanho, FR-REL-04: sem `research/`, `seed/`, `tools/bench/`, `docs/`).
2. **Manual do usuário, capítulo 1** (`docs/UserDocumentation/User-Manual.md`): integrar o componente, para alertas curtos
   em pt-BR na Waveshare; só com o que o código e os testes provam.
3. **Corpus de alertas curtos em pt-BR** (`tests/corpus/`) e teste de host (R1 × R3host, determinismo, duração e tamanho do PCM),
   pronto para a igualdade na placa quando ela voltar.
4. **Manifesto do Registro** (`idf_component.yml`): campos que o Registro mostra (documentação, issues, tags), validados pelo `compote`.
5. **Notas de versão do `espeak-ng-v0.1.0`** (rascunho, `docs/rascunhos/`), com o que está provado e o que não está.
6. **Roteiro do responsável para o staging** (o que criar no Registro: namespace, trusted uploader ou token, segredo), nestas notas.
7. **Fechamento:** suíte do host, `ruff`, `reuse lint`, notas e memória atualizadas.

**Resultado (fechado em 2026-11-30, ~23h):** 1 a 7 feitos. `pytest tools/bench tests/host`: **202 verdes**; `ruff` e `reuse lint` limpos.
Pacote: `hello` compila a partir da pasta de `package-component.sh` sem variável de ambiente; `compote component pack`
aceita (21,8 MB compactado, 76 MB sem compressão; sem `research/`, `seed/`, `tools/bench/`, `docs/`). Corpus de alertas:
30 frases, build do host = R1. **3 commits locais sem push** (`af76c48`, `2dd49aa`, `9f48438`). **Não validado no GitHub:** o job
`registry` e o `registry.yml` (precisam do push e das contas do roteiro abaixo). **Sugestão não feita** (não dá para validar
sem push): job de CI que monta o pacote e compila o `hello` a partir dele, para proteger o caminho do Registro.

**Não faço sem ele:** push; tag; criar conta, namespace, token ou segredo no Registro/GitHub; `softprops/action-gh-release@v3`;
apertar a política de PRs de fork; qualquer coisa com a placa ou com som; texto a terceiros.

## Roteiro do responsável para o staging do Registro (FR-REL-03, OD-02)

O que o assistente não pode fazer (conta e segredos são seus). `.github/workflows/registry.yml` já existe: por
`workflow_dispatch` ele monta o pacote e o envia ao **staging** (`https://components-staging.espressif.com`), nunca à produção.

1. Entrar em <https://components-staging.espressif.com> (conta do GitHub) e criar o componente `espeak-ng` no namespace
   `isaacmiranda` (Permissions > namespace > `+` em Components). Repetir em <https://components.espressif.com> antes da tag.
2. **Autenticação, uma das duas:**
   - **OIDC (recomendada, sem segredo):** no componente, Trusted Uploaders > `+`: repositório `isaacmiranda/espeak-ng-esp32`,
     branch e environment vazios (ou `main`). Nada a guardar no GitHub.
   - **Token:** gerar um token de API no Registro e guardá-lo como segredo `IDF_COMPONENT_API_TOKEN`
     (`gh secret set IDF_COMPONENT_API_TOKEN`). Vazio, o workflow usa OIDC.
3. Disparar: `gh workflow run registry.yml` (padrão: staging, versão do manifesto). Para só validar sem criar versão:
   `-f dry_run=true`. Olhar o job `upload`: sucesso = o pacote é aceito (OD-02 respondido); falha = a mensagem diz o limite.
4. **Número a ter em mãos:** o pacote tem 76 MB sem compressão e **22,4 MB compactado** (dados 8,8, `phsource` 5,2,
   `dictsource` 8,0). Se o Registro recusar por tamanho, a saída é tirar `phsource/` e `dictsource/` (13 MB compactados), o
   que muda a obrigação de oferecer as fontes dos dados (FR-LIC-03, CON-LIC-02): decisão sua.
5. Só depois: tag `espeak-ng-v0.1.0` (o job `registry` do `release.yml` roda depois da jornada na placa e do ASR).

## Decisões de 2026-11-30 (resposta às perguntas do assistente)

- **ASR:** jobs ainda menores: 4 fatias por idioma × velocidade (24 jobs, o maior ~45 min, `timeout-minutes: 90`);
  `merge.py` junta; FSD 0.6.0 (FR-ASR-02: palavras curtas × longas; FR-ASR-04: relatório juntado = execução única).
  Só runs pequenos (`limit=5 speeds=175`); o completo roda na tag.
- **Actions em Node 24:** checkout v7, setup-python v7, cache v6, upload-artifact v7, download-artifact v8 (versões atuais,
  Node 24 conferido no `action.yml`). **Fica de fora:** `softprops/action-gh-release@v2` (só roda na tag, não dá para
  validar antes; a v3.0.5 usa Node 24): decisão do responsável.
- **Fatias e actions validadas no GitHub** (run `46513476495`, `limit=5 speeds=175`): 8 partes (4 fatias x pt-br, en) de
  1 a 2 min e a junção em 8 s, com as actions em Node 24; o relatório juntado tem as 10 linhas na ordem de uma execução única,
  sem a chave `slice`, e a célula curtas x longas. Os números desse run não valem (mesma amostra de antes).
- **Estudo:** descritivo, 3 grupos pequenos (sem deficiência visual, cegos, baixa visão); tamanho e triagem seguem `[DECIDIR]`.
- **PR do typo `udc_toupper`:** autorizado ("abra"), **não aberto**: o `master` do upstream já removeu as linhas (`690ee601`,
  2026-04-23); o typo só existe na tag 1.52.0. **Mensagem ao `dfxpto-cyber`:** autorizada ("envie") e **enviada** como
  issue #1 no repositório dele (https://github.com/dfxpto-cyber/eSpeak-NG-.-Esp32/issues/1), com o texto corrigido (sem nome
  inventado; o README dele já trata acentos). FR-REL-05 e FR-UPS-01 têm o ato feito; seguem sem teste no plano.
- **Versão da primeira tag:** `v0.1.0`.
- **Runner registrado em 2026-11-30 (ordem explícita do responsável, no lugar de "só na hora da tag"):** `bench-notebook-dev`,
  efêmero, rótulo `bench-notebook`, ligado por `tools/bench/runner/register.sh` em segundo plano (PID em
  `~/.cache/espk/runner.pid`, log em `~/.cache/espk/runner.log`; não sobrevive a reinício). **Para parar:**
  `kill $(cat ~/.cache/espk/runner.pid); pkill -f Runner.Listener` e, se sobrar registro, apague-o em
  Settings > Actions > Runners. **Cuidados:** só o `release.yml` (tag) usa o rótulo; uma tag **com a placa desconectada**
  faz o `release-verify` falhar, e **com a placa ligada** ele grava nela, que é compartilhada com o AlertAlergo V3.
  A política de aprovação de PRs de fork está em `first_time_contributors` (a `bancada.md` fala em aprovar toda
  contribuição externa): endurecer é decisão do responsável.

## Decisão de 2026-11-30

Fármacos e vocabulário clínico estão **fora do desenvolvimento** (resquício do projeto de origem; FSD §1.4). Não entram no
estudo, no corpus nem nos READMEs. As frases do dia a dia com a palavra "medicine" (`tests/corpus/listen/en.tsv`) são
frases comuns e ficam.

## Decisões tomadas pelo responsável (2026-11-27)

Ele aceitou todas as sugestões. Viram trabalho abaixo; a FSD ainda **não** as absorve (primeiro item da fila).

1. **Lista pt-BR (FR-COR-04):** `por_news_2022_10K` do Leipzig (CC BY 4.0, SHA-256 fixado), rotulada "português (Leipzig), não
   específica de pt-BR"; emenda da FSD.
2. **ESP-IDF 6.x do CI (CON-PLT-03):** `v6.1.1`.
3. **R2 no CI (FR-REF-07):** job em contêiner com a release do Ubuntu que traz o `espeak-ng` 1.52.0 (a do notebook é Ubuntu
   26.04), versão do pacote fixada.
4. **Testes `negative`/`deviation` escritos antes da hora:** mantidos, reclassificados no plano.
5. **FR-SYN-11:** tolerância afrouxada para o vazamento medido (1 348 B por ciclo) **e** correção preparada para o upstream.
6. **Todos os idiomas não cabem** (18,3 MB de imagem; o russo pede 9,2 MB de PSRAM): documentar no README, sem mudar o §2.2.
7. **Propostas minhas aceitas** (viram requisito): marcadores e comandos de pesquisa (`queued id= queue_us=`, `cancel_ms=` em
   `cancelled`, `taskinfo`, `init`/`deinit`/`cut`/`synth`/`mem`/`info`/`rate`/`pcm`/`audio`/`play`/`hog`/`vfs`), `volume` sem
   argumento responde o valor, argumento ruim `err=range`, `listen close` volta ao 5, pedidos tirados da fila recebem
   `cancelled`, um `say` durante `CANCELLING` fala depois do `CANCELLED`, `SAY_TOO_BIG` dá `INVALID_SIZE` em todo estado vivo,
   `underrun` estimado, NFR-SYN-04 lido como "a heap livre não encolhe mais de 1 KB e é constante a partir da 2ª síntese",
   `espk_synth` exige ≥ 48 KB de pilha (os exemplos usam `espk_say`), a bancada muda.
8. **Textos públicos:** eu atualizo o README (tabelas de chips e de capacidade); ele revisa tudo de manhã. `AI-USE.md` e
   `ORIGIN.md` também esperam a revisão dele.
9. **Rascunhos (nunca enviados):** patch do PR do upstream, mensagem ao `dfxpto-cyber`, `FSD-summary.en.md`.

## O que a madrugada fez (2026-11-27, commits `3142005`…`d99ae14` e seguintes)

- **0 · exemplos:** `hello` compila para esp32, esp32s2, esp32p4 e esp32s3; o da Waveshare compila (teste da placa pulado
  pelo guarda mudo). `TC-BLD-02-examples` declara também o FR-EXM-02.
- **1 · FSD 0.4.0:** FR-RES-17..20 e as decisões; plano reconciliado.
- **2 · README** (en e pt-BR): status da Fase 3, tabela por chip, bloco de capacidade gerado
  (`tools/docs/capacity_table.py`), testes `test_readme.py`. O `source-revision` da tradução é o commit do README.
- **3 · pacote:** `scripts/package-component.sh` (pasta com dados, `phsource/`, `dictsource/`, licenças) e
  `regen-data.sh` (`--check`, `--out`, `--listx`, `--langs`; `ESPEAK_NG=` o binário 1.52.0). `tests/host/test_package.py`.
- **4 · corpus pt-BR e ASR:** `tools/corpus/leipzig.py` (SHA-256 fixado), `wordlist-pt-br.tsv`, `tests/corpus/listen/pt-br.tsv`
  (200 + 50 + 30); corrigi o gênero do substantivo em `sus.py`. ASR: `tools/asr/pins.env` (whisper.cpp `v1.9.6`, modelo
  `small`), `scripts/whisper-setup.sh` (sem AVX, o notebook só tem SSE4.2), `tools/asr/report.py`. Uma execução real de 3
  itens saiu idêntica duas vezes, mas custou 19 min por 6 clipes: **o relatório completo é do CI da tag**.
- **5 · ESP-IDF 6.1.1:** instalado em `~/esp/esp-idf-v6.1.1`; `hello` compila para esp32s3 (4 min 50 s; build em
  `examples/hello/build-idf6`, ignorado). CI: job `hello-idf6` (`espressif/idf:v6.1.1`).
- **6 · R2 no CI:** job `r2` em `ubuntu:26.04` com `espeak-ng` 1.52.0+dfsg-5build1 fixado; o teste de "sem apt sem versão"
  agora só admite apt nesse contêiner e com os pacotes espeak fixados (as ferramentas de build são as da release).
- **7 · rascunhos:** `docs/rascunhos/` (nunca enviados). **Achado:** o build CMake do upstream já usa o shim
  `src/include/compat/wctype.h` (isw* → ucd-tools); o componente passou a pôr esse diretório no include (no lugar do wrap antigo).
  Ver `upstream-1611.md`.
- **Suítes ao fim:** `pytest tools/bench tests/host` 187 verdes; `tests/target tests/bench --run-bench` com o artefato
  `4d4b2fa` na placa: 41 passam, 15 pulados, 1 xfail (o vazamento do FR-SYN-11).

## Decisões do responsável (2026-11-27, tarde) — valem até ele mudar

| Tema | Decisão |
|---|---|
| Tag | só **depois do CI completo** (ASR completo + R2 `--all --cli`) e de fechar FR-REL-01/03/05 |
| Runner da bancada | registrar **só na hora da tag**, restrito a este repositório |
| Rascunhos | enviar só o **comentário na #1611** (feito: issuecomment-7216838717); PR do typo `udc_toupper`, mensagem ao `dfxpto-cyber` e `FSD-summary.en.md` **não** foram escolhidos: ficam como rascunho |
| Estudo de escuta | o assistente redige o **esqueleto** (`docs/rascunhos/protocolo-estudo-esqueleto.md`); ele preenche os `[DECIDIR]` |
| Som | liberado uma vez para o TC-EXM-03; `bench.yaml` voltou a `forbidden` e continua assim |
| `compat` no lugar do wrap | feito (FSD 0.5.0); 100/100 itens iguais ao R1 |

## Próximos passos definidos (em ordem; o assistente faz 1–4 sozinho, 5–8 são do responsável)

1. **Fechar a onda 1 sem ato dele:** rodar o script de lacunas (abaixo) e confirmar que só restam FR-REL-01, FR-REL-03,
   FR-REL-05 (atos dele). Conferir `reuse lint`, `ruff check`, `pytest -q tools/bench tests/host` e a suíte da placa
   (`ESPK_ARTIFACT=/tmp/fw`, silenciosa). O firmware `b3aab21` já está na placa.
2. **(feito 2026-11-30: job `asr` no `release.yml`, `publish` depende dele; o R2 `--all --cli` já roda no `ci.yml`, chamado pelo release; o ASR está em `.github/workflows/asr.yml`, chamado pelo release e disparável à mão: depois do push, `gh workflow run asr.yml` testa o job sem tag e sem publicar; falta o primeiro run real)** Preparar o job de release para rodar completo no CI: o ASR completo (`tools/asr/report.py`, 19 min por 6 clipes
   neste notebook, então só no runner/CI) e `tools/ref/r2.py --all --cli`. Garantir que o `release.yml` os executa e
   guarda os relatórios como artefatos; escrever o teste de fatos do CI correspondente. Não rodar localmente.
3. **Renomear a opção `CONFIG_ESPK_UCD_WRAP`** (nome histórico, agora é o `compat`) só se o responsável quiser; é mudança
   de contrato (Kconfig, FSD §19, `sdkconfig.intact.defaults`, README do componente). Padrão: **não mexer**.
4. **(feito: help do `ESPK_UCD_WRAP`, `ORIGIN.md` e, desde 2026-11-30, `components/espeak-ng/README.md`, aprovado pelo responsável)** Documentar que o `compat` vale só para as unidades do motor (o `--wrap` antigo valia para a
   aplicação inteira; a nota sobre isso foi removida daqui).
5. **Responsável — estudo:** preencher os `[DECIDIR]` do esqueleto do protocolo, escolher o CEP e o enquadramento
   (466/2012 ou 510/2016), definir grupos e tamanho. Depois o assistente redige TCLE e a versão final.
6. **Responsável — upstream e terceiros:** decidir sobre o PR do typo (`docs/rascunhos/upstream-1611.md`, patch de uma
   linha; verificar antes compilando uma unidade que chame `toupper`), a mensagem ao `dfxpto-cyber` e o resumo em inglês.
7. **Responsável — antes da tag:** registrar o runner (`tools/bench/runner/register.sh`), rodar o CI completo, revisar
   `AI-USE.md`/`ORIGIN.md`/README, decidir a versão e criar a tag. Depois: publicação no Registro de Componentes
   (FR-REL-*), também ato dele.
8. **Responsável — som:** se quiser a bancada falando de vez, editar `bench.yaml` (`audio.bench_sound: allowed`); o
   assistente nunca faz isso sozinho.

**Semana da tag:** refazer a busca que sustenta, no README, "não há componente do eSpeak NG no Registro" e "não há estudo
 publicado de escuta" (`docs/Ideia/pesquisa-2026-11-26/`); se mudou, ajustar o texto.

**Não fazer sem ele:** `git push`, tag, registrar runner, enviar qualquer texto a terceiros, tocar som.
Nunca afirmar inteligibilidade; nunca dizer "primeiro TTS pt-BR offline no ESP32".

## Depois da fila (histórico)

1. **Experimento do `compat` — feito (2026-11-27):** o `include/compat` do upstream substituiu o wrap (FSD 0.5.0, FR-ENG-04
   e FR-UPS-01 emendados, `espk_wrap.c` removido). PCM da placa × R1: 100 de 100 iguais; modo intacto verde; suíte da
   placa 41/15/1 como antes. A opção segue chamada `CONFIG_ESPK_UCD_WRAP` (nome histórico).
2. **TC-EXM-03 — feito:** o responsável liberou o som para esta rodada; o exemplo falou (volume 5, sem underrun, hash = R1).
   `bench.yaml` voltou a `forbidden`; a placa ficou com o firmware de pesquisa de `/tmp/fw`.
3. **Onda 1 fechada?** Lacunas da v0.1 sem teste: só FR-REL-01, FR-REL-03, FR-REL-05, FR-UPS-01 (atos dele). Rode o script
   de lacunas abaixo.
4. **Relatório ASR completo e R2 `--all --cli`:** só no CI (rodar com a tag).
5. **AI-USE.md:** atualizado (corpus, ASR, frases); `components/espeak-ng/ORIGIN.md` registra o achado do `compat`.

## Ações que são do responsável (peça, não faça)

- **`git push`:** só quando ele pedir; até agora ele autorizou caso a caso.
- **Registrar o runner** (`tools/bench/runner/register.sh`, instalado em `~/actions-runner/espeak-ng-esp32`, não
  registrado): antes da primeira tag. O `release.yml` (hoje **sem** ASR nem R2 completo: passo 2) já passa `ESPK_ARTIFACT` ao `tests/bench --run-bench -k jrn`; o
  notebook precisa de `cmake`, `ninja` e `cc` para o R1.
- **Tag de release:** ato dele; o laço nunca cria tag.
- **Texto do contato com o `dfxpto-cyber`** (FR-REL-05) e **texto do PR da #1611** (FR-UPS-01): redigir e mostrar a ele
  antes de qualquer envio; o PR e a issue são públicos.
- **`sudo`:** qualquer ajuste de sistema (já feitos: regra udev, ModemManager desligado, `espeak-ng` instalado).
- **Decisão aberta:** OD-02 (`docs/Functionality/open-issues.md`), resolvida pelo upload de teste.

## Comandos de trabalho

Do diretório do repositório, com o `venv` (`.venv/`, `requirements.txt`) e sempre em baixa prioridade
(`nice -n 15 ionice -c 2 -n 7`, no máximo 2 jobs; um processo pesado por vez; builds longos em segundo plano):

```bash
.venv/bin/pytest -q tools/bench tests/host                    # host + driver na porta falsa (~10 s; 1º R1 compila o upstream, minutos)
.venv/bin/ruff check components tools tests conftest.py ; .venv/bin/reuse lint
scripts/build-image.sh /tmp/espeak.img                        # imagem de dados (pt-br, en) a partir do R1
cd research/firmware && ../../scripts/idf.sh env ESPK_DATA_DIR=~/.cache/espk/r1-1.52.0-bb4338102ff3/espeak-ng-data \
    idf.py -B build -G Ninja build -- -j2                     # sem sdkconfig velho: apague research/firmware/sdkconfig ao mudar defaults
scripts/package-artifact.sh research/firmware/build /tmp/fw   # artefato: flash_args + imagens + manifest.yaml
ESPK_ARTIFACT=/tmp/fw .venv/bin/pytest tests/target tests/bench --run-bench -q   # ~3 min, na placa
gh run download <run-id> -n espk-research-firmware -D /tmp/ci-fw   # os bytes que o CI construiu
```

O build do firmware exige `ESPK_DATA_DIR` (o `espeak-ng-data` compilado do R1: o componente escolhe os idiomas de `CONFIG_ESPK_LANGUAGES`, monta a imagem e roda as verificações de capacidade, `tools/capacity.py`) **ou** `ESPK_IMAGE` (uma imagem pronta: é o caminho do CI e das variantes de `scripts/variants.sh`, que não podem falhar no build). O cache do R1 fica em `~/.cache/espk/` (nunca no repositório).
`test-results/` está no `.gitignore`: a evidência que conta é o `observed:`/`result:` do plano e a resposta da bancada.

### Levantamento de lacunas (gerado, não escrito à mão)

```bash
.venv/bin/python - <<'PY'
import re, yaml
fsd = open('docs/Functionality/FSD.md').read()
reqs = re.findall(r'^- \*\*((?:FR|NFR|CON)-[A-Z]+-\d+)\*\* \[(Must|Should|Could)[^\]]*?· (v0\.1|v0\.2|futuro)\]', fsd, flags=re.M)
ver = {v for t in yaml.safe_load(open('testing/test-plan.yaml'))['tests'] for v in t.get('verifies', [])}
print(sorted(r for r, _p, v in reqs if v == 'v0.1' and r not in ver))
PY
```

## Lições do incidente do `asr` (2026-11-30, run `46434410721`, cancelado)

O primeiro run do `asr.yml` ficou ~4 h ativo, sem nenhuma saída depois do setup, e foi cancelado: o `report.py` não logava,
e o `subprocess.run` do whisper-cli não tinha `timeout` nem `stdin`. O corpus completo (~280 pt-BR + ~80 en) x 3 velocidades
são ~1 080 transcrições, cada uma num processo `whisper-cli` novo (recarrega o `ggml-small.bin`).

- **Observabilidade:** tarefa longa loga em `stderr` com `flush=True`, `atual/total`, `elapsed` e `eta` (`Progress` no `report.py`).
- **Subprocessos:** todo `subprocess.run` leva `stdin=subprocess.DEVNULL` e `timeout`. Feito em `tools/asr`,
  `tools/ref` (R1, R2, `r3host`) e `tools/listening/samples.py`; um teste (`test_project_facts.py`) falha se um
  `subprocess.run` de `tools/ref` ou `tools/asr` perder o `timeout` ou o `stdin`. O R2 agora loga uma linha por voz.
- **Dimensionar antes:** `idiomas x velocidades x itens`; medir primeiro com `limit=5, speeds=175` (entradas do `asr.yml`)
  e só então o corpus completo. O `timeout-minutes` do `asr.yml` (hoje 360, sem medição) deve sair dessa medição.
- **Integridade:** mudança de log, timeout ou desempenho preserva FR-ASR-03/04/05: determinismo, ordem dos itens,
  normalização, metadados de `pins.env` e a ressalva. Otimizar (recarga do modelo, concorrência) só com RAM do runner
  conferida e CER/WER idênticos.
- **Medição (run `46483788020`, `limit=5 speeds=175`):** 10 clipes em 6 min 27 s, ~38 s por clipe (igual em pt-BR e en).
  Corpus completo = (280 + 80) x 3 = 1 080 clipes = **~11,4 h**, acima das 6 h de um job. Decisão do responsável
  (2026-11-30): **dividir em jobs paralelos** (um por idioma x velocidade, o maior ~3 h; `timeout-minutes: 300`) e
  juntar com `tools/asr/merge.py`, que recusa partes incoerentes e dá o mesmo relatório de uma execução única (teste).
  **Matriz validada** no run `46489233314` (`limit=5 speeds=175`: `part pt-br` 3 min 8 s, `part en` 5 min 17 s, `report` 16 s;
  o relatório juntado traz as duas linguagens, os pins e a ressalva). Falta só o primeiro run completo, na tag.
- **Não leia os números de um run com `--limit`:** ele pega os primeiros itens da lista; no pt-BR são *de, que, do, da, em*,
  palavras de 1 a 2 letras que o Whisper não transcreve isoladas (CER 0,91, WER 1,0 nesse run), e no en são frases
  (CER 0,02). É efeito da amostra, não da fala; **nenhum desses números vai a documento**. No relatório completo, o WER de
  `words` em pt-BR sai alto pelo mesmo motivo; separar palavras curtas de longas é proposta, sem aceite.
- **Aviso do GitHub:** `checkout`, `cache`, `setup-python`, `upload-artifact` na v4 rodam em Node 20 (descontinuado, forçado
  para Node 24). Subir de versão antes da tag é decisão do responsável.
- **Se o completo não couber:** reduzir o corpus (decisão do responsável de 2026-11-30), declarando a redução no relatório e no
  FR-ASR-01/02; ou dividir em jobs paralelos.

## Armadilhas já pagas

- **Abrir a porta serial reiniciava a placa** (DTR baixado antes do RTS). Corrigido em `tools/bench/bench/ports.py`;
  um reset no meio de um teste é suspeita de bancada antes de ser defeito do produto.
- **O motor guarda estado entre sínteses:** o PCM de um texto depende do que foi falado antes. Nunca compare o hash de
  um item sozinho: compare a fala k com a fala k de R1 executando o mesmo roteiro (FSD §7).
- **O console perdia bytes de linhas longas** (anel de 256 B); o anel agora é de 4 096 B e `ESPK done` traz `bytes=`.
  Um teste com texto longo deve conferir `bytes`.
- **A libc de desktop muda com a versão:** o glibc do runner do GitHub concorda com o `ucd-tools` em mais pontos de
  código que o do notebook. Testes contra a libc aceitam subconjunto da lista de diferenças conhecidas.
- **`pkill -f` derruba o próprio shell** (a linha de comando contém o padrão): mate por PID. Um `until grep -q DONE arquivo`
  pode ler um `DONE` de uma execução anterior: confira também que os processos terminaram.
- **`espk_synth` na pilha da tarefa principal estoura** (o motor pede ≥ 48 KB): em `app_main` use `espk_say`.
- **`esp_partition_munmap`/`mmap` afirmam que a pilha de quem chama está na RAM interna:** o componente mantém o mapeamento.
- **Marcador sem `=`** (`ESPK taskinfo none`) não é lido pelo driver: use `chave=valor`.
- **Placa compartilhada:** o firmware do AlertAlergo fala sozinho perto das pulseiras; regrave antes de medir e
  registre o firmware encontrado e o deixado em `testing/test-plan.yaml` → `dut.observed`.
- **Marcador de boot já passou** quando o ouvinte abre depois do reset: abra o ouvinte antes (`wait-event --reset`).
- **Dado gerado fora do git:** os dados compilados de todos os idiomas, `phsource/` e `dictsource/` não são commitados.

## Convenções de condução

Respostas em pt-BR; commits em inglês, imperativo, `-s`, com o ID do requisito; a cada passo, a posição, o próximo ato e,
quando houver decisão do responsável, uma recomendação. Valores novos propostos pelo assistente entram como proposta e
só viram requisito com o aceite dele. Fonte do upstream nunca é editada.
