#include "nasa.h"
#include "nasa_client_message.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome {
namespace samsung_nasa {

MessageSet MessageSet::decode(std::vector<uint8_t> &data, unsigned int index, int capacity, unsigned int packet_end) {
  // the payload ends before CRC and end byte: a packet declaring more messages than it holds must not be read past it.
  // size = 0 means "does not fit", the caller stops there
  const unsigned int end = packet_end - 3;
  MessageSet set = MessageSet(index + 2 <= end ? (uint32_t) data[index] * 256U + (uint32_t) data[index + 1] : 0);
  static const unsigned int LENGTH[] = {3, 4, 6, 2};  // by type: Enum, Variable, LongVariable, Structure
  if (index + LENGTH[set.type] > end || (set.type == Structure && capacity != 1)) {
    ESP_LOGE(TAG, "message 0x%04X does not fit in the packet (capacity %d)", set.messageNumber, capacity);
    set.size = 0;
    return set;
  }
  switch (set.type) {
    case Enum:
      set.value = (int) data[index + 2];
      set.size = 3;
      break;
    case Variable:
      set.value = (int) data[index + 2] << 8 | (int) data[index + 3];
      set.size = 4;
      break;
    case LongVariable:
      set.value = (int) data[index + 2] << 24 | (int) data[index + 3] << 16 | (int) data[index + 4] << 8 |
                  (int) data[index + 5];
      set.size = 6;
      break;
    case Structure:
      Buffer buffer;
      set.size = (int) packet_end - (int) index - 3;  // 3 = CRC + end byte // use the packet end, not the buffer size: the buffer may already hold the next packet
      if (set.size < 2 || set.size - 2 > (int) sizeof(buffer.data)) {
        ESP_LOGE(TAG, "structure size out of range: %d", set.size);
        buffer.size = 0;
        set.structure = buffer;
        return set;
      }
      buffer.size = set.size - 2;
      for (int i = 0; i < buffer.size; i++) {
        buffer.data[i] = data[index + 2 + i];  // payload starts after the 2-byte message number
      }
      set.structure = buffer;
      break;
    default:
      ESP_LOGE(TAG, "Unkown type");
  }
  return set;
};

void MessageSet::encode(std::vector<uint8_t> &data) {
  data.push_back((uint8_t) (this->messageNumber >> 8) & 0xff);
  data.push_back((uint8_t) (this->messageNumber & 0xff));
  switch (type) {
    case Enum:
      data.push_back((uint8_t) value);
      break;
    case Variable:
      // big endian, negative values as two's complement
      data.push_back((uint8_t) ((value >> 8) & 0xff));
      data.push_back((uint8_t) (value & 0xff));
      break;
    case LongVariable:
      // big endian like decode()
      data.push_back((uint8_t) ((value >> 24) & 0xff));
      data.push_back((uint8_t) ((value >> 16) & 0xff));
      data.push_back((uint8_t) ((value >> 8) & 0xff));
      data.push_back((uint8_t) (value & 0xff));
      break;
    case Structure:
      for (int i = 0; i < structure.size; i++) {
        data.push_back(structure.data[i]);
      }
      break;
    default:
      ESP_LOGE(TAG, "Unkown type");
  }
}

std::string MessageSet::to_string() {
  char buf[64];
  switch (type) {
    case Enum:
      snprintf(buf, sizeof(buf), "Enum %04X = %ld", messageNumber, value);
      return std::string(buf);
    case Variable:
      snprintf(buf, sizeof(buf), "Variable %04X = %ld", messageNumber, value);
      return std::string(buf);
    case LongVariable:
      snprintf(buf, sizeof(buf), "LongVariable %04X = %ld", messageNumber, value);
      return std::string(buf);
    case Structure:
      snprintf(buf, sizeof(buf), "Structure %04X = %zu", messageNumber, structure.size);
      return std::string(buf);
    default:
      return "Unknown";
  }
}


}  // namespace samsung_nasa
}  // namespace esphome
