/*
 * MIT License
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Roomove Firmware Target)
 */
#include "icio500_hw.h"
#include "RoomoveDSP.h"
#include <cstddef>

namespace icio500::roomove {

class RoomoveAdapter {
public:
    void Init(float sample_rate) noexcept {
        roomoveDspStateInit(&state_, sample_rate);
        roomoveDspStateSetArmorStrength(&state_, 0.45f);
        roomoveDspStateSetMask(&state_, 1.0f);
    }

    void SetParams(const Params& p) noexcept {
        // Param 0 (Cyan, single-knob Roomove mode): dereverberation armor strength (0% dry -> 100% full dereverb)
        roomoveDspStateSetArmorStrength(&state_, ClampUnit(p.mix));
        roomoveDspStateSetMask(&state_, 1.0f);
    }

    void ProcessBlock(const float* in_mono, float* out_mono, size_t size) noexcept {
        roomoveDspStateProcessAudioNoAlias(&state_, in_mono, out_mono, static_cast<int>(size));
    }

private:
    RoomoveDspState state_{};
};

} // namespace icio500::roomove

namespace {
icio500::Hardware                                  g_hw;
icio500::Params                                    g_params;
ICIO500_SDRAM_BSS icio500::roomove::RoomoveAdapter g_engine;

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
    g_params.mode = icio500::EngineMode::kRoomove;
    g_engine.Init(g_hw.SampleRate());
    g_engine.SetParams(g_params);
    g_hw.StartAudio(AudioCallback);

    while (true) {
        g_hw.PollControls(g_params);
        g_engine.SetParams(g_params);
        daisy::System::Delay(1);
    }
}
