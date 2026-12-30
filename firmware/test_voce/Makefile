# Prove su PC del componente «voce». `./prepara.sh` scarica le librerie, poi `make prova`.
LAVORO ?= /tmp/alto-voce-prove
VOCE := ../components/voce
TFLM := $(LAVORO)/tflm
CAR := $(LAVORO)/caratteristiche
OBJ := $(LAVORO)/obj

CXX := clang++
CPPFLAGS := -I$(VOCE)/src -I$(VOCE)/include -isystem $(TFLM) -isystem $(TFLM)/third_party/flatbuffers/include \
	-isystem $(TFLM)/third_party/kissfft -isystem $(CAR)/include -I$(CAR)/src \
	-DTF_LITE_STATIC_MEMORY -DTF_LITE_DISABLE_X86_NEON -MMD -MP
NOSTRO := -std=gnu++20 -O2 -g -Wall -Wextra -Wshadow -Wdouble-promotion -fno-exceptions -fno-rtti
SAN ?= -fsanitize=address,undefined -fno-sanitize-recover=undefined

M := $(TFLM)/tensorflow/lite/micro
TFLM_SRC := $(filter-out %_test.cc $(M)/test_% $(M)/mock_% $(M)/fake_% $(M)/recording_%,$(wildcard $(M)/*.cc)) \
	$(filter-out %_test.cc,$(wildcard $(M)/kernels/*.cc)) $(wildcard $(M)/kernels/internal/*.cc) \
	$(M)/memory_planner/greedy_memory_planner.cc $(M)/memory_planner/linear_memory_planner.cc \
	$(filter-out %_test.cc,$(wildcard $(M)/arena_allocator/*.cc)) \
	$(wildcard $(TFLM)/tensorflow/lite/core/c/*.cc $(TFLM)/tensorflow/lite/core/api/*.cc $(TFLM)/tensorflow/lite/kernels/*.cc \
	$(TFLM)/tensorflow/lite/kernels/internal/*.cc $(TFLM)/tensorflow/compiler/mlir/lite/core/api/*.cc \
	$(TFLM)/tensorflow/compiler/mlir/lite/schema/*.cc)
CAR_SRC := $(wildcard $(CAR)/src/*.c)
PURO := $(filter-out $(VOCE)/src/esp_%,$(wildcard $(VOCE)/src/*.cpp))
PROVE := $(wildcard prova_*.cpp)

LIB_O := $(patsubst $(LAVORO)/%,$(OBJ)/%.o,$(TFLM_SRC) $(CAR_SRC))
PURO_O := $(patsubst $(VOCE)/src/%.cpp,$(OBJ)/voce/%.o,$(PURO))
PROG := $(patsubst %.cpp,$(OBJ)/%,$(PROVE)) $(OBJ)/punteggi $(OBJ)/filtra $(OBJ)/prova_audio_s31

all: $(PROG)

prova: all
	@set -e; for p in $(filter $(OBJ)/prova_%,$(PROG)); do echo "== $$(basename $$p)"; $$p; done
	@$(LAVORO)/ven/bin/python confronta.py $(LAVORO)

$(OBJ)/lib.a: $(LIB_O)
	@ar rcs $@ $^
$(OBJ)/%.cc.o: $(LAVORO)/%.cc
	@mkdir -p $(@D); $(CXX) $(CPPFLAGS) -std=gnu++17 -O2 -w -fno-exceptions -fno-rtti -c $< -o $@
$(OBJ)/%.c.o: $(LAVORO)/%.c
	@mkdir -p $(@D); gcc $(CPPFLAGS) -O2 -w -c $< -o $@
$(OBJ)/voce/%.o: $(VOCE)/src/%.cpp
	@mkdir -p $(@D); $(CXX) $(CPPFLAGS) $(NOSTRO) $(SAN) -c $< -o $@
# Il file della scheda S31 vero, con piedini e controllori finti.
$(OBJ)/prova_audio_s31: audio_s31.cpp $(PURO_O) $(OBJ)/lib.a
	@mkdir -p $(@D); $(CXX) -Ifinti_s31 -I../schede/s31 -I../components/comune/include $(CPPFLAGS) $(NOSTRO) $(SAN) $< $(PURO_O) $(OBJ)/lib.a -o $@
$(OBJ)/%: %.cpp $(PURO_O) $(OBJ)/lib.a
	@mkdir -p $(@D); $(CXX) $(CPPFLAGS) $(NOSTRO) $(SAN) $< $(PURO_O) $(OBJ)/lib.a -o $@

.PHONY: all prova
.SECONDARY:
-include $(shell find $(OBJ) -name '*.d' 2>/dev/null)
