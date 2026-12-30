// Microfoni e casse sulla scheda. Due montaggi, stessa interfaccia:
//  - esp_audio_due_bus.cpp: due microfoni a 16 kHz e casse a 48 kHz su due bus separati (banco di prova HW-394);
//  - esp_audio_pdm.cpp: quattro microfoni PDM e casse a 48 kHz, clock dallo stesso APLL (ESP32-S31).
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>

#include "driver/i2s_std.h"
#include "esp_err.h"
#include "catena.h"
#include "conta_blocchi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "musica.h"
#include "ricampiona.h"
#include "sdkconfig.h"

namespace voce {

#if CONFIG_VOCE_AFE
constexpr size_t kMicrofoni = 4;
constexpr size_t kBloccoMicrofoni = kBloccoUscita; // 10 ms a 48 kHz
#else
constexpr size_t kMicrofoni = 2;
constexpr size_t kBloccoMicrofoni = kBlocco; // 10 ms a 16 kHz
#endif

class Audio {
public:
    esp_err_t apri(); // i microfoni restano spenti: li accende microfoni(true)
    void chiudi();
    bool aperto() const { return microfoni_ != nullptr; }

    // Ferma o fa ripartire il loro clock; le casse non se ne accorgono.
    void microfoni(bool accesi);
    bool microfoni_accesi() const { return microfoni_accesi_; }
    // 10 ms alternati, 24 bit in alto: al massimo kMicrofoni * kBloccoMicrofoni campioni. Falso se non arriva niente in tempo.
    bool leggi(int32_t* campioni);
    uint32_t ascoltato() const { return ascoltato_; } // numero del blocco appena letto
    uint32_t persi() const { return persi_; }
#if CONFIG_VOCE_AFE
    // Clock dei microfoni a 2,048 MHz invece di 3,072, per fili lunghi: vale dalla prossima apri().
    void clock_ridotto(bool si) { ridotto_voluto_ = si; }
    bool da_riaprire() const { return aperto() && ridotto_ != ridotto_voluto_; }
    size_t rapporto() const { return ridotto_ ? 1 : kRapporto; } // i campioni arrivano a 16 kHz per questo numero
#endif

    // Casse, da un altro compito. Senza clock il MAX98357A va in riposo da solo.
    void accendi();
    void spegni();
    bool accese() const { return accese_; }
    bool scrivi(const int16_t* stereo); // kBloccoUscita coppie; aspetta che ci sia posto
    uint32_t suonera() const { return suonera_; } // in quale blocco uscirà ciò che si è appena scritto

private:
    i2s_chan_handle_t microfoni_ = nullptr, casse_ = nullptr;
    std::atomic<uint32_t> persi_{0}, saltati_{0};
    uint32_t letti_ = 0, ascoltato_ = 0;
    uint32_t scritti_ = 0, suonera_ = 0;
    bool accese_ = false;
    static constexpr uint8_t kRiscaldamento = 10; // blocchi: appena parte il clock i microfoni danno valori a caso
    std::atomic<bool> microfoni_accesi_{false};
    uint8_t da_scaldare_ = 0;
#if CONFIG_VOCE_AFE
    ContaBlocchi conta_microfoni_, conta_casse_; // solo degli avvisi del controllore
    std::atomic<uint32_t> usciti_{0}, tardi_{0}; // blocchi già suonati; ritardo dell'ultimo avviso
    std::atomic<TaskHandle_t> attende_{nullptr}; // chi aspetta l'inizio del prossimo blocco delle casse
    bool ridotto_ = false, ridotto_voluto_ = false;
#endif
};

} // namespace voce
