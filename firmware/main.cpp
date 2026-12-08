/*
 * MIT License
 * Copyright (c) 2026 Chris Williams / SeaDubs (ICIO500 Unified 5-in-1 Multi-Mode Firmware)
 *
 * Modes (Hold encoder 2s to enter Purple Mode Select, turn to pick D1..D5, click to load):
 *   D1 (Top): CloudSeed Algorithmic Reverb
 *   D2:       DaisyVerb Dattorro Plate Reverb
 *   D3:       FunBox 8x8 Hadamard FDN + Shimmer Reverb
 *   D4:       Convol Partitioned IR Hall Convolution
 *   D5:       Roomove Dereverberation (1-knob Cyan control)
 */
#include "common/icio500_hw.h"
#include "cloudseed/CloudSeedEngine.h"
#include "daisyverb/DaisyVerbEngine.h"
#include "funbox_reverbs/FunBoxEngine.h"
#include "covol/ConvolEngine.h"
#include "roomove/RoomoveEngine.h"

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
icio500::Hardware       g_hw;
icio500::Params         g_params;
icio500::ModeCrossfader g_crossfader;

icio500::cloudseed::CloudSeedEngine                       g_cloudseed;
ICIO500_SDRAM_BSS icio500::daisyverb::DattorroPlateEngine g_daisyverb;
ICIO500_SDRAM_BSS icio500::funbox::FunBoxReverbEngine     g_funbox;
ICIO500_SDRAM_BSS icio500::convol::PartitionedConvolver   g_convol;
ICIO500_SDRAM_BSS icio500::roomove::RoomoveAdapter        g_roomove;

void ApplyParamsToMode(icio500::EngineMode mode, const icio500::Params& p) {
    switch (mode) {
        case icio500::EngineMode::kCloudSeed: g_cloudseed.SetParams(p); break;
        case icio500::EngineMode::kDaisyVerb: g_daisyverb.SetParams(p); break;
        case icio500::EngineMode::kFunBox:    g_funbox.SetParams(p);    break;
        case icio500::EngineMode::kConvol:    g_convol.SetParams(p);    break;
        case icio500::EngineMode::kRoomove:   g_roomove.SetParams(p);   break;
        default: break;
    }
}

void AudioCallback(daisy::AudioHandle::InputBuffer  in,
                   daisy::AudioHandle::OutputBuffer out,
                   size_t                           size) {
    // ICIO500 Rev 3 is mono (Left channel in[0] / out[0]; Right channel is unconnected)
    constexpr size_t kMaxBlock = 48;
    const size_t     n         = size <= kMaxBlock ? size : kMaxBlock;

    float               gains[kMaxBlock];
    float               wet[kMaxBlock];
    icio500::EngineMode active = icio500::EngineMode::kCloudSeed;

    for (size_t i = 0; i < n; ++i) {
        gains[i] = g_crossfader.StepGain(active);
    }

    switch (active) {
        case icio500::EngineMode::kCloudSeed:
            g_cloudseed.ProcessBlock(in[0], wet, n);
            break;
        case icio500::EngineMode::kDaisyVerb:
            for (size_t i = 0; i < n; ++i) {
                wet[i] = g_daisyverb.ProcessMono(in[0][i]);
            }
            break;
        case icio500::EngineMode::kFunBox:
            for (size_t i = 0; i < n; ++i) {
                wet[i] = g_funbox.ProcessMono(in[0][i]);
            }
            break;
        case icio500::EngineMode::kConvol:
            for (size_t i = 0; i < n; ++i) {
                wet[i] = g_convol.ProcessMono(in[0][i]);
            }
            break;
        case icio500::EngineMode::kRoomove:
            g_roomove.ProcessBlock(in[0], wet, n);
            break;
        default:
            for (size_t i = 0; i < n; ++i) {
                wet[i] = in[0][i];
            }
            break;
    }

    for (size_t i = 0; i < n; ++i) {
        const float mono_out = wet[i] * gains[i];
        out[0][i]            = mono_out;
        out[1][i]            = mono_out;
    }
}
} // namespace

int main() {
    g_hw.Init(48);
    const float sr = g_hw.SampleRate();

    g_cloudseed.Init(sr);
    g_daisyverb.Init(sr);
    g_funbox.Init(sr);
    g_convol.Init(sr);
    g_roomove.Init(sr);

    // Boot into CloudSeed Reverb (LED D1) showing Param 0 (Cyan Mix, bottom-to-top)
    g_params.mode = icio500::EngineMode::kCloudSeed;
    g_cloudseed.SetParams(g_params);
    g_daisyverb.SetParams(g_params);
    g_funbox.SetParams(g_params);
    g_convol.SetParams(g_params);
    g_roomove.SetParams(g_params);

    g_hw.StartAudio(AudioCallback);

    while (true) {
        g_hw.PollControls(g_params);
        g_crossfader.RequestMode(g_params.mode);
        ApplyParamsToMode(g_params.mode, g_params);
        daisy::System::Delay(1);
    }
}
