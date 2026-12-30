#include "parola.h"

#include <algorithm>
#include <cstring>

#include "tensorflow/lite/micro/schema/schema_generated.h"

namespace voce {
namespace {

constexpr uint8_t kRigheDiAttesa = 100;  // come nell'uso previsto dagli autori: circa 1 s
constexpr int kVariabili = 20;

bool registra(Modello::Operazioni& o) {
  return o.AddCallOnce() == kTfLiteOk && o.AddVarHandle() == kTfLiteOk && o.AddReshape() == kTfLiteOk &&
         o.AddReadVariable() == kTfLiteOk && o.AddStridedSlice() == kTfLiteOk && o.AddConcatenation() == kTfLiteOk &&
         o.AddAssignVariable() == kTfLiteOk && o.AddConv2D() == kTfLiteOk && o.AddMul() == kTfLiteOk &&
         o.AddAdd() == kTfLiteOk && o.AddMean() == kTfLiteOk && o.AddFullyConnected() == kTfLiteOk &&
         o.AddLogistic() == kTfLiteOk && o.AddQuantize() == kTfLiteOk && o.AddDepthwiseConv2D() == kTfLiteOk &&
         o.AddAveragePool2D() == kTfLiteOk && o.AddMaxPool2D() == kTfLiteOk && o.AddPad() == kTfLiteOk &&
         o.AddPack() == kTfLiteOk && o.AddSplitV() == kTfLiteOk;
}

}  // namespace

bool Modello::apri(const DatiModello& dati, const Operazioni& operazioni, tflite::MicroAllocator* memoria) {
  chiudi();
  const tflite::Model* m = tflite::GetModel(dati.dati);
  if (m->version() != TFLITE_SCHEMA_VERSION) return false;
  auto* variabili = tflite::MicroResourceVariables::Create(memoria, kVariabili);
  if (variabili == nullptr) return false;
  interprete_.emplace(m, operazioni, memoria, variabili);
  if (interprete_->AllocateTensors() != kTfLiteOk) {
    chiudi();
    return false;
  }
  const TfLiteTensor* e = interprete_->input(0);
  const TfLiteTensor* u = interprete_->output(0);
  if (e->type != kTfLiteInt8 || e->dims->size != 3 || e->dims->data[2] != int(kBande) || e->dims->data[1] < 1 ||
      e->dims->data[1] > int(kPassoMassimo) ||
      u->type != kTfLiteUInt8 || u->bytes != 1) {
    chiudi();
    return false;
  }
  passo_ = static_cast<uint8_t>(e->dims->data[1]);
  lunghezza_ = std::clamp<uint8_t>(dati.finestra, 1, kFinestraMassima);
  guasto_ = false;
  azzera();
  return true;
}

void Modello::chiudi() { interprete_.reset(); }

void Modello::azzera() {
  finestra_.fill(0);
  posizione_ = 0;
  righe_ = 0;
}

uint32_t Modello::somma() const {
  uint32_t s = 0;
  for (size_t i = 0; i < lunghezza_; ++i) s += finestra_[i];
  return s;
}

bool Modello::elabora(const int8_t riga[kBande]) {
  if (!interprete_) return false;
  // Le righe si raccolgono fuori dal modello: il suo ingresso sta nella memoria di lavoro
  // in comune, che l'altro modello sovrascrive.
  std::memcpy(&ingresso_[righe_ * kBande], riga, kBande);
  if (++righe_ < passo_) return false;
  righe_ = 0;
  std::memcpy(interprete_->input(0)->data.int8, ingresso_.data(), size_t(passo_) * kBande);
  if (interprete_->Invoke() != kTfLiteOk) {
    guasto_ = true;
    return false;
  }
  posizione_ = static_cast<uint8_t>((posizione_ + 1) % lunghezza_);
  finestra_[posizione_] = interprete_->output(0)->data.uint8[0];
  return true;
}

bool Parola::apri(const DatiModello& parola, const DatiModello* voce, uint8_t* blocco, size_t dimensione) {
  chiudi();
  if (!pronte_) pronte_ = registra(operazioni_);
  if (!pronte_ || !caratteristiche_.apri()) return false;
  // Un solo gestore per i due modelli: condividono la parte di memoria usata solo durante il calcolo.
  auto* memoria = tflite::MicroAllocator::Create(blocco, dimensione);
  if (memoria == nullptr) return false;
  con_voce_ = voce != nullptr;
  aperta_ = parola_.apri(parola, operazioni_, memoria) && (!con_voce_ || voce_.apri(*voce, operazioni_, memoria));
  if (!aperta_) {
    chiudi();
    return false;
  }
  usata_ = memoria->used_bytes();
  soglia_ = parola.soglia;
  soglia_voce_ = con_voce_ ? voce->soglia : 0;
  azzera();
  return true;
}

void Parola::chiudi() {
  parola_.chiudi();
  voce_.chiudi();
  aperta_ = false;
}

void Parola::azzera() {
  caratteristiche_.azzera();
  parola_.azzera();
  voce_.azzera();
  attesa_ = kRigheDiAttesa;
}

Punteggio Parola::elabora(const int16_t pcm[kPasso]) {
  Punteggio p;
  int8_t riga[kBande];
  if (!aperta_ || !caratteristiche_.elabora(pcm, riga)) return p;
  p.calcolato = parola_.elabora(riga);
  if (con_voce_) voce_.elabora(riga);
  if (parola_.guasto() || voce_.guasto()) {
    chiudi();
    return p;
  }
  p.parola = parola_.media();
  p.voce = con_voce_ ? voce_.media() : 255;
  if (attesa_ > 0) {
    if (parola_.ultima() < soglia_) --attesa_;
  } else if (p.calcolato) {
    p.scatta = parola_.sopra(soglia_) && (!con_voce_ || voce_.sopra(soglia_voce_));
  }
  return p;
}

uint8_t soglia_da_sensibilita(uint8_t consigliata, uint8_t sensibilita) {
  const int s = std::min<int>(sensibilita, 100);
  // 0 = 254 (quasi mai), 50 = consigliata, 100 = metà della consigliata.
  if (s <= 50) return static_cast<uint8_t>(254 - (254 - consigliata) * s / 50);
  return static_cast<uint8_t>(consigliata - consigliata * (s - 50) / 100);
}

}  // namespace voce
