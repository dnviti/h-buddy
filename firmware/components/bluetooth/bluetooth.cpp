#include "bluetooth.h"

#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstring>

#include "comune.h"
#include "esp_a2dp_api.h"
#include "esp_a2dp_legacy_api.h"
#include "esp_bt.h"
#include "esp_bt_device.h"
#include "esp_bt_main.h"
#include "esp_gap_bt_api.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "nvs.h"
#include "ricampiona.h"
#include "sistema.h"

static const char* TAG = "bluetooth";

namespace {
constexpr int64_t S = 1000000;
struct Cassa {
    esp_bd_addr_t indirizzo;
    char nome[33];
    int8_t rssi;
};
constexpr size_t MASSIMO = 12;
enum class Lega : uint8_t { No, Prova, Si };
enum class Flusso : uint8_t { Fermo, Chiesto, Attivo, Chiude };

SemaphoreHandle_t s_blocco; // protegge ciò che segue
Cassa s_viste[MASSIMO];
size_t s_quante;
int64_t s_viste_quando;
Cassa s_nostra; // nome vuoto = nessuna
char s_errore[64];

std::atomic<bool> s_cerca{false}, s_da_abbinare{false};
std::atomic<Lega> s_lega{Lega::No};
std::atomic<Flusso> s_flusso{Flusso::Fermo};
std::atomic<int> s_ritardo_ms{-1};
Ricampiona* s_ricampiona;

void errore(const char* t) {
    Blocco b(s_blocco);
    strlcpy(s_errore, t, sizeof s_errore);
}

// ---------------------------------------------------------------- memoria
void salva(const Cassa* c) { // nullptr = dimentica
    nvs_handle_t h;
    if (nvs_open("alto", NVS_READWRITE, &h) != ESP_OK) return;
    if (c) nvs_set_blob(h, "bt_cassa", c, sizeof *c);
    else nvs_erase_key(h, "bt_cassa");
    nvs_commit(h);
    nvs_close(h);
}

void ricorda() {
    nvs_handle_t h;
    if (nvs_open("alto", NVS_READONLY, &h) != ESP_OK) return;
    size_t n = sizeof s_nostra;
    if (nvs_get_blob(h, "bt_cassa", &s_nostra, &n) != ESP_OK || n != sizeof s_nostra) s_nostra = Cassa{};
    s_nostra.nome[sizeof s_nostra.nome - 1] = 0;
    nvs_close(h);
}

// ---------------------------------------------------------------- ricerca e abbinamento
void vista(const esp_bt_gap_cb_param_t::disc_res_param& r) {
    Cassa c{};
    memcpy(c.indirizzo, r.bda, sizeof c.indirizzo);
    uint32_t classe = 0;
    for (int i = 0; i < r.num_prop; i++) {
        const esp_bt_gap_dev_prop_t& p = r.prop[i];
        const auto nome = [&](const void* t, size_t n) {
            n = std::min(n, sizeof c.nome - 1);
            memcpy(c.nome, t, n);
            c.nome[n] = 0;
        };
        if (p.type == ESP_BT_GAP_DEV_PROP_COD) classe = *static_cast<uint32_t*>(p.val);
        else if (p.type == ESP_BT_GAP_DEV_PROP_RSSI) c.rssi = *static_cast<int8_t*>(p.val);
        else if (p.type == ESP_BT_GAP_DEV_PROP_BDNAME) nome(p.val, p.len);
        else if (p.type == ESP_BT_GAP_DEV_PROP_EIR && !c.nome[0]) {
            uint8_t n = 0;
            auto* eir = static_cast<uint8_t*>(p.val);
            const uint8_t* t = esp_bt_gap_resolve_eir_data(eir, ESP_BT_EIR_TYPE_CMPL_LOCAL_NAME, &n);
            if (!t) t = esp_bt_gap_resolve_eir_data(eir, ESP_BT_EIR_TYPE_SHORT_LOCAL_NAME, &n);
            if (t) nome(t, n);
        }
    }
    if (!(esp_bt_gap_get_cod_srvc(classe) & ESP_BT_COD_SRVC_RENDERING) || !c.nome[0]) return; // solo casse e cuffie con un nome
    Blocco b(s_blocco);
    for (size_t i = 0; i < s_quante; i++)
        if (!memcmp(s_viste[i].indirizzo, c.indirizzo, sizeof c.indirizzo)) {
            s_viste[i] = c;
            return;
        }
    if (s_quante < MASSIMO) s_viste[s_quante++] = c;
}

void su_gap(esp_bt_gap_cb_event_t evento, esp_bt_gap_cb_param_t* p) {
    switch (evento) {
    case ESP_BT_GAP_DISC_RES_EVT: vista(p->disc_res); break;
    case ESP_BT_GAP_DISC_STATE_CHANGED_EVT:
        if (p->disc_st_chg.state != ESP_BT_GAP_DISCOVERY_STOPPED) break;
        {
            Blocco b(s_blocco);
            s_viste_quando = esp_timer_get_time();
        }
        s_cerca = false;
        break;
    case ESP_BT_GAP_CFM_REQ_EVT: // si accetta solo la cassa che la persona ha appena scelto
        esp_bt_gap_ssp_confirm_reply(p->cfm_req.bda, s_lega == Lega::Prova && !memcmp(p->cfm_req.bda, s_nostra.indirizzo, ESP_BD_ADDR_LEN));
        break;
    case ESP_BT_GAP_AUTH_CMPL_EVT:
        if (p->auth_cmpl.stat != ESP_BT_STATUS_SUCCESS) errore("La cassa ha rifiutato l'abbinamento.");
        break;
    default: break;
    }
}

// ---------------------------------------------------------------- musica
int32_t dammi_musica(uint8_t* dove, int32_t byte) {
    if (!dove || byte <= 0) return 0;
    static int16_t ingresso[2 * 288];
    auto* uscita = reinterpret_cast<int16_t*>(dove);
    for (size_t mancano = byte / 4; mancano;) {
        const size_t n = std::min<size_t>(mancano, 256);
        const size_t servono = s_ricampiona->servono(n);
        const size_t avuti = voce_musica_preleva(ingresso, servono);
        memset(ingresso + 2 * avuti, 0, (servono - avuti) * 4);
        s_ricampiona->produci(ingresso, uscita, n);
        uscita += 2 * n;
        mancano -= n;
    }
    return byte;
}

void su_a2dp(esp_a2d_cb_event_t evento, esp_a2d_cb_param_t* p) {
    switch (evento) {
    case ESP_A2D_CONNECTION_STATE_EVT:
        if (p->conn_stat.state == ESP_A2D_CONNECTION_STATE_CONNECTED) {
            s_lega = Lega::Si;
            errore("");
            if (s_da_abbinare.exchange(false)) salva(&s_nostra);
            ESP_LOGI(TAG, "collegato a «%s»", s_nostra.nome);
        } else if (p->conn_stat.state == ESP_A2D_CONNECTION_STATE_DISCONNECTED) {
            if (s_lega == Lega::Prova) errore("La cassa non risponde: accendila e tienila vicina.");
            s_lega = Lega::No;
            s_flusso = Flusso::Fermo;
            s_ritardo_ms = -1;
        }
        break;
    case ESP_A2D_AUDIO_STATE_EVT:
        if (p->audio_stat.state == ESP_A2D_AUDIO_STATE_STARTED) s_flusso = Flusso::Attivo;
        else if (s_flusso != Flusso::Chiesto) s_flusso = Flusso::Fermo;
        break;
    case ESP_A2D_MEDIA_CTRL_ACK_EVT:
        if (p->media_ctrl_stat.status != ESP_A2D_MEDIA_CTRL_ACK_SUCCESS) s_flusso = Flusso::Fermo; // riprova «ciclo»
        else if (p->media_ctrl_stat.cmd == ESP_A2D_MEDIA_CTRL_CHECK_SRC_RDY) esp_a2d_media_ctrl(ESP_A2D_MEDIA_CTRL_START);
        else if (p->media_ctrl_stat.cmd == ESP_A2D_MEDIA_CTRL_SUSPEND) s_flusso = Flusso::Fermo;
        break;
    case ESP_A2D_REPORT_SNK_DELAY_VALUE_EVT: s_ritardo_ms = p->a2d_report_delay_value_stat.delay_value / 10; break;
    default: break;
    }
}

void collega() {
    errore("");
    s_lega = Lega::Prova;
    if (esp_a2d_source_connect(s_nostra.indirizzo) != ESP_OK) s_lega = Lega::No;
}

// Ogni mezzo secondo: collega quando serve, apre il flusso solo con la musica, lascia libera la radio altrimenti.
void ciclo(void*) {
    static int64_t prossimo = 0, usata = 0;
    static int falliti = 0;
    const int64_t adesso = esp_timer_get_time();
    const bool voluto = con_config([](const Config& c) { return !strcmp(c.uscita_musica, "bluetooth"); });
    const MisureMusica m = voce_musica_misure();
    const bool suona = m.attiva && !m.in_pausa;
    if (suona) usata = adesso;

    if (s_lega == Lega::Si) {
        falliti = 0;
        voce_musica_uscita(voluto);
        if (voluto && suona && s_flusso == Flusso::Fermo) {
            s_flusso = Flusso::Chiesto;
            s_ricampiona->azzera();
            esp_a2d_media_ctrl(ESP_A2D_MEDIA_CTRL_CHECK_SRC_RDY);
        } else if (s_flusso == Flusso::Attivo && (!voluto || adesso - usata > 15 * S)) {
            s_flusso = Flusso::Chiude;
            esp_a2d_media_ctrl(ESP_A2D_MEDIA_CTRL_SUSPEND);
        }
        return;
    }
    voce_musica_uscita(false); // cassa spenta o lontana: la musica torna subito su quelle dell'altoparlante
    if (s_lega != Lega::No || s_cerca || !voluto || !suona || adesso < prossimo) return;
    bool abbinata;
    {
        Blocco b(s_blocco);
        abbinata = s_nostra.nome[0] != 0;
    }
    if (!abbinata) return;
    prossimo = adesso + std::min(10 << std::min(falliti++, 5), 300) * S;
    collega();
}
} // namespace

esp_err_t bluetooth_avvia() {
    s_blocco = xSemaphoreCreateMutex();
    s_ricampiona = new (std::nothrow) Ricampiona;
    if (!s_blocco || !s_ricampiona) return ESP_ERR_NO_MEM;
    ricorda();
    esp_bt_controller_config_t c = BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    esp_err_t e = esp_bt_controller_init(&c);
    if (e == ESP_OK) e = esp_bt_controller_enable(ESP_BT_MODE_CLASSIC_BT);
    esp_bluedroid_config_t b = BT_BLUEDROID_INIT_CONFIG_DEFAULT();
    if (e == ESP_OK) e = esp_bluedroid_init_with_cfg(&b);
    if (e == ESP_OK) e = esp_bluedroid_enable();
    if (e == ESP_OK) e = esp_bt_gap_register_callback(su_gap);
    if (e == ESP_OK) e = esp_a2d_register_callback(su_a2dp);
    if (e == ESP_OK) e = esp_a2d_source_init();
    if (e == ESP_OK) e = esp_a2d_source_register_data_callback(dammi_musica);
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "non avviato: %s", esp_err_to_name(e));
        return e;
    }
    esp_bt_io_cap_t capacita = ESP_BT_IO_CAP_NONE;
    esp_bt_gap_set_security_param(ESP_BT_SP_IOCAP_MODE, &capacita, sizeof capacita);
    // Nessuno può trovarci né collegarsi: siamo noi a chiamare la cassa.
    esp_bt_gap_set_scan_mode(ESP_BT_NON_CONNECTABLE, ESP_BT_NON_DISCOVERABLE);
    static esp_timer_handle_t ritmo;
    esp_timer_create_args_t t{};
    t.name = "bluetooth";
    t.callback = ciclo;
    e = esp_timer_create(&t, &ritmo);
    return e == ESP_OK ? esp_timer_start_periodic(ritmo, S / 2) : e;
}

DatiBluetooth bluetooth_dati() {
    DatiBluetooth d{};
    d.ritardo_ms = -1;
    if (!s_blocco) return d;
    d.collegato = s_lega == Lega::Si;
    d.ritardo_ms = s_ritardo_ms;
    Blocco b(s_blocco);
    if (!s_da_abbinare) strcpy(d.nome, s_nostra.nome);
    strcpy(d.errore, s_errore);
    return d;
}

void bluetooth_cerca(JsonObject uscita) {
    JsonArray elenco = uscita["dispositivi"].to<JsonArray>();
    if (!s_blocco) {
        uscita["in_corso"] = false;
        return;
    }
    Blocco b(s_blocco);
    if (!s_cerca && s_lega != Lega::Prova && (!s_viste_quando || esp_timer_get_time() - s_viste_quando > 30 * S)) {
        s_quante = 0;
        s_cerca = esp_bt_gap_start_discovery(ESP_BT_INQ_MODE_GENERAL_INQUIRY, 8, 0) == ESP_OK; // circa 10 secondi
    }
    uscita["in_corso"] = s_cerca.load();
    for (size_t i = 0; i < s_quante; i++) {
        const uint8_t* a = s_viste[i].indirizzo;
        char id[18];
        snprintf(id, sizeof id, "%02x:%02x:%02x:%02x:%02x:%02x", a[0], a[1], a[2], a[3], a[4], a[5]);
        JsonObject o = elenco.add<JsonObject>();
        o["id"] = id;
        o["nome"] = s_viste[i].nome;
        o["rssi"] = s_viste[i].rssi;
    }
}

bool bluetooth_abbina(const char* id) {
    unsigned a[6];
    if (!s_blocco || s_lega != Lega::No || sscanf(id, "%x:%x:%x:%x:%x:%x", &a[0], &a[1], &a[2], &a[3], &a[4], &a[5]) != 6) return false;
    {
        Blocco b(s_blocco);
        const Cassa* scelta = nullptr;
        for (size_t i = 0; i < s_quante; i++)
            if (std::equal(a, a + 6, s_viste[i].indirizzo)) scelta = &s_viste[i];
        if (!scelta) return false;
        s_nostra = *scelta;
    }
    if (s_cerca) esp_bt_gap_cancel_discovery();
    s_da_abbinare = true;
    collega();
    return true;
}

void bluetooth_dimentica() {
    if (!s_blocco) return;
    Config c = con_config([](const Config& x) { return x; });
    strcpy(c.uscita_musica, "casse");
    config_salva(c);
    esp_bd_addr_t indirizzo;
    {
        Blocco b(s_blocco);
        memcpy(indirizzo, s_nostra.indirizzo, sizeof indirizzo);
        s_nostra = Cassa{};
        s_errore[0] = 0;
    }
    if (s_lega != Lega::No) esp_a2d_source_disconnect(indirizzo);
    esp_bt_gap_remove_bond_device(indirizzo);
    salva(nullptr);
}
