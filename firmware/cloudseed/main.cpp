/*
 * MIT License
 * Copyright (c) 2017 Valdemar Erlingsson (Original CloudSeed C# / DSP Engine)
 * Copyright (c) 2020 Erwin Coumans / Keith Bloemer (C++ & Daisy Seed Port)
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Rev 3 Firmware Integration)
 */

#include "icio500_hw.h"
#include "CloudSeed/Default.h"
#include "CloudSeed/ReverbController.h"
#include "CloudSeed/FastSin.h"
#include "CloudSeed/AudioLib/ValueTables.h"
#include <cmath>

// CloudSeed expects this exact global allocator symbol for its delay line pool in Daisy 64MB SDRAM
#define CUSTOM_POOL_SIZE (48 * 1024 * 1024)
ICIO500_SDRAM_BSS char custom_pool[CUSTOM_POOL_SIZE];
size_t                 pool_index = 0;

void* custom_pool_allocate(size_t size) {
    // 4-byte align allocations in SDRAM
    size = (size + 3U) & ~static_cast<size_t>(3U);
    if (pool_index + size >= CUSTOM_POOL_SIZE) {
        return nullptr;
    }
    void* ptr = &custom_pool[pool_index];
    pool_index += size;
    return ptr;
}

namespace {
icio500::Hardware            g_hw;
icio500::Params              g_params;
CloudSeed::ReverbController* g_reverb = nullptr;

float g_prev_mix     = -1.0f;
float g_prev_decay   = -1.0f;
float g_prev_damping = -1.0f;
float g_prev_mod     = -1.0f;

void ApplyParamsIfChanged(const icio500::Params& p) {
    if (!g_reverb) return;
    constexpr float kEps = 0.005f;

    const float mix = icio500::ClampUnit(p.mix);
    if (std::fabs(mix - g_prev_mix) > kEps) {
        g_reverb->SetParameter(::Parameter::DryOut, 1.0f - mix);
        g_reverb->SetParameter(::Parameter::MainOut, mix);
        g_reverb->SetParameter(::Parameter::EarlyOut, mix * 0.85f);
        g_prev_mix = mix;
    }

    const float decay = icio500::ClampUnit(p.decay);
    if (std::fabs(decay - g_prev_decay) > kEps) {
        g_reverb->SetParameter(::Parameter::LineDecay, decay);
        g_prev_decay = decay;
    }

    const float damping = icio500::ClampUnit(p.damping);
    if (std::fabs(damping - g_prev_damping) > kEps) {
        g_reverb->SetParameter(::Parameter::PostCutoffFrequency, 1.0f - damping * 0.85f);
        g_prev_damping = damping;
    }

    const float mod = icio500::ClampUnit(p.mod);
    if (std::fabs(mod - g_prev_mod) > kEps) {
        g_reverb->SetParameter(::Parameter::LineModAmount, mod);
        g_reverb->SetParameter(::Parameter::LateDiffusionFeedback, 0.35f + mod * 0.55f);
        g_prev_mod = mod;
    }
}

void AudioCallback(daisy::AudioHandle::InputBuffer  in,
                   daisy::AudioHandle::OutputBuffer out,
                   size_t                           size) {
    // ICIO500 Rev 3 is mono (Left channel in[0] / out[0]; Right channel is unconnected)
    float ins[2 * 48];
    float outs[2 * 48];
    const size_t n = size <= 48 ? size : 48;

    for (size_t i = 0; i < n; ++i) {
        const float x  = in[0][i];
        ins[2 * i]     = x;
        ins[2 * i + 1] = x;
    }

    g_reverb->Process(ins, outs, static_cast<int>(n));

    for (size_t i = 0; i < n; ++i) {
        const float mono_out = 0.5f * (outs[2 * i] + outs[2 * i + 1]);
        out[0][i]            = mono_out;
        out[1][i]            = mono_out;
    }
}
} // namespace

int main() {
    g_hw.Init(48);

    // Initialize CloudSeed lookup tables & instance in SDRAM pool
    AudioLib::ValueTables::Init();
    CloudSeed::FastSin::Init();

    g_reverb = new CloudSeed::ReverbController(static_cast<int>(g_hw.SampleRate()));
    g_reverb->initFactoryChorus();
    g_reverb->ClearBuffers();
    ApplyParamsIfChanged(g_params);

    g_hw.StartAudio(AudioCallback);

    while (true) {
        g_hw.PollControls(g_params);
        ApplyParamsIfChanged(g_params);
        daisy::System::Delay(1);
    }
}
