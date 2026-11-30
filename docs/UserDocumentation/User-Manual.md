# espeak-ng-esp32 — Manual

> **Status:** só o capítulo 1 está escrito (integrar o componente); os outros ainda são esqueleto. A biblioteca é um
> **pré-release** (sem tag, sem pacote no Registro): ver as notas de versão em `docs/rascunhos/` e o que está provado no
> [plano de testes](../../testing/test-plan.yaml).

## 1. Integrar o componente num projeto ESP-IDF

Caso de uso deste capítulo: **falar frases curtas em pt-BR** (alertas, avisos) no ESP32-S3. O que está dito aqui foi
provado por um teste ou por um build deste repositório; o que não foi, está marcado.

### 1.1 O que você precisa

- **Chip:** ESP32-S3 **com PSRAM** (verificado na Waveshare ESP32-S3-RLCD-4.2: 16 MB de flash, PSRAM octal de 8 MB). Os
  outros chips (ESP32, ESP32-S2, ESP32-P4) só compilam; não foram executados em hardware.
- **ESP-IDF:** 5.5 ou mais novo (compilado com a 5.5.5; o `hello` também com a 6.1.1).
- **Memória:** com `pt-br`, a imagem de dados fica na ordem de 0,9 MB e o motor usa cerca de 0,83 MB de PSRAM no pico (tabela
  de capacidade do README). A tarefa de síntese tem 64 KB de pilha, na PSRAM.
- **Áudio:** o componente entrega **PCM** (16 bits, mono, na taxa de `espk_sample_rate()`) por callback; **tocar** (I2S,
  codec) é da sua aplicação. Para a Waveshare há um exemplo com o ES8311 em `examples/waveshare-s3-rlcd`.

### 1.2 Obter o componente

- **Hoje (pré-release):** gere a pasta do pacote, que já traz os dados de todos os idiomas, e aponte o projeto para ela.

  ```sh
  scripts/package-component.sh /caminho/componentes/espeak-ng     # a pasta final precisa se chamar espeak-ng
  ```

  No `CMakeLists.txt` do projeto: `set(EXTRA_COMPONENT_DIRS /caminho/componentes)`. O script precisa do `cmake`, do `ninja`
  e de um compilador de C, uma vez, para compilar os dados a partir do upstream. Um build do `hello` feito assim, **sem**
  nenhuma variável de ambiente, compilou e rodou a verificação de capacidade com os dados da pasta.
- **Depois da tag `espeak-ng-v0.1.0`** (ainda não publicado): `idf.py add-dependency "isaacmiranda/espeak-ng"`.

Dentro deste repositório, os exemplos usam o componente ao lado e os dados vêm de `ESPK_DATA_DIR` (o `espeak-ng-data` de um build do
upstream, `tools/ref/r1.py`) ou de `ESPK_IMAGE` (uma imagem pronta).

### 1.3 Configurar o projeto

`sdkconfig.defaults` (o da Waveshare, `examples/waveshare-s3-rlcd/sdkconfig.defaults`, é um modelo completo):

```
CONFIG_PARTITION_TABLE_CUSTOM=y
CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions.csv"
CONFIG_SPIRAM=y
CONFIG_ESPK_LANGUAGES="pt-br"
CONFIG_ESPK_DEFAULT_VOICE="pt-br"
```

`partitions.csv`: uma partição de dados **do subtipo `0x40`**, com o rótulo `espeak` (o padrão de `CONFIG_ESPK_PARTITION_LABEL`) e
tamanho maior que a imagem. O build confere isso e **falha** se a imagem, a partição ou o orçamento de PSRAM não couberem:

```
espeak,   data, 0x40,    ,        1M
```

`idf.py flash` grava a imagem de dados nessa partição junto com o aplicativo.

### 1.4 Usar

O esqueleto abaixo é o do `examples/hello` (que compila e roda), com a voz padrão em pt-BR:

```c
#include "espk.h"

// O PCM chega em blocos, da tarefa do componente. Devolva false para cancelar.
static bool on_pcm(const int16_t *pcm, size_t n, void *ctx) { /* entregue ao I2S/codec */ return true; }

// START, DONE, CANCELLED e ERROR de cada pedido. Em DONE, CANCELLED e ERROR o ctx do pedido volta: libere-o aqui.
static void on_event(const espk_evt_t *e, void *arg) { /* ... */ }

void app_main(void)
{
    espk_config_t cfg = {.evt_cb = on_event};   // voz: CONFIG_ESPK_DEFAULT_VOICE
    ESP_ERROR_CHECK(espk_init(&cfg));
    espk_say("Atenção: bateria fraca.", on_pcm, NULL, NULL);   // retorna na hora; fala na tarefa do componente
}
```

- **`espk_say()`** copia o texto, enfileira e **volta na hora**. Use-o a partir do `app_main` ou de qualquer tarefa pequena.
  `espk_synth()` roda o motor na pilha de quem chama e exige **pelo menos 48 KB** de pilha.
- **Texto:** UTF-8, até `CONFIG_ESPK_MAX_TEXT_LEN` bytes (1024 por padrão); acima disso, `ESP_ERR_INVALID_SIZE`. A fila tem
  `CONFIG_ESPK_QUEUE_LEN` pedidos à espera (4 por padrão); cheia, `ESP_ERR_NO_MEM`.
- **Alerta mais urgente:** `espk_cancel()` para o que está falando e descarta a fila; o evento `CANCELLED` chega logo depois
  (medido: 5 ms entre a chamada e o evento, em uma execução na placa). Um `espk_say()` feito nesse intervalo fala assim que o
  `CANCELLED` passa.
- **Velocidade e voz:** `espk_set_rate()` (80 a 450 palavras por minuto), `espk_set_pitch()` (0 a 100) e `espk_set_voice()`.
- **Erros de `espk_init()`:** `ESP_ERR_NOT_SUPPORTED` (sem PSRAM), `ESP_ERR_NOT_FOUND` (sem a partição ou sem a voz),
  `ESP_ERR_INVALID_CRC` ou `ESP_ERR_INVALID_VERSION` (dados corrompidos ou de outra versão), `ESP_ERR_NO_MEM`, `ESP_FAIL`.

### 1.5 Limites que você precisa conhecer

- **Um sintetizador por processo.** O motor guarda estado entre falas: o PCM de um texto depende do que foi falado antes
  (comportamento do upstream).
- **Não chame `espk_deinit()` se puder evitar:** `espk_deinit()` seguido de `espk_init()` perde cerca de 1,35 KB de heap
  interna por ciclo (vazamento do upstream, o único teste do plano que falha).
- **Nada aqui afirma que a fala é inteligível.** Isso só um estudo com ouvintes pode dizer; o ASR é só uma estimativa.
- **Convivência com Wi-Fi, BLE e tela** não tem resultado registrado como garantia.

## 2. Montar a bancada

*A escrever: placa na USB do notebook, regra udev, `python -m bench discover`.*

## 3. Rodar as medições

*A escrever: firmware de pesquisa, comandos de medição, onde fica a evidência.*

## 4. Conduzir uma escuta interna

*A escrever: abrir a sessão (`listen open`), volume, ordem das listas, registro das respostas com código pseudônimo,
o que fazer quando algo dá errado no meio da sessão. O estudo com participantes de fora da equipe ganha capítulo próprio
quando o protocolo for aprovado pelo CEP.*

## 5. Recuperar a placa

*A escrever: placa que não aparece, dados de fala corrompidos, firmware de outro projeto na placa.*
