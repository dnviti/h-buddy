#include <cstdlib>
#include <cstring>
#include <ctime>
#include <iterator>

#include "assistente.h"
#if CONFIG_ALTO_BLUETOOTH
#include "bluetooth.h"
#endif
#include "esp_timer.h"
#include "interno.h"
#include "sistema.h"

esp_err_t api_stato(httpd_req_t* r) {
    JsonDocument d;
    const Sessione* s = sessione_di(r);
    const DatiRete rete = rete_dati();
    const DatiAssistente a = assistente_dati();
    const DatiMqtt q = mqtt_dati();
    const MisureVoce v = voce_misure();
    const Misure m = misure();
    const auto [nome, volume] = con_config([](const Config& c) { return std::pair(JsonString(c.nome), c.volume); });

    d["nome"] = nome;
    d["modello"] = SCHEDA_NOME;
    d["versione"] = sistema_versione();
    d["stato"] = stato_nome(stato_attuale());
    d["errore"] = in_recupero() ? "Troppi blocchi di fila: sono attive solo rete, pagina e aggiornamento." : nullptr;
    d["configurazione"] = !accesso_impostato();
    d["csrf"] = s ? s->csrf : csrf_configurazione(); // senza sessione qui si arriva solo in configurazione
    d["acceso_da_s"] = esp_timer_get_time() / 1000000;
    d["ora"] = orologio_pronto() ? time(nullptr) : 0;

    JsonObject o = d["rete"].to<JsonObject>();
    o["collegata"] = rete.collegata;
    o["ssid"] = rete.ssid;
    o["ip"] = rete.ip;
    o["rssi"] = rete.rssi;
    o["mac"] = rete.mac;
    o["nome_host"] = rete.nome_host;
    o["errore"] = rete.errore;

    o = d["assistente"].to<JsonObject>();
    o["collegato"] = a.collegato;
    o["abbinato"] = a.abbinato;
    if (a.ritardo_ms >= 0) o["ritardo_ms"] = a.ritardo_ms;
    else o["ritardo_ms"] = nullptr;
    o["errore"] = a.errore[0] ? a.errore : nullptr;

    o = d["mqtt"].to<JsonObject>();
    o["attivo"] = q.attivo;
    o["collegato"] = q.collegato;
    o["errore"] = q.errore[0] ? q.errore : nullptr;

    o = d["audio"].to<JsonObject>();
    o["volume"] = volume;
    o["muto"] = v.muto;
    o["tempo_reale"] = v.tempo_reale;
    JsonArray microfoni = o["microfoni"].to<JsonArray>();
    JsonArray posizioni = o["posizioni"].to<JsonArray>(), usati = o["usati"].to<JsonArray>();
    for (size_t i = 0; i < v.quanti_microfoni && i < std::size(geometria::MICROFONI_MM); i++) {
        microfoni.add(v.microfoni[i]);
        usati.add(v.usati[i]);
        JsonArray p = posizioni.add<JsonArray>();
        p.add(geometria::MICROFONI_MM[i][0]);
        p.add(geometria::MICROFONI_MM[i][1]);
    }

    const DatiMusica musica = musica_dati();
    o = d["musica"].to<JsonObject>();
    o["stato"] = musica.stato;
    o["titolo"] = musica.titolo;
    o["artista"] = musica.artista;
    o["uscita"] = "casse";
#if CONFIG_ALTO_BLUETOOTH
    const DatiBluetooth b = bluetooth_dati();
    if (b.collegato && con_config([](const Config& c) { return !strcmp(c.uscita_musica, "bluetooth"); })) o["uscita"] = "bluetooth";
    JsonObject t = d["bluetooth"].to<JsonObject>();
    t["disponibile"] = true;
    t["collegato"] = b.collegato;
    t["nome"] = b.nome[0] ? b.nome : nullptr;
    t["errore"] = b.errore[0] ? b.errore : nullptr;
    if (b.ritardo_ms >= 0) t["ritardo_ms"] = b.ritardo_ms;
    else t["ritardo_ms"] = nullptr;
#endif
    o["abbassata"] = musica.abbassata;

    o = d["memoria"].to<JsonObject>();
    o["libera"] = m.libera;
    o["minima"] = m.minima;
    o["blocco"] = m.blocco;
    d["temperatura_c"] = static_cast<int>(m.temperatura_c * 10) / 10.0f;
    for (int i = 0; i < 2; i++) {
        if (m.cpu[i] >= 0) d["cpu"][i] = m.cpu[i];
        else d["cpu"][i] = nullptr;
    }
    d["riavvio"]["motivo"] = riavvio_motivo();
    d["riavvio"]["numero"] = riavvio_numero();
    d["aggiornamento"]["in_prova"] = ota_in_prova();
    d["aggiornamento"]["annullato"] = ota_annullato();
    d["aggiornamento"]["modelli"] = modelli_aggiornabili();
    return rispondi_json(r, d);
}

// Riga di ESP-IDF: «I (12345) modulo: testo». Una riga alla volta, senza tenere tutto in memoria.
static void riga_in_json(void* arg, const char* t, size_t n) {
    auto& uscita = *static_cast<std::pair<ScrittoreAPezzi*, bool>*>(arg);
    JsonDocument d;
    const char* fine = t + n;
    const char* due_punti = static_cast<const char*>(memmem(t, n, ": ", 2));
    if (n > 5 && t[1] == ' ' && t[2] == '(' && due_punti) {
        char* dopo;
        const long ms = strtol(t + 3, &dopo, 10);
        d["s"] = ms / 1000.0;
        d["livello"] = JsonString(t, 1);
        if (dopo + 2 < due_punti) d["modulo"] = JsonString(dopo + 2, due_punti - dopo - 2);
        d["testo"] = JsonString(due_punti + 2, fine - due_punti - 2);
    } else {
        d["s"] = nullptr;
        d["livello"] = "I";
        d["modulo"] = "";
        d["testo"] = JsonString(t, n);
    }
    if (uscita.second) uscita.first->write(',');
    uscita.second = true;
    serializeJson(d, *uscita.first);
}

esp_err_t api_registro(httpd_req_t* r) {
    httpd_resp_set_type(r, "application/json");
    ScrittoreAPezzi s(r);
    std::pair<ScrittoreAPezzi*, bool> uscita{&s, false};
    static constexpr char INIZIO[] = "{\"righe\":[", FINE[] = "]}";
    s.write(reinterpret_cast<const uint8_t*>(INIZIO), sizeof INIZIO - 1);
    registro_leggi(riga_in_json, &uscita);
    s.write(reinterpret_cast<const uint8_t*>(FINE), sizeof FINE - 1);
    return s.chiudi();
}

esp_err_t api_diagnosi(httpd_req_t* r) {
    JsonDocument d;
    diagnosi_in_json(d.to<JsonObject>());
    const DatiAssistente a = assistente_dati();
    d["assistente"]["collegato"] = a.collegato;
    d["assistente"]["abbinato"] = a.abbinato;
    d["assistente"]["errore"] = a.errore;
    const MisureVoce v = voce_misure();
    d["voce"]["scartati"] = v.scartati;
    d["voce"]["muto"] = v.muto;
    d["voce"]["tempo_reale"] = v.tempo_reale;
    d["voce"]["carico"][0] = v.carico[0];
    d["voce"]["carico"][1] = v.carico[1];
    httpd_resp_set_hdr(r, "Content-Disposition", "attachment; filename=\"h-buddy-diagnosi.json\"");
    return rispondi_json(r, d);
}
