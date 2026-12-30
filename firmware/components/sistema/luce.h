#pragma once
void luce_ascolto_da_lontano(); // il prossimo ascolto si vede anche con la luce spenta o di notte
// Mentre il tasto è premuto: lasciandolo adesso cambia il muto; oppure secondi al ripristino, 0 = nessuno in vista.
void luce_tasto_tenuto(bool muto_pronto, int secondi_ripristino);
void luce_rifiuto_muto(); // chiesto l'ascolto da muto: lampeggio rosso
