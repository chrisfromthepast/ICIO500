TARGET = icio500_unified
APP_TYPE ?= BOOT_SRAM
OPT = -O3
CPP_STANDARD = -std=gnu++17

ROOMOVE_DSP_DIR ?= ../../Roomove/dsp

CPP_SOURCES = main.cpp \
              cloudseed/CloudSeed/FastSin.cpp \
              cloudseed/CloudSeed/AudioLib/Biquad.cpp \
              cloudseed/CloudSeed/AudioLib/ShaRandom.cpp \
              cloudseed/CloudSeed/AudioLib/ValueTables.cpp \
              cloudseed/CloudSeed/Utils/Sha256.cpp \
              $(ROOMOVE_DSP_DIR)/RoomoveDSP.cpp

LIBDAISY_DIR ?= ../libDaisy
C_INCLUDES += -I. -Icommon -Icloudseed -Icloudseed/CloudSeed -Idaisyverb -Ifunbox_reverbs -Icovol -Iroomove -I$(ROOMOVE_DSP_DIR)

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile
