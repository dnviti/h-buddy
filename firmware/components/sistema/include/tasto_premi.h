#pragma once

#include "comune.h"

enum class OrigineTasto : uint8_t { Tasto, Web, Ha, Mqtt };
// Pressione breve, uguale per il tasto vero e per quelli virtuali: che cosa fare lo decide voce_tasto().
// Le origini virtuali valgono una volta ogni 500 ms; per loro luce e suono di inizio ascolto non si possono spegnere.
EsitoTasto tasto_premi(OrigineTasto origine);
const char* esito_nome(EsitoTasto e); // "ascolta", "senza_microfoni"…
