#pragma once
#include <cstdint>
namespace HCL { struct MasterManager { static const uint8_t MAX_MASTERS = 16; bool isApplyBlocked() const { return false; } }; extern MasterManager masterManager; }
