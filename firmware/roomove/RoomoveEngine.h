/*
 * MIT License
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Roomove Firmware Target)
 */
#pragma once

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
