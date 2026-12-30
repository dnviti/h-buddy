// Il componente sulla scheda: due compiti audio, le risorse che si passano e il dialogo che li guida.
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>

#include "allineatore.h"
#include "comune.h"
#include "dialogo.h"
#include "esp_audio.h"
#include "esp_prova.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "miscelatore.h"
#include "parole.h"
#include "prova_eco.h"
#include "tempo_reale.h"
#if CONFIG_VOCE_AFE
#include "esp_ingresso_afe.h"
#else
#include "esp_ingresso_semplice.h"
#endif

namespace voce {

class Voce final : public Comandi {
public:
    esp_err_t avvia(const ConfigVoce& c);
    // Da qualunque compito, senza attese.
    void manda(Evento e);
    // Aspetta la risposta del compito dell'ascolto, al massimo 300 ms.
    Pressione tasto(bool a_distanza);
    void muto(bool attivo) { muto_voluto_ = attivo; }
    void configura(const ConfigVoce& c);
    void volume(uint8_t percento);
    void prova_suono(const char* nome);
    void aggiornamento(bool in_corso);
    MisureVoce misure() const;
#if CONFIG_VOCE_AFE
    // Fa sentire un fruscio e misura l'eco in ogni microfono. Aspetta circa 2 s; falso se adesso non si può.
    bool prova_eco(std::array<EcoMicrofono, kMicrofoni>& esiti);
#endif
    Riproduttore& riproduttore() { return miscelatore_.voce(); }

    bool musica_inizio();
    size_t musica_audio(const int16_t* pcm, size_t coppie);
    size_t musica_spazio() const { return musica_viva() ? miscelatore_.musica().spazio() : 0; }
    void musica_fine();
    void musica_pausa(bool si);
    void musica_ferma();
    void musica_uscita(bool esterna);
    size_t musica_preleva(int16_t* stereo, size_t coppie);
    MisureMusica musica_misure() const;

private:
    enum class Tipo : uint8_t { Evento, Configurazione, Tasto };
    struct Messaggio {
        Tipo tipo;
        Evento evento;
        bool a_distanza;
        uint32_t numero; // della pressione: la risposta arrivata tardi a chi non aspetta più si riconosce
        ConfigVoce config;
    };
    struct RispostaTasto {
        uint32_t numero;
        Pressione esito;
    };

    // Comandi del dialogo: solo dal compito dell'ascolto.
    bool inizia(const char* origine) override;
    void fine_audio() override;
    void annulla() override;
    void prepara_risposta() override;
    void fine_risposta() override;
    void ferma_risposta() override;
    void microfoni(bool accesi) override;
    void suona(Suono s, bool sempre) override;

    void ascolto();
    void casse();
    void messaggi(uint32_t adesso);
    void applica(const ConfigVoce& c);
    void passo_dialogo(uint32_t adesso);
    void risorse();
    void parola(const BloccoIngresso& b, uint32_t adesso);
    void ricorda(const BloccoIngresso& b);
    void spedisci();
    void pubblica_misure();
    void guarda_tempo(uint32_t adesso);
    void riapri_ingresso();
    void apri_ingresso();
    bool riprendi();
    void libera_tutto();
    void sveglia_casse();
    void lascia_musica();
    bool fermo() const { return fermo_ || riavvio_; } // aggiornamento, oppure si riparte con un altro clock
    bool musica_viva() const { return musica_aperta_ && !fermo(); }

    // Con la PSRAM modello e risposta hanno ciascuno la sua memoria, e la parola si ascolta sempre.
    // Senza, si dividono lo stesso blocco: l'una o l'altra, mai insieme.
#if CONFIG_VOCE_AFE
    static constexpr bool kMemoriaUnica = false;
    static constexpr size_t kModelli = kCanali;
    static constexpr size_t kCampioniRisposta = 16000 * 2;
    static constexpr size_t kViePiene = kVie;
#else
    static constexpr bool kMemoriaUnica = true;
    static constexpr size_t kModelli = 1;
    static constexpr size_t kViePiene = 1; // una voce sola: la via unica è la stessa
#endif
    static constexpr size_t kPerModello = 40 * 1024;

    Audio audio_;
    mutable Miscelatore miscelatore_; // le sue misure si leggono da tutti i compiti
    Allineatore allineatore_;
#if CONFIG_VOCE_AFE
    IngressoAfe ingresso_{audio_, allineatore_};
#elif CONFIG_VOCE_PROVA
    IngressoProva ingresso_{audio_};
#else
    struct Vero final : IngressoSemplice {
        using IngressoSemplice::IngressoSemplice;
    } ingresso_{audio_};
#endif

    // Parola.
    Parole parole_;
    float fiducia_ = 0;
    bool microfoni_vivi_ = false, giudicati_ = false, modello_guasto_ = false, ingresso_aperto_ = false;
    uint32_t accesi_da_ = 0; // microfoni; `giudicati_` diventa vero quando si sa se funzionano
    bool da_riaprire_ = false, da_accendere_ = false;
    std::atomic<bool> muto_voluto_{false};
    MisureIngresso ingresso_misure_;
    TempoReale tempo_reale_;
    Finestra finestra_;
    uint32_t finestra_da_ = 0;
    std::atomic<uint32_t> buchi_{0}; // blocchi arrivati tardi alle casse
    size_t canali_ = 1, scelta_ = 1; // via mandata all'assistente: la voce che ha detto la parola, o quella unica

    // Ultimi istanti prima della parola, uno per via, poi coda verso l'assistente.
    static constexpr size_t kUltimi = 16 * 400;
    static constexpr size_t kPezzo = 320; // 20 ms
    std::array<Serbatoio, kViePiene> ultimi_; // memoria presa una volta sola in avvia()
    std::array<int16_t, kPezzo> pezzo_{};
    bool pezzo_pieno_ = false;
    uint32_t scartati_ = 0;

    uint8_t* memoria_modello_ = nullptr;
    int16_t* memoria_risposta_ = nullptr;
    size_t campioni_risposta_ = 0;
    bool coda_voluta_ = false, coda_aperta_ = false, coda_vecchia_ = false, fine_attesa_ = false;

    std::array<int16_t, 2 * kBloccoUscita> uscita_{};
    std::array<int16_t, kBlocco> riferimento_{};

    SemaphoreHandle_t blocco_musica_ = nullptr; // apertura e chiusura della musica
    int16_t* memoria_musica_ = nullptr;
    std::atomic<bool> musica_aperta_{false};
    size_t campioni_musica_ = 0;
    std::atomic<uint32_t> ferma_da_{0}; // quando è stato chiesto di fermarla, 0 = mai
    std::array<int16_t, 2 * kBloccoUscita> fuori_{}; // solo dell'uscita esterna
    size_t resto_ = 0;

    Dialogo dialogo_{*this};
    ConfigVoce config_{};
    QueueHandle_t coda_messaggi_ = nullptr, coda_tasto_ = nullptr;
    SemaphoreHandle_t blocco_tasto_ = nullptr;
    uint32_t pressioni_ = 0;
    std::atomic<uint32_t> attesa_{0}; // pressione a cui qualcuno aspetta ancora risposta, 0 = nessuna
    TaskHandle_t compito_ascolto_ = nullptr, compito_casse_ = nullptr;
    std::atomic<bool> fermo_{false}, riavvio_{false}, casse_libere_{false}, tutto_libero_{false};
    std::atomic<uint8_t> volume_{0}, volume_massimo_{100}, volume_musica_{100};
    mutable portMUX_TYPE lucchetto_misure_ = portMUX_INITIALIZER_UNLOCKED;
    MisureVoce misure_{};
    uint8_t giri_misure_ = 0;
};

} // namespace voce
