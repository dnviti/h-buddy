#include "esp_ingresso_afe.h"

#include <algorithm>
#include <cmath>

#include "assi.h"
#include "comune.h"
#include "esp_log.h"
#include "esp_prova.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce_afe";
constexpr UBaseType_t kPriorita = 13; // legge i microfoni: prima di tutto il resto dell'audio
constexpr uint32_t kPila = 8192;
// Prima del front-end non si alza niente: a 10 cm dalle casse i microfoni sentono forte, e un'eco che satura non si toglie più.
constexpr float kGuadagnoParola = 8.0f; // 18 dB, come la catena semplice

int16_t a_16_bit(float x) { return static_cast<int16_t>(std::lrintf(std::clamp(x, -32768.0f, 32767.0f))); }

} // namespace

bool IngressoAfe::scegli(Elaborazione e, uint8_t microfoni) {
    microfoni = std::clamp<uint8_t>(microfoni, 2, kMicrofoni);
    const bool cambia = e != quale_ || microfoni != quanti_;
    quale_ = e;
    quanti_ = microfoni;
    return cambia;
}

bool IngressoAfe::apri() {
    const esp_err_t e = afe_.apri(quale_, quanti_);
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "front-end non avviato: %s", esp_err_to_name(e));
        return false;
    }
    if (afe_.campioni_per_volta() > kMassimoPezzo) {
        afe_.chiudi();
        return false;
    }
    fette_.azzera();
    ferma_ = false;
    const bool creato = xTaskCreatePinnedToCore([](void* v) { static_cast<IngressoAfe*>(v)->alimenta(); }, "voce_afe", kPila, this, kPriorita,
                                                &compito_, CORE_AUDIO) == pdPASS;
    if (!creato) {
        compito_ = nullptr;
        afe_.chiudi();
    }
    return creato;
}

void IngressoAfe::chiudi() {
    if (compito_ != nullptr) {
        ferma_ = true;
        while (eTaskGetState(compito_) != eSuspended) vTaskDelay(1);
        vTaskDelete(compito_);
        compito_ = nullptr;
    }
    afe_.chiudi();
    // Niente voce lasciata in giro.
    campioni_.fill(0);
    pezzo_.fill(0);
    for (auto& x : parola_) x.fill(0);
    for (auto& x : invio_) x.fill(0);
}

void IngressoAfe::guadagno_db(float db) {
    for (Guadagno& g : guadagni_) g.massimo_db(db);
}

// Quattro canali a 16 kHz e il riferimento dello stesso blocco, alternati come li vuole il front-end.
void IngressoAfe::prepara_blocco(const int32_t* campioni, int16_t* alternati) {
    const size_t rapporto = audio_.rapporto();
    std::array<int32_t, kMicrofoni * kBlocco> radi;
    for (size_t i = 0; i < kBlocco; ++i)
        for (size_t c = 0; c < kMicrofoni; ++c) radi[kMicrofoni * i + c] = campioni[kMicrofoni * rapporto * i + c];
    salute_.blocco(radi.data(), kMicrofoni, kBlocco);

    std::array<float, kBloccoMicrofoni> x;
    std::array<float, kBlocco> y;
    for (size_t c = 0; c < kMicrofoni; ++c) {
        for (size_t i = 0; i < rapporto * kBlocco; ++i) x[i] = float(campioni[kMicrofoni * i + c]) / 65536.0f;
        if (rapporto == 1) ritarda_[c](x.data(), y.data(), kBlocco);
        else scendi_[c](x.data(), y.data(), kBlocco);
        float e = 0;
        for (size_t i = 0; i < kBlocco; ++i) {
            alternati[Afe::kIngressi * i + c] = a_16_bit(y[i]);
            e += y[i] * y[i];
        }
        energia_[c] += 0.2f * (e / float(kBlocco) - energia_[c]);
        const bool vivo = salute_.vivo(c);
        vivi_[c] = vivo;
        livello_[c] = vivo ? std::clamp(10.0f * std::log10(energia_[c] / (32768.0f * 32768.0f) + 1e-12f), -90.0f, 0.0f) : -90.0f;
    }
    std::array<int16_t, kBlocco> rif;
    casse_.preleva(audio_.ascoltato(), rif.data());
    for (size_t i = 0; i < kBlocco; ++i) alternati[Afe::kIngressi * i + kMicrofoni] = rif[i];
    registratore_.blocco(alternati);
    prova_allineamento(alternati);
}

void IngressoAfe::alimenta() {
    const size_t voluti = afe_.campioni_per_volta();
    size_t pieni = 0;
    while (!ferma_) {
        if (!audio_.leggi(campioni_.data())) continue; // leggi() ha già aspettato
        prepara_blocco(campioni_.data(), &pezzo_[Afe::kIngressi * pieni]);
        pieni += kBlocco;
        size_t dati = 0;
        for (; pieni - dati >= voluti; dati += voluti) afe_.dai(&pezzo_[Afe::kIngressi * dati]);
        std::copy(pezzo_.begin() + long(Afe::kIngressi * dati), pezzo_.begin() + long(Afe::kIngressi * pieni), pezzo_.begin());
        pieni -= dati;
    }
    vTaskSuspend(nullptr); // chi chiude aspetta questo e poi lo elimina
}

bool IngressoAfe::leggi(BloccoIngresso& b) {
    std::array<const int16_t*, kVie> via;
    while (!fette_.prossimo(via)) {
        Afe::Risultato r;
        if (!afe_.prendi(r, 60)) return false;
        canali_ = r.canali;
        gradi_ = r.gradi;
        riserva_ = std::min(riserva_, r.riserva);
        if (!fette_.aggiungi(r.vie.data(), r.canali + 1, r.n)) return false;
    }
    b.canali = canali_;
    std::array<float, kBlocco> x;
    for (size_t v = 0; v <= canali_; ++v) {
        float e = 0;
        for (size_t i = 0; i < kBlocco; ++i) {
            x[i] = float(via[v][i]) / 32768.0f;
            e += x[i] * x[i];
            if (v < canali_) parola_[v][i] = a_16_bit(float(via[v][i]) * kGuadagnoParola);
        }
        // Dopo il front-end il fondo è quasi silenzio: basta una soglia fissa, -60 dB.
        guadagni_[v].elabora(x.data(), invio_[v].data(), kBlocco, e / float(kBlocco) > 1e-6f);
        if (v < canali_) b.parola[v] = parola_[v].data();
        b.invio[v] = invio_[v].data();
    }
    return true;
}

MisureIngresso IngressoAfe::misure() {
    MisureIngresso m;
    m.microfoni = kMicrofoni;
    for (size_t c = 0; c < kMicrofoni; ++c) {
        m.vivi[c] = vivi_[c];
        m.usati[c] = Afe::usato(c, quanti_);
        m.livello_db[c] = livello_[c];
    }
    m.direzione = gradi_ >= 0;
    if (m.direzione) m.gradi = assi::direzione(gradi_);
    m.persi = audio_.persi() * kBlocco;
    m.riserva = riserva_;
    riserva_ = 1;
    return m;
}

} // namespace voce
