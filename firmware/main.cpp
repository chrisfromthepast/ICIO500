/*
 * MIT License
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Unified Multi-Mode Firmware)
 */
#include "common/icio500_hw.h"

namespace {
icio500::Hardware       g_hw;
icio500::Params         g_params;
icio500::ModeCrossfader g_crossfader;

void AudioCallback(daisy::AudioHandle::InputBuffer  in,
                   daisy::AudioHandle::OutputBuffer out,
                   size_t                           size) {
    for (size_t i = 0; i < size; ++i) {
        icio500::EngineMode active = icio500::EngineMode::kCloudSeed;
        const float fade_gain      = g_crossfader.StepGain(active);

        // ICIO500 Rev 3 is mono (Left channel in[0] / out[0]; Right channel is unconnected)
        float wet_mono = in[0][i];

        switch (active) {
            case icio500::EngineMode::kCloudSeed:
            case icio500::EngineMode::kDaisyVerb:
            case icio500::EngineMode::kFunBox:
            case icio500::EngineMode::kConvol:
            case icio500::EngineMode::kRoomove:
            default:
                break;
        }

        const float mono_out = wet_mono * fade_gain;
        out[0][i]            = mono_out;
        out[1][i]            = mono_out;
    }
}
} // namespace

int main() {
    g_hw.Init(48);

    // Boot into Reverb (EngineMode::kCloudSeed) showing Param 0 (Cyan, bottom-to-top)
    g_params.mode = icio500::EngineMode::kCloudSeed;
    g_hw.StartAudio(AudioCallback);

    while (true) {
        g_hw.PollControls(g_params);
        g_crossfader.RequestMode(g_params.mode);
        daisy::System::Delay(1);
    }
}
