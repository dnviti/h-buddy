#pragma once
// DNS del portale: risponde a ogni nome con l'indirizzo della scheda, così il telefono apre la pagina da solo.
void portale_dns_avvia();
void portale_dns_ferma();
// Ricerca delle reti in corso: finché dura non si tenta il collegamento.
bool reti_ricerca_in_corso();
void reti_ricerca_finita();
