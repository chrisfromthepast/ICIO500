TARGET = icio500_cloudseed
APP_TYPE ?= BOOT_SRAM
OPT = -O3
CPP_STANDARD = -std=gnu++17

CPP_SOURCES = main.cpp \
              CloudSeed/FastSin.cpp \
              CloudSeed/AudioLib/Biquad.cpp \
              CloudSeed/AudioLib/ShaRandom.cpp \
              CloudSeed/AudioLib/ValueTables.cpp \
              CloudSeed/Utils/Sha256.cpp

LIBDAISY_DIR ?= ../../libDaisy
C_INCLUDES += -I../common -ICloudSeed

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile
