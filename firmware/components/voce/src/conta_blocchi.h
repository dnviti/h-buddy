// Quanti blocchi da 10 ms sono passati davvero. Mentre la flash si scrive gli avvisi del controllore audio aspettano, e più blocchi
// ne lasciano uno solo: contando gli avvisi, eco e riferimento resterebbero sfalsati per sempre. L'orologio invece non salta.
#pragma once

#include <cstdint>

namespace voce {

class ContaBlocchi {
public:
    static constexpr int64_t kPeriodo = 10'000; // microsecondi

    // Il controllore parte all'istante `us`.
    void parti(int64_t us) {
        giusto_ = us;
        tardi_ = 0;
    }
    // Un avviso all'istante `us`: rende i blocchi finiti dall'avviso prima. Zero corregge un blocco contato in anticipo.
    int32_t avviso(int64_t us) {
        const int64_t passati = us - giusto_ + kTolleranza;
        const int64_t n = passati > 0 ? passati / kPeriodo : 0;
        giusto_ += n * kPeriodo;
        const int64_t scarto = us - giusto_;
        // Gli avvisi arrivano solo in ritardo: il più puntuale dà il passo, e si insegue piano la deriva fra i due orologi.
        giusto_ += scarto < kTolleranza ? (scarto < 0 ? scarto : scarto / 32) : 1;
        tardi_ = static_cast<uint32_t>(us - giusto_);
        return static_cast<int32_t>(n);
    }
    uint32_t tardi() const { return tardi_; } // ritardo dell'ultimo avviso, in microsecondi

private:
    static constexpr int64_t kTolleranza = 100;
    int64_t giusto_ = 0;
    uint32_t tardi_ = 0;
};

} // namespace voce
