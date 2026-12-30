// Circular queue of 16-bit samples between two tasks, on memory belonging to its user.
#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

#ifdef ESP_PLATFORM
#include "freertos/FreeRTOS.h"
#else
#include <mutex>
#endif

namespace voice {

// Very short section, valid also between the two cores: inside there is only a copy of a few samples.
#ifdef ESP_PLATFORM
class SpinLock {
public:
    void lock() { portENTER_CRITICAL(&m_); }
    void unlock() { portEXIT_CRITICAL(&m_); }

private:
    portMUX_TYPE m_ = portMUX_INITIALIZER_UNLOCKED;
};
#else
using SpinLock = std::mutex;
#endif

class Locked {
public:
    explicit Locked(SpinLock& l) : lock_(l) { lock_.lock(); }
    ~Locked() { lock_.unlock(); }
    Locked(const Locked&) = delete;
    Locked& operator=(const Locked&) = delete;

private:
    SpinLock& lock_;
};

class RingBuffer {
public:
    void attach(int16_t* memory, size_t samples) {
        const Locked c(lock_);
        memory_ = memory;
        capacity_ = samples;
        head_ = filled_ = 0;
    }
    // After this call nobody touches the memory any more.
    void detach() { attach(nullptr, 0); }
    void clear() {
        const Locked c(lock_);
        head_ = filled_ = 0;
    }

    // Returns how many samples went in.
    size_t write(const int16_t* from, size_t n) {
        size_t done = 0;
        while (done < n) {
            const Locked c(lock_);
            const size_t where = head_ + filled_ < capacity_ ? head_ + filled_ : head_ + filled_ - capacity_;
            const size_t k = std::min({n - done, capacity_ - filled_, capacity_ - where, kChunk});
            if (k == 0) break;
            std::memcpy(memory_ + where, from + done, k * sizeof(int16_t));
            filled_ += k;
            done += k;
        }
        return done;
    }

    // Returns how many samples came out; a null `to` discards them.
    size_t read(int16_t* a, size_t n) {
        size_t done = 0;
        while (done < n) {
            const Locked c(lock_);
            const size_t k = std::min({n - done, filled_, capacity_ - head_, kChunk});
            if (k == 0) break;
            if (a != nullptr) std::memcpy(a + done, memory_ + head_, k * sizeof(int16_t));
            head_ = head_ + k == capacity_ ? 0 : head_ + k;
            filled_ -= k;
            done += k;
        }
        return done;
    }

    size_t filled() const {
        const Locked c(lock_);
        return filled_;
    }
    size_t room() const {
        const Locked c(lock_);
        return capacity_ - filled_;
    }

private:
    static constexpr size_t kChunk = 160;
    mutable SpinLock lock_;
    int16_t* memory_ = nullptr;
    size_t capacity_ = 0, head_ = 0, filled_ = 0;
};

} // namespace voice
