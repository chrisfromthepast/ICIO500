/*
 * MIT License
 * Copyright (c) 2017 Valdemar Erlingsson (Original CloudSeed C# / DSP Engine)
 * Copyright (c) 2020 Erwin Coumans / Keith Bloemer (C++ & Daisy Seed Port)
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Rev 3 Firmware Integration)
 */
#pragma once

#include "icio500_hw.h"
#include "CloudSeed/Default.h"
#include "CloudSeed/ReverbController.h"
#include "CloudSeed/FastSin.h"
#include "CloudSeed/AudioLib/ValueTables.h"
#include <cmath>
#include <cstddef>

namespace icio500::cloudseed {

class CloudSeedEngine {
public:
    void Init(float sample_rate) {
        AudioLib::ValueTables::Init();
        CloudSeed::FastSin::Init();
        reverb_ = new CloudSeed::ReverbController(static_cast<int>(sample_rate));
        reverb_->initFactoryChorus();
        reverb_->ClearBuffers();
        prev_mix_     = -1.0f;
        prev_decay_   = -1.0f;
        prev_damping_ = -1.0f;
        prev_mod_     = -1.0f;
    }

    void SetParams(const Params& p) {
        if (!reverb_) return;
        constexpr float kEps = 0.005f;

        const float mix = ClampUnit(p.mix);
        if (std::fabs(mix - prev_mix_) > kEps) {
            reverb_->SetParameter(::Parameter::DryOut, 1.0f - mix);
            reverb_->SetParameter(::Parameter::MainOut, mix);
            reverb_->SetParameter(::Parameter::EarlyOut, mix * 0.85f);
            prev_mix_ = mix;
        }

        const float decay = ClampUnit(p.decay);
        if (std::fabs(decay - prev_decay_) > kEps) {
            reverb_->SetParameter(::Parameter::LineDecay, decay);
            prev_decay_ = decay;
        }

        const float damping = ClampUnit(p.damping);
        if (std::fabs(damping - prev_damping_) > kEps) {
            reverb_->SetParameter(::Parameter::PostCutoffFrequency, 1.0f - damping * 0.85f);
            prev_damping_ = damping;
        }

        const float mod = ClampUnit(p.mod);
        if (std::fabs(mod - prev_mod_) > kEps) {
            reverb_->SetParameter(::Parameter::LineModAmount, mod);
            reverb_->SetParameter(::Parameter::LateDiffusionFeedback, 0.35f + mod * 0.55f);
            prev_mod_ = mod;
        }
    }

    void ProcessBlock(const float* in_mono, float* out_mono, size_t size) {
        float        ins[2 * 48];
        float        outs[2 * 48];
        const size_t n = size <= 48 ? size : 48;

        for (size_t i = 0; i < n; ++i) {
            const float x  = in_mono[i];
            ins[2 * i]     = x;
            ins[2 * i + 1] = x;
        }

        reverb_->Process(ins, outs, static_cast<int>(n));

        for (size_t i = 0; i < n; ++i) {
            out_mono[i] = 0.5f * (outs[2 * i] + outs[2 * i + 1]);
        }
    }

private:
    CloudSeed::ReverbController* reverb_       = nullptr;
    float                        prev_mix_     = -1.0f;
    float                        prev_decay_   = -1.0f;
    float                        prev_damping_ = -1.0f;
    float                        prev_mod_     = -1.0f;
};

} // namespace icio500::cloudseed
