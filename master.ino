#include <WiFi.h>
#include <esp_now.h>

#define MAX_SYMBOLS 1024
#define CHUNK_SIZE 200

// Tipos de pacote ESP-NOW
enum PacketType : uint8_t {
  PKT_PUBLIC_KEY = 1,
  PKT_MLT3_DATA  = 2,
  PKT_REQ_KEY    = 3
};

// Estrutura compartilhada entre Master e Slaves (209 bytes <= 250 bytes do ESP-NOW)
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

// Buffer para remontar mensagens fragmentadas de cada Slave (até 2 Slaves simultâneos)
struct ReassemblySlot {
  bool active;
  uint8_t mac[6];
  uint16_t msg_id;
  uint8_t block_bits;
  uint8_t total_chunks;
  uint8_t received_chunks;
  uint16_t total_symbols;
  int8_t symbols[MAX_SYMBOLS];
};

ReassemblySlot slots[2];
uint8_t broadcastAddress[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// Chave pública atual recebida do master.py
bool has_key = false;
uint32_t current_e = 0;
uint32_t current_n = 0;
uint8_t current_block_bits = 0;

String formatMac(const uint8_t *mac) {
  char buf[18];
  snprintf(buf, sizeof(buf), "%02X:%02X:%02X:%02X:%02X:%02X",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
  return String(buf);
}

void ensurePeer(const uint8_t *mac) {
  if (!esp_now_is_peer_exist(mac)) {
    esp_now_peer_info_t peerInfo = {};
    memcpy(peerInfo.peer_addr, mac, 6);
    peerInfo.channel = 0;
    peerInfo.encrypt = false;
    esp_now_add_peer(&peerInfo);
  }
}

void sendPublicKeyTo(const uint8_t *target_mac) {
  if (!has_key) return;

  ensurePeer(target_mac);

  espnow_packet_t pkt = {};
  pkt.msg_type = PKT_PUBLIC_KEY;
  pkt.block_bits = current_block_bits;
  pkt.rsa_e = current_e;
  pkt.rsa_n = current_n;

  esp_now_send(target_mac, (uint8_t *)&pkt, sizeof(pkt));
}

int getSlotForMac(const uint8_t *mac, uint16_t msg_id) {
  for (int i = 0; i < 2; i++) {
    if (slots[i].active && memcmp(slots[i].mac, mac, 6) == 0) {
      return i;
    }
  }
  for (int i = 0; i < 2; i++) {
    if (!slots[i].active) {
      memcpy(slots[i].mac, mac, 6);
      slots[i].active = true;
      slots[i].msg_id = msg_id;
      return i;
    }
  }
  // Sobrescreve o slot 0 se ambos estiverem ocupados
  memcpy(slots[0].mac, mac, 6);
  slots[0].active = true;
  slots[0].msg_id = msg_id;
  return 0;
}

void handleIncomingPacket(const uint8_t *mac_addr, const uint8_t *incomingData, int len) {
  if (len < (int)sizeof(espnow_packet_t)) return;

  espnow_packet_t pkt;
  memcpy(&pkt, incomingData, sizeof(pkt));

  // Slave pediu a chave pública
  if (pkt.msg_type == PKT_REQ_KEY) {
    sendPublicKeyTo(mac_addr);
    return;
  }

  // Slave enviou sinais MLT-3
  if (pkt.msg_type == PKT_MLT3_DATA) {
    int s = getSlotForMac(mac_addr, pkt.msg_id);

    // Se começou uma nova mensagem deste Slave, reinicia o buffer
    if (pkt.chunk_idx == 0 || slots[s].msg_id != pkt.msg_id) {
      slots[s].msg_id = pkt.msg_id;
      slots[s].block_bits = pkt.block_bits;
      slots[s].total_chunks = pkt.total_chunks;
      slots[s].received_chunks = 0;
      slots[s].total_symbols = 0;
    }

    uint16_t offset = pkt.chunk_idx * CHUNK_SIZE;
    for (uint16_t i = 0; i < pkt.data_len && (offset + i) < MAX_SYMBOLS; i++) {
      slots[s].symbols[offset + i] = pkt.data[i];
    }

    slots[s].received_chunks++;
    if (offset + pkt.data_len > slots[s].total_symbols) {
      slots[s].total_symbols = offset + pkt.data_len;
    }

    // Quando todos os fragmentos chegarem, envia a linha completa pela Serial para o master.py
    if (slots[s].received_chunks >= slots[s].total_chunks) {
      Serial.print("DATA|");
      Serial.print(formatMac(mac_addr));
      Serial.print("|");
      Serial.print(slots[s].block_bits);
      Serial.print("|");

      for (uint16_t i = 0; i < slots[s].total_symbols; i++) {
        Serial.print(slots[s].symbols[i]);
        if (i + 1 < slots[s].total_symbols) Serial.print(",");
      }
      Serial.println();

      slots[s].active = false;
    }
  }
}

// Compatibilidade automática com ESP32 Arduino Core 2.x e 3.x
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
void OnDataRecv(const esp_now_recv_info_t *recv_info, const uint8_t *data, int data_len) {
  handleIncomingPacket(recv_info->src_addr, data, data_len);
}
#else
void OnDataRecv(const uint8_t *mac_addr, const uint8_t *data, int data_len) {
  handleIncomingPacket(mac_addr, data, data_len);
}
#endif

void processSerialCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "WHO_ARE_YOU") {
    Serial.println("ROLE:MASTER");
  }
  else if (cmd.startsWith("KEY:")) {
    // Formato esperado do Python: KEY:e,n,block_bits
    String payload = cmd.substring(4);
    int firstComma = payload.indexOf(',');
    int secondComma = payload.indexOf(',', firstComma + 1);

    if (firstComma > 0 && secondComma > firstComma) {
      current_e = (uint32_t)payload.substring(0, firstComma).toInt();
      current_n = (uint32_t)payload.substring(firstComma + 1, secondComma).toInt();
      current_block_bits = (uint8_t)payload.substring(secondComma + 1).toInt();
      has_key = true;

      // Faz broadcast da chave pública para todos os Slaves
      sendPublicKeyTo(broadcastAddress);
      Serial.println("ACK:KEY_SENT");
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
  ensurePeer(broadcastAddress);

  Serial.print("READY:MASTER:");
  Serial.println(WiFi.macAddress());
}

void loop() {
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    processSerialCommand(line);
  }
}