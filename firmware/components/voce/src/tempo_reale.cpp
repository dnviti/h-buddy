#include "tempo_reale.h"

#include <algorithm>

namespace voce {

Ritmo TempoReale::aggiorna(const Finestra& f) {
    Ritmo ora = Ritmo::Bene;
    if (f.persi > 0 || f.buchi > 0 || f.riserva < 0.1f) ora = Ritmo::NonRegge;
    else if (std::max(f.core[0], f.core[1]) >= kLimite || f.riserva < 0.4f) ora = Ritmo::AlLimite;
    peggio_ = ora > ritmo_ ? uint8_t(peggio_ + 1) : 0;
    meglio_ = ora < ritmo_ ? uint8_t(meglio_ + 1) : 0;
    if (peggio_ >= 2 || meglio_ >= 6) {
        ritmo_ = ora;
        peggio_ = meglio_ = 0;
    }
    return ritmo_;
}

} // namespace voce
