/*
 * MIT License
 * Copyright (c) 2024 Keith Bloemer / GuitarML (FunBox Reverb Concepts)
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Portable FDN/Shimmer Engine)
 */
#include "FunBoxEngine.h"

namespace {
icio500::Hardware                                     g_hw;
icio500::Params                                       g_params;
ICIO500_SDRAM_BSS icio500::funbox::FunBoxReverbEngine g_engine;

void AudioCallback(daisy::AudioHandle::InputBuffer  in,
                   daisy::AudioHandle::OutputBuffer out,
                   size_t                           size) {
    // ICIO500 Rev 3 is mono (Left channel in[0] / out[0]; Right channel is unconnected)
    for (size_t i = 0; i < size; ++i) {
        const float mono_out = g_engine.ProcessMono(in[0][i]);
        out[0][i]            = mono_out;
        out[1][i]            = mono_out;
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
