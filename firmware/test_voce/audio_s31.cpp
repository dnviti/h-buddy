// Il vero esp_audio_pdm.cpp su una scheda finta. Controlla due cose che sulla scheda non si vedono subito:
//  - i fili dei microfoni restano sempre tenuti a massa dalla resistenza interna, e da spenti il clock è fermo e basso;
//  - spegnendo e riaccendendo i microfoni mentre le casse suonano, i numeri dei blocchi restano quelli giusti per l'eco.
#include "../components/voce/src/esp_audio_pdm.cpp"
#include <utility>

#include "prova.h"

namespace {

enum class Pilota : uint8_t { Nessuno, Programma, Controllore };
struct Piedino {
    gpio_pull_mode_t resistenza = GPIO_FLOATING;
    Pilota pilota = Pilota::Nessuno;
    uint32_t livello = 1;
};
constinit Piedino g_piedini[64]; // pronti prima dei costruttori, come i registri veri

} // namespace

struct Canale {
    bool ascolta, acceso = false;
    i2s_event_callbacks_t avvisi{};
    void* noi = nullptr;
    int64_t partito = 0, blocchi = 0;
};

namespace {

int64_t g_ora = 1'000'000, g_flash_fino = 0; // microsecondi; fino a g_flash_fino gli avvisi aspettano
Canale* g_casse = nullptr;
Canale* g_microfoni = nullptr;
int g_compito;
uint32_t g_notifiche = 0;
bool g_reconfig_fallisce = false, g_enable_fallisce = false;

void avvisa(Canale& c) {
    i2s_event_data_t d;
    const auto f = c.ascolta ? c.avvisi.on_recv : c.avvisi.on_sent;
    if (f != nullptr) f(&c, &d, c.noi);
}

// Fa passare il tempo fino al prossimo avviso; quelli coperti dalla flash diventano uno solo.
void prossimo_avviso() {
    int64_t quando = INT64_MAX;
    for (Canale* c : {g_casse, g_microfoni})
        if (c != nullptr && c->acceso) quando = std::min(quando, c->partito + (c->blocchi + 1) * 10'000);
    if (quando == INT64_MAX) return;
    g_ora = std::max({g_ora, quando, g_flash_fino}) + 5;
    for (Canale* c : {g_casse, g_microfoni}) {
        if (c == nullptr || !c->acceso) continue;
        const int64_t finiti = (g_ora - c->partito) / 10'000;
        if (finiti == c->blocchi) continue;
        c->blocchi = finiti;
        avvisa(*c);
    }
}

void tocca(gpio_num_t p, bool uscita) {
    if (p < 0) return;
    g_piedini[p].resistenza = GPIO_FLOATING;
    if (uscita) g_piedini[p].pilota = Pilota::Controllore;
}

} // namespace

UBaseType_t uxTaskPriorityGet(TaskHandle_t) { return 11; }
void vTaskPrioritySet(TaskHandle_t, UBaseType_t) {}
TaskHandle_t xTaskGetCurrentTaskHandle() { return &g_compito; }
void vTaskNotifyGiveFromISR(TaskHandle_t, BaseType_t*) { ++g_notifiche; }
uint32_t ulTaskNotifyTake(BaseType_t, uint32_t attesa) {
    if (attesa > 0 && g_notifiche == 0) prossimo_avviso();
    return std::exchange(g_notifiche, 0);
}
void vTaskDelay(uint32_t ms) { g_ora += ms * 1000; }
int64_t esp_timer_get_time() { return g_ora; }

esp_err_t gpio_set_pull_mode(gpio_num_t p, gpio_pull_mode_t m) {
    g_piedini[p].resistenza = m;
    return ESP_OK;
}
esp_err_t gpio_set_level(gpio_num_t p, uint32_t l) {
    g_piedini[p].livello = l;
    return ESP_OK;
}
esp_err_t gpio_set_direction(gpio_num_t, gpio_mode_t) { return ESP_OK; }
void esp_rom_gpio_connect_out_signal(uint32_t p, uint32_t segnale, bool, bool) {
    g_piedini[p].pilota = segnale == SIG_GPIO_OUT_IDX ? Pilota::Programma : Pilota::Controllore;
}

esp_err_t i2s_new_channel(const i2s_chan_config_t*, i2s_chan_handle_t* suona, i2s_chan_handle_t* ascolta) {
    if (suona != nullptr) *suona = g_casse = new Canale{false};
    if (ascolta != nullptr) *ascolta = g_microfoni = new Canale{true};
    return ESP_OK;
}
esp_err_t i2s_del_channel(i2s_chan_handle_t c) {
    if (c->ascolta) tocca(piedini::MIC_SD_A, false), tocca(piedini::MIC_SD_B, false);
    (c->ascolta ? g_microfoni : g_casse) = nullptr;
    delete c;
    return ESP_OK;
}
esp_err_t i2s_channel_reconfig_pdm_rx_gpio(i2s_chan_handle_t, const i2s_pdm_rx_gpio_config_t* g) {
    tocca(g->clk, true);
    for (const gpio_num_t d : g->dins) tocca(d, false);
    return g_reconfig_fallisce ? ESP_FAIL : ESP_OK;
}
esp_err_t i2s_channel_init_pdm_rx_mode(i2s_chan_handle_t c, const i2s_pdm_rx_config_t* m) { return i2s_channel_reconfig_pdm_rx_gpio(c, &m->gpio_cfg); }
esp_err_t i2s_channel_init_std_mode(i2s_chan_handle_t, const i2s_std_config_t*) { return ESP_OK; }
esp_err_t i2s_channel_register_event_callback(i2s_chan_handle_t c, const i2s_event_callbacks_t* a, void* noi) {
    c->avvisi = *a;
    c->noi = noi;
    return ESP_OK;
}
esp_err_t i2s_channel_enable(i2s_chan_handle_t c) {
    if (c->acceso || (c->ascolta && g_enable_fallisce)) return ESP_FAIL;
    c->acceso = true;
    c->partito = g_ora;
    c->blocchi = 0;
    return ESP_OK;
}
esp_err_t i2s_channel_disable(i2s_chan_handle_t c) { return std::exchange(c->acceso, false) ? ESP_OK : ESP_FAIL; }
esp_err_t i2s_channel_read(i2s_chan_handle_t c, void*, size_t n, size_t* letti, uint32_t) {
    if (!c->acceso) return ESP_FAIL;
    const int64_t prima = c->blocchi;
    while (c->blocchi == prima) prossimo_avviso();
    *letti = n;
    return ESP_OK;
}
esp_err_t i2s_channel_write(i2s_chan_handle_t, const void*, size_t n, size_t* scritti, uint32_t) {
    *scritti = n;
    return ESP_OK;
}

namespace {

using voce::Audio;

void fili(const char* quando) {
    for (const int p : {44, 42}) VERO(g_piedini[p].resistenza == GPIO_PULLDOWN_ONLY, "GPIO%d senza resistenza verso massa: %s", p, quando);
}
void clock_fermo(const char* quando) {
    const Piedino& c = g_piedini[piedini::PDM_CLK];
    VERO(c.pilota == Pilota::Programma && c.livello == 0 && (g_microfoni == nullptr || !g_microfoni->acceso), "clock non fermo: %s", quando);
}
// Legge un po' e confronta il numero dato dal firmware con quello vero, che la scheda finta conosce.
void in_passo(Audio& a, const char* quando) {
    std::array<int32_t, voce::kMicrofoni * voce::kBloccoMicrofoni> x;
    const int64_t scarto = (g_microfoni->partito - g_casse->partito) % 10'000;
    VERO(scarto < 100, "partiti %lld us dopo l'inizio del blocco: %s", (long long)scarto, quando);
    for (int i = 0; i < 40; ++i) {
        const bool buono = a.leggi(x.data());
        VERO(buono == (i >= 10), "i primi 100 ms si scartano: %s", quando);
        const int64_t vero = (g_microfoni->partito - g_casse->partito) / 10'000 + g_microfoni->blocchi - 1;
        VERO(a.ascoltato() == vero, "blocco %u invece di %lld: %s", a.ascoltato(), (long long)vero, quando);
    }
}

} // namespace

int main() {
    VERO(piedini::MIC_SD_A == 44 && piedini::MIC_SD_B == 42);
    fili("prima di avviare la voce");
    for (const bool ridotto : {false, true}) {
        Audio a;
        a.clock_ridotto(ridotto);
        VERO(a.apri() == ESP_OK);
        fili("audio aperto, microfoni spenti");
        clock_fermo("acceso con il muto salvato");
        for (int giro = 0; giro < 50; ++giro) {
            for (int i = 0; i < giro % 7; ++i) prossimo_avviso();
            g_ora += giro * 137 % 9'000; // il comando arriva in un punto qualsiasi del blocco
            if (giro % 5 == 0) g_flash_fino = g_ora + 35'000;
            a.microfoni(true);
            VERO(a.microfoni_accesi());
            VERO(g_piedini[piedini::PDM_CLK].pilota == Pilota::Controllore);
            fili("microfoni accesi");
            in_passo(a, "appena accesi");
            g_flash_fino = g_ora + 47'000; // più blocchi, un avviso solo
            std::array<int32_t, voce::kMicrofoni * voce::kBloccoMicrofoni> x;
            for (int i = 0; i < 20; ++i) a.leggi(x.data());
            const int64_t vero = (g_microfoni->partito - g_casse->partito) / 10'000 + g_microfoni->blocchi - 1;
            VERO(a.ascoltato() == vero, "dopo una scrittura in flash: %u invece di %lld", a.ascoltato(), (long long)vero);
            a.microfoni(false);
            VERO(!a.microfoni_accesi() && !a.leggi(x.data()));
            fili("muto");
            clock_fermo("muto");
        }
        for (bool* guasto : {&g_reconfig_fallisce, &g_enable_fallisce}) {
            *guasto = true;
            a.microfoni(true);
            VERO(!a.microfoni_accesi());
            fili("accensione non riuscita");
            clock_fermo("accensione non riuscita");
            *guasto = false;
        }
        a.microfoni(true);
        a.chiudi();
        fili("audio chiuso");
        clock_fermo("audio chiuso");
    }
    return riuscito();
}
