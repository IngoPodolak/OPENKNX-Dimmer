#pragma once
#include <cstdint>
#define NEO_GRB 0
#define NEO_KHZ800 0
struct Adafruit_NeoPixel { uint32_t c[14] = {}; static Adafruit_NeoPixel *last; Adafruit_NeoPixel(int, int, int) { last = this; } void begin() {} void clear() {} void show() {} void setPixelColor(int i, int r, int g, int b) { c[i] = r << 16 | g << 8 | b; } };
