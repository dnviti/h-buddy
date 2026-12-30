# PC tests of the "voice" component. `./prepare.sh` downloads the libraries, then `make test`.
WORK ?= /tmp/h-buddy-voice-tests
VOICE := ../components/voice
TFLM := $(WORK)/tflm
FEAT := $(WORK)/features
OBJ := $(WORK)/obj

CXX := clang++
CPPFLAGS := -I$(VOICE)/src -I$(VOICE)/include -isystem $(TFLM) -isystem $(TFLM)/third_party/flatbuffers/include \
	-isystem $(TFLM)/third_party/kissfft -isystem $(FEAT)/include -I$(FEAT)/src \
	-DTF_LITE_STATIC_MEMORY -DTF_LITE_DISABLE_X86_NEON -MMD -MP
OURS := -std=gnu++20 -O2 -g -Wall -Wextra -Wshadow -Wdouble-promotion -fno-exceptions -fno-rtti
SAN ?= -fsanitize=address,undefined -fno-sanitize-recover=undefined

M := $(TFLM)/tensorflow/lite/micro
TFLM_SRC := $(filter-out %_test.cc $(M)/test_% $(M)/mock_% $(M)/fake_% $(M)/recording_%,$(wildcard $(M)/*.cc)) \
	$(filter-out %_test.cc,$(wildcard $(M)/kernels/*.cc)) $(wildcard $(M)/kernels/internal/*.cc) \
	$(M)/memory_planner/greedy_memory_planner.cc $(M)/memory_planner/linear_memory_planner.cc \
	$(filter-out %_test.cc,$(wildcard $(M)/arena_allocator/*.cc)) \
	$(wildcard $(TFLM)/tensorflow/lite/core/c/*.cc $(TFLM)/tensorflow/lite/core/api/*.cc $(TFLM)/tensorflow/lite/kernels/*.cc \
	$(TFLM)/tensorflow/lite/kernels/internal/*.cc $(TFLM)/tensorflow/compiler/mlir/lite/core/api/*.cc \
	$(TFLM)/tensorflow/compiler/mlir/lite/schema/*.cc)
FEAT_SRC := $(wildcard $(FEAT)/src/*.c)
PURE := $(filter-out $(VOICE)/src/esp_%,$(wildcard $(VOICE)/src/*.cpp))
TESTS := $(wildcard test_*.cpp) echo_test.cpp

LIB_O := $(patsubst $(WORK)/%,$(OBJ)/%.o,$(TFLM_SRC) $(FEAT_SRC))
PURE_O := $(patsubst $(VOICE)/src/%.cpp,$(OBJ)/voice/%.o,$(PURE))
TEST_PROG := $(patsubst %.cpp,$(OBJ)/%,$(TESTS)) $(OBJ)/test_audio_s31
PROG := $(TEST_PROG) $(OBJ)/scores $(OBJ)/filter

all: $(PROG)

test: all
	@set -e; for p in $(TEST_PROG); do echo "== $$(basename $$p)"; $$p; done
	@$(WORK)/venv/bin/python compare.py $(WORK)

$(OBJ)/lib.a: $(LIB_O)
	@ar rcs $@ $^
$(OBJ)/%.cc.o: $(WORK)/%.cc
	@mkdir -p $(@D); $(CXX) $(CPPFLAGS) -std=gnu++17 -O2 -w -fno-exceptions -fno-rtti -c $< -o $@
$(OBJ)/%.c.o: $(WORK)/%.c
	@mkdir -p $(@D); gcc $(CPPFLAGS) -O2 -w -c $< -o $@
$(OBJ)/voice/%.o: $(VOICE)/src/%.cpp
	@mkdir -p $(@D); $(CXX) $(CPPFLAGS) $(OURS) $(SAN) -c $< -o $@
# The real S31 board file, with fake pins and controllers.
$(OBJ)/test_audio_s31: audio_s31.cpp $(PURE_O) $(OBJ)/lib.a
	@mkdir -p $(@D); $(CXX) -Ifakes_s31 -I../boards/s31 -I../components/common/include $(CPPFLAGS) $(OURS) $(SAN) $< $(PURE_O) $(OBJ)/lib.a -o $@
$(OBJ)/%: %.cpp $(PURE_O) $(OBJ)/lib.a
	@mkdir -p $(@D); $(CXX) $(CPPFLAGS) $(OURS) $(SAN) $< $(PURE_O) $(OBJ)/lib.a -o $@

.PHONY: all test
.SECONDARY:
-include $(shell find $(OBJ) -name '*.d' 2>/dev/null)
