#!/usr/bin/env python3
import json
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registre_simulation.json")
app = FastAPI(title="Registre Simulation API")


class Dossier(BaseModel):
    num: str
    date: str
    suivi: list[dict] = []
    champs: dict = {}
    recit: str = ""
    pv: str = ""


def lire_registre() -> list[dict]:
    try:
        with open(FICHIER, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def ecrire_registre(data: list[dict]) -> None:
    with open(FICHIER, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


@app.get("/dossiers")
def lister_dossiers():
    return lire_registre()


@app.post("/dossiers")
def enregistrer_dossier(dossier: Dossier):
    registre = lire_registre()
    data = dossier.model_dump()
    for i, d in enumerate(registre):
        if d.get("num") == data["num"]:
            registre[i] = data
            break
    else:
        registre.append(data)
    ecrire_registre(registre)
    return {"ok": True, "num": data["num"]}


@app.delete("/dossiers/{num}")
def supprimer_dossier(num: str):
    registre = lire_registre()
    nouveau = [d for d in registre if d.get("num") != num]
    if len(nouveau) == len(registre):
        raise HTTPException(status_code=404, detail="Dossier introuvable")
    ecrire_registre(nouveau)
    return {"ok": True, "num": num}
