/*
 * MIT License
 * Copyright (c) 2017 Valdemar Erlingsson (Original CloudSeed C# / DSP Engine)
 * Copyright (c) 2020 Erwin Coumans / Keith Bloemer (C++ & Daisy Seed Port)
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Rev 3 Firmware Integration)
 */
#include "CloudSeedEngine.h"

// CloudSeed expects this exact global allocator symbol for its delay line pool in Daisy 64MB SDRAM
#define CUSTOM_POOL_SIZE (48 * 1024 * 1024)
ICIO500_SDRAM_BSS char custom_pool[CUSTOM_POOL_SIZE];
size_t                 pool_index = 0;

void* custom_pool_allocate(size_t size) {
    size = (size + 3U) & ~static_cast<size_t>(3U);
    if (pool_index + size >= CUSTOM_POOL_SIZE) {
        return nullptr;
    }
    void* ptr = &custom_pool[pool_index];
    pool_index += size;
    return ptr;
}

namespace {
icio500::Hardware                    g_hw;
icio500::Params                      g_params;
icio500::cloudseed::CloudSeedEngine  g_engine;

void AudioCallback(daisy::AudioHandle::InputBuffer  in,
                   daisy::AudioHandle::OutputBuffer out,
                   size_t                           size) {
    // ICIO500 Rev 3 is mono (Left channel in[0] / out[0]; Right channel is unconnected)
    g_engine.ProcessBlock(in[0], out[0], size);
    for (size_t i = 0; i < size; ++i) {
        out[1][i] = out[0][i];
    }
}
} // namespace

int main() {
    g_hw.Init(48);
    g_engine.Init(g_hw.SampleRate());
    g_engine.SetParams(g_params);
    g_hw.StartAudio(AudioCallback);

    while (true) {
        g_hw.PollControls(g_params);
        g_engine.SetParams(g_params);
        daisy::System::Delay(1);
    }
}
