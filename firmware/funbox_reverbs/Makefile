TARGET = icio500_funbox_reverbs
APP_TYPE ?= BOOT_SRAM
OPT = -O3
CPP_STANDARD = -std=gnu++17

CPP_SOURCES = main.cpp

LIBDAISY_DIR ?= ../../libDaisy
C_INCLUDES += -I../common

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile
