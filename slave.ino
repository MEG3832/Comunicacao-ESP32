#include <WiFi.h>
#include <esp_now.h>

#define MAX_SYMBOLS 1024
#define CHUNK_SIZE 200

enum PacketType : uint8_t {
  PKT_PUBLIC_KEY = 1,
  PKT_MLT3_DATA  = 2,
  PKT_REQ_KEY    = 3
};

typedef struct __attribute__((packed)) {
  uint8_t msg_type;
  uint16_t msg_id;
  uint8_t chunk_idx;
  uint8_t total_chunks;
  uint8_t block_bits;
  uint16_t data_len;
  uint32_t rsa_e;
  uint32_t rsa_n;
  int8_t data[CHUNK_SIZE];
} espnow_packet_t;

uint8_t masterAddress[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
bool masterDiscovered = false;

bool has_key = false;
uint32_t cached_e = 0;
uint32_t cached_n = 0;
uint8_t cached_block_bits = 0;

uint16_t messageCounter = 1;
int8_t txSymbols[MAX_SYMBOLS];

void ensurePeer(const uint8_t *mac) {
  if (!esp_now_is_peer_exist(mac)) {
    esp_now_peer_info_t peerInfo = {};
    memcpy(peerInfo.peer_addr, mac, 6);
    peerInfo.channel = 0;
    peerInfo.encrypt = false;
    esp_now_add_peer(&peerInfo);
  }
}

void requestPublicKey() {
  espnow_packet_t pkt = {};
  pkt.msg_type = PKT_REQ_KEY;
  esp_now_send(masterAddress, (uint8_t *)&pkt, sizeof(pkt));
}

void handleIncomingPacket(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
  if (len < (int)sizeof(espnow_packet_t)) return;

  espnow_packet_t pkt;
  memcpy(&pkt, incomingData, sizeof(pkt));

  if (pkt.msg_type == PKT_PUBLIC_KEY) {
    if (!masterDiscovered) {
      memcpy(masterAddress, mac_addr, 6);
      ensurePeer(masterAddress);
      masterDiscovered = true;
    }

    cached_e = pkt.rsa_e;
    cached_n = pkt.rsa_n;
    cached_block_bits = pkt.block_bits;
    has_key = true;

    Serial.print("KEY:");
    Serial.print(cached_e);
    Serial.print(",");
    Serial.print(cached_n);
    Serial.print(",");
    Serial.println(cached_block_bits);
  }
}

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
void OnDataRecv(const esp_now_recv_info_t *recv_info, const uint8_t *data, int data_len) {
  handleIncomingPacket(recv_info->src_addr, data, data_len);
}
#else
void OnDataRecv(const uint8_t *mac_addr, const uint8_t *data, int data_len) {
  handleIncomingPacket(mac_addr, data, data_len);
}
#endif

void sendMlt3OverEspNow(uint8_t block_bits, uint16_t count) {
  uint8_t total_chunks = (count + CHUNK_SIZE - 1) / CHUNK_SIZE;
  if (total_chunks == 0) total_chunks = 1;

  uint16_t current_id = messageCounter++;

  for (uint8_t c = 0; c < total_chunks; c++) {
    espnow_packet_t pkt = {};
    pkt.msg_type = PKT_MLT3_DATA;
    pkt.msg_id = current_id;
    pkt.chunk_idx = c;
    pkt.total_chunks = total_chunks;
    pkt.block_bits = block_bits;

    uint16_t start = c * CHUNK_SIZE;
    uint16_t chunk_len = (count - start > CHUNK_SIZE) ? CHUNK_SIZE : (count - start);
    pkt.data_len = chunk_len;

    for (uint16_t i = 0; i < chunk_len; i++) {
      pkt.data[i] = txSymbols[start + i];
    }

    esp_now_send(masterAddress, (uint8_t *)&pkt, sizeof(pkt));
    delay(15);
  }

  Serial.println("ACK:SENT");
}

void processSerialCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "WHO_ARE_YOU") {
    Serial.println("ROLE:SLAVE");
  }
  else if (cmd == "GET_KEY") {
    if (has_key) {
      Serial.print("KEY:");
      Serial.print(cached_e);
      Serial.print(",");
      Serial.print(cached_n);
      Serial.print(",");
      Serial.println(cached_block_bits);
    } else {
      requestPublicKey();
    }
  }
  else if (cmd.startsWith("SEND:")) {
    int sep = cmd.indexOf('|');
    if (sep < 0) return;

    uint8_t block_bits = (uint8_t)cmd.substring(5, sep).toInt();
    String listStr = cmd.substring(sep + 1);

    uint16_t count = 0;
    int startIdx = 0;
    while (startIdx < (int)listStr.length() && count < MAX_SYMBOLS) {
      int commaIdx = listStr.indexOf(',', startIdx);
      String token = (commaIdx == -1) ? listStr.substring(startIdx)
                                      : listStr.substring(startIdx, commaIdx);
      txSymbols[count++] = (int8_t)token.toInt();

      if (commaIdx == -1) break;
      startIdx = commaIdx + 1;
    }

    if (count > 0) {
      sendMlt3OverEspNow(block_bits, count);
    }
  }
}

void setup() {
  Serial.setRxBufferSize(4096);
  Serial.begin(115200);
  Serial.setTimeout(50);

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  if (esp_now_init() != ESP_OK) {
    Serial.println("ERR:ESPNOW_INIT");
    return;
  }

  esp_now_register_recv_cb(OnDataRecv);
  ensurePeer(masterAddress);
  requestPublicKey();

  Serial.print("READY:SLAVE:");
  Serial.println(WiFi.macAddress());
}

void loop() {
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    processSerialCommand(line);
  }
}