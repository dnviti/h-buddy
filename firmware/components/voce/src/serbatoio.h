// Coda circolare di campioni a 16 bit fra due compiti, su memoria di chi la usa.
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

namespace voce {

// Sezione brevissima, valida anche fra i due core: dentro c'è solo una copia di pochi campioni.
#ifdef ESP_PLATFORM
class Lucchetto {
public:
    void lock() { portENTER_CRITICAL(&m_); }
    void unlock() { portEXIT_CRITICAL(&m_); }

private:
    portMUX_TYPE m_ = portMUX_INITIALIZER_UNLOCKED;
};
#else
using Lucchetto = std::mutex;
#endif

class Chiuso {
public:
    explicit Chiuso(Lucchetto& l) : l_(l) { l_.lock(); }
    ~Chiuso() { l_.unlock(); }
    Chiuso(const Chiuso&) = delete;
    Chiuso& operator=(const Chiuso&) = delete;

private:
    Lucchetto& l_;
};

class Serbatoio {
public:
    void collega(int16_t* memoria, size_t campioni) {
        const Chiuso c(l_);
        memoria_ = memoria;
        capienza_ = campioni;
        inizio_ = pieni_ = 0;
    }
    // Dopo questa chiamata nessuno tocca più la memoria.
    void scollega() { collega(nullptr, 0); }
    void svuota() {
        const Chiuso c(l_);
        inizio_ = pieni_ = 0;
    }

    // Restituisce quanti campioni sono entrati.
    size_t scrivi(const int16_t* da, size_t n) {
        size_t fatti = 0;
        while (fatti < n) {
            const Chiuso c(l_);
            const size_t dove = inizio_ + pieni_ < capienza_ ? inizio_ + pieni_ : inizio_ + pieni_ - capienza_;
            const size_t k = std::min({n - fatti, capienza_ - pieni_, capienza_ - dove, kPezzo});
            if (k == 0) break;
            std::memcpy(memoria_ + dove, da + fatti, k * sizeof(int16_t));
            pieni_ += k;
            fatti += k;
        }
        return fatti;
    }

    // Restituisce quanti campioni sono usciti; `a` nullo li butta.
    size_t leggi(int16_t* a, size_t n) {
        size_t fatti = 0;
        while (fatti < n) {
            const Chiuso c(l_);
            const size_t k = std::min({n - fatti, pieni_, capienza_ - inizio_, kPezzo});
            if (k == 0) break;
            if (a != nullptr) std::memcpy(a + fatti, memoria_ + inizio_, k * sizeof(int16_t));
            inizio_ = inizio_ + k == capienza_ ? 0 : inizio_ + k;
            pieni_ -= k;
            fatti += k;
        }
        return fatti;
    }

    size_t pieni() const {
        const Chiuso c(l_);
        return pieni_;
    }
    size_t liberi() const {
        const Chiuso c(l_);
        return capienza_ - pieni_;
    }

private:
    static constexpr size_t kPezzo = 160;
    mutable Lucchetto l_;
    int16_t* memoria_ = nullptr;
    size_t capienza_ = 0, inizio_ = 0, pieni_ = 0;
};

} // namespace voce
