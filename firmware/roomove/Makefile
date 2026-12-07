TARGET = icio500_roomove
APP_TYPE ?= BOOT_SRAM
OPT = -O3
CPP_STANDARD = -std=gnu++17

ROOMOVE_DSP_DIR ?= ../../../Roomove/dsp

CPP_SOURCES = main.cpp \
              $(ROOMOVE_DSP_DIR)/RoomoveDSP.cpp

LIBDAISY_DIR ?= ../../libDaisy
C_INCLUDES += -I../common -I$(ROOMOVE_DSP_DIR)

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile
