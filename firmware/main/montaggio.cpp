// Prove del montaggio dal seriale, una riga di risposta che inizia con «PROVA »: vedi README, «Comandi del banco».
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iterator>

#include "assistente.h"
#include "driver/gpio.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "prove.h"
#include "sistema.h"

namespace {
void scheda(const char*) {
    uint32_t flash = 0;
    esp_flash_get_physical_size(nullptr, &flash);
    const auto mb = [](size_t n) { return static_cast<unsigned>((n + (1 << 19)) >> 20); };
    printf("PROVA scheda: %s, firmware %s, chip %s, flash %u MB, PSRAM %u MB, modelli %s\n", SCHEDA_NOME, sistema_versione(), CONFIG_IDF_TARGET,
           mb(flash), mb(heap_caps_get_total_size(MALLOC_CAP_SPIRAM)), modelli_aggiornabili() ? "si" : "no");
}

void pulsante(const char*) {
    const auto premuto = [] { return gpio_get_level(static_cast<gpio_num_t>(piedini::TASTO)) == 0; };
    const int64_t fine = esp_timer_get_time() + 15000000;
    int pressioni = 0;
    bool prima = premuto();
    printf("PROVA pulsante: %s\n", prima ? "premuto" : "rilasciato");
    while (esp_timer_get_time() < fine) {
        vTaskDelay(pdMS_TO_TICKS(30)); // più lungo dei rimbalzi
        const bool ora = premuto();
        if (ora == prima) continue;
        prima = ora;
        pressioni += ora;
        printf("PROVA pulsante: %s\n", ora ? "premuto" : "rilasciato");
    }
    printf("PROVA pulsante: fine, %d pressioni\n", pressioni);
}

void luce(const char* quale) {
    constexpr struct { const char* nome; uint8_t r, g, b; } COLORI[] = {{"rosso", 255, 0, 0}, {"verde", 0, 255, 0}, {"blu", 0, 0, 255}, {"spenta", 0, 0, 0}};
    for (const auto& c : COLORI)
        if (!strcmp(c.nome, quale)) {
            luce_prova(c.r, c.g, c.b, 5000);
            printf("PROVA luce: %s\n", quale);
            return;
        }
    printf("PROVA errore: rosso, verde, blu o spenta\n");
}

void livelli(const char* secondi) {
    const int chiesti = atoi(secondi);
    for (int s = 0; s < (chiesti > 0 && chiesti <= 600 ? chiesti : 10); s++) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        const MisureVoce m = voce_misure();
        if (!m.quanti_microfoni) {
            printf("PROVA livelli: questa scheda non ha microfoni\n");
            return;
        }
        printf("PROVA livelli:");
        for (int i = 0; i < m.quanti_microfoni; i++) printf(" M%d %.1f", i + 1, m.livello_db[i]);
        printf(" dBFS\n");
    }
}

void muto(const char* comando) {
    if (!strcmp(comando, "si") || !strcmp(comando, "no")) {
        if (!muto_imposta(comando[0] == 's', "banco")) printf("PROVA errore: muto non confermato\n");
    } else if (*comando) {
        printf("PROVA errore: muto, muto si o muto no\n");
        return;
    }
    const MisureVoce m = voce_misure();
    bool qualcuno = false;
    for (int i = 0; i < m.quanti_microfoni; i++) qualcuno |= m.microfoni[i];
    printf("PROVA muto: %s\n", m.muto ? "muto" : qualcuno ? "accesi" : "staccati");
}

void tono(const char* dove) {
    char nome[24];
    if (strcmp(dove, "sinistra") && strcmp(dove, "destra") && strcmp(dove, "entrambe")) {
        printf("PROVA errore: sinistra, destra o entrambe\n");
        return;
    }
    snprintf(nome, sizeof nome, "tono_%s", dove);
    voce_prova_suono(nome);
    printf("PROVA tono: %s, 1000 Hz, 3 s\n", dove);
}

void eco(const char*) {
    musica_ferma(); // falserebbe la misura
    MisuraEco m{};
    if (!voce_prova_eco(m)) {
        printf("PROVA eco: non eseguita (muto, conversazione in corso o scheda senza eco)\n");
        return;
    }
    printf("PROVA eco:");
    for (int i = 0; i < voce_misure().quanti_microfoni; i++) {
        if (std::isnan(m.ritardo_ms[i])) printf(" M%d non sentito", i + 1);
        else printf(" M%d %.1f ms %.1f dB", i + 1, m.ritardo_ms[i], m.attenuazione_db[i]);
    }
    printf("%s\n", m.valida ? "" : " (incompleta)");
}

void clock_microfoni(const char* quale) {
    const bool ridotto = !strcmp(quale, "ridotto");
    if (!ridotto && strcmp(quale, "normale")) {
        printf("PROVA errore: normale o ridotto\n");
        return;
    }
    Config c = con_config([](const Config& x) { return x; });
    c.clock_microfoni_ridotto = ridotto;
    printf("PROVA clock: %s\n", !SCHEDA_ECO ? "non previsto su questa scheda" : config_salva(c) == ESP_OK ? quale : "non salvato");
}

constexpr struct { const char* nome; void (*esegui)(const char* argomento); } COMANDI[] = {
    {"scheda", scheda}, {"pulsante", pulsante}, {"luce", luce}, {"livelli", livelli}, {"muto", muto}, {"tono", tono}, {"eco", eco}, {"clock", clock_microfoni}};
} // namespace

bool montaggio_esegui(const char* riga) {
    const size_t n = strcspn(riga, " ");
    for (const auto& c : COMANDI)
        if (strlen(c.nome) == n && !strncmp(riga, c.nome, n)) {
            printf("\n");
            c.esegui(riga[n] ? riga + n + 1 : "");
            return true;
        }
    return false;
}
