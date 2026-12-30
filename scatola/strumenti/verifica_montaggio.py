#!/usr/bin/env python3
"""Simula il montaggio passo per passo sulle forme vere: urti lungo la strada, chiavi che arrivano alle viti, ordini alternativi. Uso: python3 verifica_montaggio.py"""
import json
import sys

sys.dont_write_bytecode = True
from comuni import PEZZI, cartella_provvisoria, esporta_insieme, in_blender  # noqa: E402

if __name__ == "__main__":
    with cartella_provvisoria() as t:
        print("\n".join(in_blender("montaggio_mesh.py", esporta_insieme(t, "0.05"), json.dumps([v[0] for v in PEZZI.values()]))))
