#include <stddef.h>
#include <stdint.h>
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) { if (size && data[0] == 0x41) return 0; return 0; }
