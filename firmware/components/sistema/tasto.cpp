#include <cstring>

#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "luce.h"
#include "sistema.h"
#include "tasto_logica.h"
#include "tasto_premi.h"
#include "tocco.h"

static const char* TAG = "tasto";

namespace {
using Azione = TastoLogica::Azione;
TastoLogica s_tasto;

void breve() {
    char azione[8];
    con_config([&](const Config& c) { return strlcpy(azione, c.tasto_corto, sizeof azione); });
    ESP_LOGI(TAG, "azione: %s", azione);
    if (!strcmp(azione, "parla")) tasto_premi(OrigineTasto::Tasto);
    else if (!strcmp(azione, "ferma")) voce_ferma();
}

void ripristina() {
    ESP_LOGW(TAG, "ripristino di fabbrica");
    config_cancella();
    riavvia_tra(300, "ripristino");
}
} // namespace

void tasto_avvia() {
    gpio_config_t c{};
    c.pin_bit_mask = 1ULL << piedini::TASTO;
    c.mode = GPIO_MODE_INPUT;
    c.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&c);
    tocco_avvia();
}

void tasto_ciclo() {
    const bool filo = gpio_get_level(static_cast<gpio_num_t>(piedini::TASTO)) == 0;
    const bool permesso = con_config([](const Config& c) { return c.tasto_ripristino; });
    const Azione a = s_tasto.passo(esp_timer_get_time(), filo, tocco_premuto(), permesso);
    luce_tasto_tenuto(s_tasto.muto_pronto(permesso), s_tasto.avviso_s(permesso));
    switch (a) {
    case Azione::Niente: break;
    case Azione::Breve: breve(); break;
    case Azione::Muto: muto_imposta(!voce_misure().muto, "tasto"); break;
    case Azione::Ripristino: ripristina(); break;
    }
}
