#!/usr/bin/env python3
"""
Simulateur d'accueil en brigade - USAGE PEDAGOGIQUE UNIQUEMENT
Les dossiers sont synchronises via l'API et enregistres localement dans
registre_simulation.json (a cote du script).
Ne saisir que des donnees FICTIVES.
"""
import json
import os
import random
import tkinter as tk
import urllib.error
import urllib.request
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

API_URL = "http://127.0.0.1:8000"  # remplace par l'IP de la machine serveur pour l'autre appareil

MOTIFS = {
    "Dépôt de plainte": "Rappel : un OPJ/APJ est tenu de recevoir la plainte d'une victime, "
                        "même si les faits ne relèvent pas de sa circonscription (art. 15-3 CPP). "
                        "Un récépissé est remis au plaignant.",
    "Main courante": "Simple déclaration consignée : aucune enquête n'est ouverte "
                     "et le procureur n'est pas saisi automatiquement.",
    "Déclaration de perte / vol de document": "Vérifier si perte ou vol : "
                                              "le vol relève d'une plainte, la perte d'une déclaration.",
    "Renseignement / orientation": "Écouter, renseigner, orienter vers le bon service "
                                   "(mairie, préfecture, avocat, association d'aide aux victimes...).",
    "Signalement / information": "Recueillir l'information et déterminer si elle doit être transmise "
                                 "(parquet, autre service).",
}
INFRACTIONS = ["Vol simple", "Cambriolage", "Violences", "Escroquerie / arnaque en ligne",
               "Dégradations", "Menaces", "Accident de la route", "Autre"]
CIVILITES = ["Madame", "Monsieur"]
PIECES = ["Carte nationale d'identité", "Passeport", "Titre de séjour", "Permis de conduire", "Aucune présentée"]
QUALITES = ["Victime", "Témoin", "Mis en cause", "Simple demandeur de renseignement"]
STATUTS = ["Reçu / enregistré", "En cours de traitement", "Enquête en cours", "Transmis au parquet",
           "En attente d'éléments (plaignant)", "Classé sans suite", "Clôturé"]
ACTIONS = ["Contact avec le plaignant", "Audition", "Constatations / relevés", "Réquisition",
           "Transmission au parquet", "Orientation vers un partenaire", "Décision du parquet",
           "Classement", "Autre"]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulateur d'accueil - Brigade (usage pédagogique)")
        self.geometry("820x680")
        self.v = {}  # variables tkinter
        self.num = ""
        self.fichier = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registre_simulation.json")
        self.registre = self.charger()
        self.suivi = []          # journal de suivi du dossier en cours
        self.ouverture = ""      # date de création du dossier
        self.chargement = False  # évite les sauvegardes pendant un chargement

        tk.Label(self, text="⚠ SIMULATION PÉDAGOGIQUE - données fictives uniquement",
                 bg="#1b2a49", fg="white", font=("Arial", 11, "bold"), pady=6).pack(fill="x")

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabs = [self.tab_accueil(), self.tab_identite(), self.tab_faits(), self.tab_suivi(),
                     self.tab_recap(), self.tab_recherche()]
        for t, nom in zip(self.tabs, ["1. Accueil", "2. Identité", "3. Faits", "4. Suivi",
                                      "5. Procès-verbal", "6. Recherche"]):
            self.nb.add(t, text=nom)
        self.nb.bind("<<NotebookTabChanged>>", self.changement_onglet)

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(bar, text="◀ Précédent", command=lambda: self.go(-1)).pack(side="left")
        ttk.Button(bar, text="Nouvelle personne", command=self.reset).pack(side="left", padx=8)
        ttk.Button(bar, text="Suivant ▶", command=lambda: self.go(1)).pack(side="right")

    # ---------- utilitaires ----------
    def var(self, key, default=""):
        self.v[key] = tk.StringVar(value=default)
        return self.v[key]

    def champ(self, parent, label, key, row, width=40, values=None):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="e", padx=6, pady=4)
        if values:
            w = ttk.Combobox(parent, textvariable=self.var(key), values=values, width=width - 3, state="readonly")
        else:
            w = ttk.Entry(parent, textvariable=self.var(key), width=width)
        w.grid(row=row, column=1, sticky="w", pady=4)
        return w

    def go(self, d):
        i = self.nb.index(self.nb.select()) + d
        if d > 0 and not self.valider(self.nb.index(self.nb.select())):
            return
        if 0 <= i < len(self.tabs):
            self.nb.select(i)
            if i == 4:
                self.generer()

    def valider(self, i):
        obligatoires = {0: ["motif", "qualite"],
                        1: ["civilite", "nom", "prenom", "naissance", "lieu_naissance", "adresse", "tel"],
                        2: ["date_faits", "lieu_faits", "recit"]}
        for k in obligatoires.get(i, []):
            val = self.v[k].get() if k != "recit" else self.recit.get("1.0", "end").strip()
            if not val.strip():
                messagebox.showwarning("Champ obligatoire", f"Merci de renseigner : {k.replace('_', ' ')}")
                return False
        if i == 1:
            try:
                datetime.strptime(self.v["naissance"].get(), "%d/%m/%Y")
            except ValueError:
                messagebox.showwarning("Format", "Date de naissance au format JJ/MM/AAAA")
                return False
        return True

    # ---------- onglets ----------
    def tab_accueil(self):
        f = ttk.Frame(self.nb, padding=12)
        self.champ(f, "Motif de la venue :", "motif", 0, 45, list(MOTIFS))
        self.champ(f, "Qualité de la personne :", "qualite", 1, 45, QUALITES)
        self.info = tk.Label(f, text="", wraplength=700, justify="left", bg="#eef3fb", padx=10, pady=10)
        self.info.grid(row=2, column=0, columnspan=2, sticky="we", pady=14)
        self.v["motif"].trace_add("write", lambda *_: self.info.config(text=MOTIFS.get(self.v["motif"].get(), "")))
        ttk.Label(f, text="Points d'attention à l'accueil :", font=("Arial", 10, "bold")).grid(row=3, column=0, columnspan=2, sticky="w")
        conseils = ("• Accueillir avec courtoisie, dans un lieu si possible confidentiel\n"
                    "• Évaluer l'urgence (danger immédiat, blessures, mineur...)\n"
                    "• Informer la personne de ses droits (art. 10-2 CPP pour les victimes)\n"
                    "• Ne jamais refuser une plainte : orienter n'est pas refuser")
        tk.Label(f, text=conseils, justify="left").grid(row=4, column=0, columnspan=2, sticky="w", pady=6)
        return f

    def tab_identite(self):
        f = ttk.Frame(self.nb, padding=12)
        rows = [("Civilité :", "civilite", CIVILITES), ("Nom :", "nom", None), ("Prénom(s) :", "prenom", None),
                ("Date de naissance (JJ/MM/AAAA) :", "naissance", None), ("Lieu de naissance :", "lieu_naissance", None),
                ("Nationalité :", "nationalite", None), ("Adresse :", "adresse", None), ("Téléphone :", "tel", None),
                ("Profession :", "profession", None), ("Pièce d'identité présentée :", "piece", PIECES)]
        for i, (lab, key, vals) in enumerate(rows):
            self.champ(f, lab, key, i, 40, vals)
        self.v["nationalite"].set("Française")
        return f

    def tab_faits(self):
        f = ttk.Frame(self.nb, padding=12)
        self.champ(f, "Nature des faits :", "infraction", 0, 40, INFRACTIONS)
        self.champ(f, "Date des faits (JJ/MM/AAAA) :", "date_faits", 1)
        self.champ(f, "Lieu des faits :", "lieu_faits", 2)
        self.champ(f, "Auteur connu ? :", "auteur", 3, 40, ["Non", "Oui", "Suspect identifié"])
        self.champ(f, "Préjudice (objets, montant...) :", "prejudice", 4)
        ttk.Label(f, text="Récit des faits (propos du déclarant) :").grid(row=5, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self.recit = tk.Text(f, width=80, height=12, wrap="word")
        self.recit.grid(row=6, column=0, columnspan=2, pady=4)
        return f

    def tab_suivi(self):
        f = ttk.Frame(self.nb, padding=12)
        top = ttk.Frame(f)
        top.pack(fill="x")
        self.champ(top, "Statut du dossier :", "statut", 0, 40, STATUTS)
        self.v["statut"].set(STATUTS[0])
        self.v["statut"].trace_add("write", lambda *_: self.maj_suivi())
        self.champ(top, "Service / unité en charge :", "service", 1).bind("<FocusOut>", lambda e: self.maj_suivi())

        ttk.Label(f, text="Journal de suivi (actions, contacts, décisions) :",
                  font=("Arial", 10, "bold")).pack(anchor="w", pady=(12, 2))
        cols = ("date", "auteur", "action", "note")
        self.tsuivi = ttk.Treeview(f, columns=cols, show="headings", height=7)
        for c, t, w in zip(cols, ["Date", "Agent", "Action", "Note"], [120, 110, 190, 330]):
            self.tsuivi.heading(c, text=t)
            self.tsuivi.column(c, width=w)
        self.tsuivi.pack(fill="x")
        self.tsuivi.bind("<<TreeviewSelect>>", self.charger_evenement)

        form = ttk.LabelFrame(f, text="Ajouter / modifier une action", padding=8)
        form.pack(fill="x", pady=10)
        self.ev_date = tk.StringVar(value=f"{datetime.now():%d/%m/%Y %H:%M}")
        self.ev_auteur = tk.StringVar()
        self.ev_action = tk.StringVar()
        self.ev_note = tk.StringVar()
        ttk.Label(form, text="Date/heure :").grid(row=0, column=0, sticky="e", padx=4, pady=3)
        ttk.Entry(form, textvariable=self.ev_date, width=18).grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Agent :").grid(row=0, column=2, sticky="e", padx=4)
        ttk.Entry(form, textvariable=self.ev_auteur, width=20).grid(row=0, column=3, sticky="w")
        ttk.Label(form, text="Action :").grid(row=1, column=0, sticky="e", padx=4, pady=3)
        ttk.Combobox(form, textvariable=self.ev_action, values=ACTIONS, width=30).grid(row=1, column=1, columnspan=3, sticky="w")
        ttk.Label(form, text="Note :").grid(row=2, column=0, sticky="e", padx=4, pady=3)
        ttk.Entry(form, textvariable=self.ev_note, width=70).grid(row=2, column=1, columnspan=3, sticky="w")
        b = ttk.Frame(form)
        b.grid(row=3, column=0, columnspan=4, pady=(8, 0), sticky="w")
        ttk.Button(b, text="➕ Ajouter", command=self.ajouter_evenement).pack(side="left")
        ttk.Button(b, text="✏ Modifier la sélection", command=self.modifier_evenement).pack(side="left", padx=8)
        ttk.Button(b, text="🗑 Supprimer la sélection", command=self.supprimer_evenement).pack(side="left")
        ttk.Label(f, text="Toute modification met à jour le procès-verbal (et le dossier s'il est déjà enregistré).",
                  foreground="#555").pack(anchor="w")
        return f

    def evenement_saisi(self):
        if not self.ev_action.get().strip():
            messagebox.showwarning("Action", "Choisissez ou saisissez une action.")
            return None
        return {"date": self.ev_date.get().strip() or f"{datetime.now():%d/%m/%Y %H:%M}",
                "auteur": self.ev_auteur.get().strip() or "non renseigné",
                "action": self.ev_action.get().strip(), "note": self.ev_note.get().strip()}

    def rafraichir_suivi(self):
        self.tsuivi.delete(*self.tsuivi.get_children())
        for i, e in enumerate(self.suivi):
            self.tsuivi.insert("", "end", iid=str(i), values=(e["date"], e["auteur"], e["action"], e["note"]))

    def ajouter_evenement(self):
        e = self.evenement_saisi()
        if e:
            self.suivi.append(e)
            self.ev_note.set("")
            self.ev_date.set(f"{datetime.now():%d/%m/%Y %H:%M}")
            self.rafraichir_suivi()
            self.maj_suivi()

    def modifier_evenement(self):
        s = self.tsuivi.selection()
        if not s:
            messagebox.showinfo("Sélection", "Sélectionnez d'abord une ligne du journal.")
            return
        e = self.evenement_saisi()
        if e:
            self.suivi[int(s[0])] = e
            self.rafraichir_suivi()
            self.maj_suivi()

    def supprimer_evenement(self):
        s = self.tsuivi.selection()
        if s and messagebox.askyesno("Supprimer", "Supprimer cette ligne du journal ?"):
            self.suivi.pop(int(s[0]))
            self.rafraichir_suivi()
            self.maj_suivi()

    def charger_evenement(self, _=None):
        s = self.tsuivi.selection()
        if s:
            e = self.suivi[int(s[0])]
            self.ev_date.set(e["date"])
            self.ev_auteur.set(e["auteur"])
            self.ev_action.set(e["action"])
            self.ev_note.set(e["note"])

    def maj_suivi(self):
        """Régénère le PV et met à jour le dossier s'il est déjà enregistré."""
        if self.chargement or not self.num or not hasattr(self, "sortie"):
            return
        self.generer()
        if any(d["num"] == self.num for d in self.charger()):
            self.enregistrer(silencieux=True)

    def tab_recap(self):
        f = ttk.Frame(self.nb, padding=12)
        self.sortie = tk.Text(f, width=90, height=26, wrap="word", font=("Courier", 10))
        self.sortie.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(fill="x", pady=6)
        ttk.Button(b, text="Exporter en .txt", command=self.exporter).pack(side="left")
        ttk.Button(b, text="Copier", command=self.copier).pack(side="left", padx=8)
        ttk.Button(b, text="💾 Enregistrer le dossier", command=self.enregistrer).pack(side="right")
        return f

    def tab_recherche(self):
        f = ttk.Frame(self.nb, padding=12)
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="Rechercher (nom, prénom, n° de procédure, motif, ville...) :").pack(side="left")
        self.q = tk.StringVar()
        e = ttk.Entry(top, textvariable=self.q, width=30)
        e.pack(side="left", padx=6)
        e.bind("<KeyRelease>", lambda ev: self.rechercher())
        ttk.Button(top, text="Tout afficher", command=lambda: (self.q.set(""), self.rechercher())).pack(side="left")

        cols = ("num", "date", "nom", "prenom", "motif", "statut")
        self.tree = ttk.Treeview(f, columns=cols, show="headings", height=8)
        for c, t, w in zip(cols, ["N° procédure", "Date", "Nom", "Prénom", "Motif", "Statut"], [120, 110, 100, 90, 150, 150]):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w)
        self.tree.pack(fill="x", pady=8)
        self.tree.bind("<<TreeviewSelect>>", self.afficher)

        self.detail = tk.Text(f, height=14, wrap="word", font=("Courier", 10))
        self.detail.pack(fill="both", expand=True)
        b = ttk.Frame(f)
        b.pack(fill="x", pady=6)
        ttk.Button(b, text="Rouvrir / modifier", command=self.rouvrir).pack(side="left")
        ttk.Button(b, text="Supprimer", command=self.supprimer).pack(side="left", padx=8)
        self.compteur = ttk.Label(b, text="")
        self.compteur.pack(side="right")
        return f

    def changement_onglet(self, _=None):
        i = self.nb.index(self.nb.select())
        if i == 4:
            self.generer()
        elif i == 5:
            self.registre = self.charger()
            self.rechercher()

    # ---------- registre ----------
    def charger(self):
        try:
            with urllib.request.urlopen(f"{API_URL}/dossiers", timeout=3) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            try:
                with open(self.fichier, encoding="utf-8") as fh:
                    return json.load(fh)
            except (FileNotFoundError, json.JSONDecodeError):
                return []

    def sauver(self, dossier=None):
        courant = self.charger()
        if dossier is not None:
            index_par_num = {d["num"]: i for i, d in enumerate(courant)}
            if dossier["num"] in index_par_num:
                courant[index_par_num[dossier["num"]]] = dossier
            else:
                courant.append(dossier)
            try:
                req = urllib.request.Request(
                    f"{API_URL}/dossiers",
                    data=json.dumps(dossier, ensure_ascii=False).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=3):
                    pass
            except (urllib.error.URLError, TimeoutError):
                messagebox.showwarning("Hors ligne", "Serveur injoignable : copie locale mise à jour.")
        self.registre = courant
        try:
            with open(self.fichier, "w", encoding="utf-8") as fh:
                json.dump(self.registre, fh, ensure_ascii=False, indent=2)
        except OSError:  # dossier protégé : repli dans le dossier personnel
            self.fichier = os.path.join(os.path.expanduser("~"), "registre_simulation.json")
            with open(self.fichier, "w", encoding="utf-8") as fh:
                json.dump(self.registre, fh, ensure_ascii=False, indent=2)
            messagebox.showinfo("Emplacement", f"Registre enregistré ici :\n{self.fichier}")

    def enregistrer(self, silencieux=False):
        if not silencieux:
            for i in range(3):  # vérifie les onglets 1 à 3
                if not self.valider(i):
                    self.nb.select(i)
                    return
        self.generer()
        dossier = {"num": self.num, "date": self.ouverture,
                   "suivi": [dict(e) for e in self.suivi],
                   "champs": {k: v.get() for k, v in self.v.items()},
                   "recit": self.recit.get("1.0", "end").strip(),
                   "pv": self.sortie.get("1.0", "end")}
        self.sauver(dossier)
        if not silencieux:
            messagebox.showinfo("Enregistré", f"Dossier {self.num} enregistré.")

    def rechercher(self):
        self.registre = self.charger()
        terme = self.q.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        n = 0
        for d in reversed(self.registre):
            c = d["champs"]
            texte = " ".join([d["num"], d["date"], *c.values(), d["recit"],
                              *[e["action"] + " " + e["note"] for e in d.get("suivi", [])]]).lower()
            if terme in texte:
                self.tree.insert("", "end", iid=d["num"],
                                 values=(d["num"], d["date"], c.get("nom", "").upper(),
                                         c.get("prenom", ""), c.get("motif", ""), c.get("statut", "")))
                n += 1
        self.compteur.config(text=f"{n} dossier(s) sur {len(self.registre)}")

    def selection(self):
        s = self.tree.selection()
        if not s:
            messagebox.showinfo("Sélection", "Sélectionnez d'abord un dossier dans la liste.")
            return None
        self.registre = self.charger()
        return next((d for d in self.registre if d["num"] == s[0]), None)

    def afficher(self, _=None):
        s = self.tree.selection()
        if s:
            self.registre = self.charger()
            d = next((d for d in self.registre if d["num"] == s[0]), None)
            if d:
                self.detail.delete("1.0", "end")
                self.detail.insert("1.0", d["pv"])

    def rouvrir(self):
        d = self.selection()
        if not d:
            return
        self.chargement = True
        for k, val in d["champs"].items():
            if k in self.v:
                self.v[k].set(val)
        self.recit.delete("1.0", "end")
        self.recit.insert("1.0", d["recit"])
        self.num = d["num"]
        self.ouverture = d["date"]
        self.suivi = [dict(e) for e in d.get("suivi", [])]
        self.rafraichir_suivi()
        self.chargement = False
        self.generer()
        self.nb.select(3)

    def supprimer(self):
        d = self.selection()
        if d and messagebox.askyesno("Supprimer", f"Supprimer le dossier {d['num']} ?"):
            try:
                req = urllib.request.Request(f"{API_URL}/dossiers/{d['num']}", method="DELETE")
                with urllib.request.urlopen(req, timeout=3):
                    pass
            except (urllib.error.URLError, TimeoutError):
                messagebox.showwarning("Hors ligne", "Impossible de supprimer sur le serveur pour le moment.")
            self.registre = [x for x in self.registre if x["num"] != d["num"]]
            self.sauver()
            self.detail.delete("1.0", "end")
            self.rechercher()

    # ---------- procès-verbal ----------
    def generer(self):
        g = lambda k: self.v[k].get() or "non renseigné"
        self.ouverture = self.ouverture or f"{datetime.now():%d/%m/%Y %H:%M}"
        if not self.num:
            existants = {d["num"] for d in self.charger()}
            candidat = f"SIM-{datetime.now():%Y}-{random.randint(10000, 99999)}"
            while candidat in existants:
                candidat = f"SIM-{datetime.now():%Y}-{random.randint(10000, 99999)}"
            self.num = candidat
        motif = g("motif")
        pv = f"""PROCÈS-VERBAL FICTIF - SIMULATION PÉDAGOGIQUE
N° de procédure : {self.num}
Établi le {self.ouverture} - Dernière mise à jour : {datetime.now():%d/%m/%Y à %H:%M}
Statut : {g('statut').upper()}
Nature : {motif.upper()}

IDENTITÉ DU DÉCLARANT ({g('qualite').lower()})
{g('civilite')} {g('nom').upper()} {g('prenom')}
Né(e) le {g('naissance')} à {g('lieu_naissance')} - Nationalité : {g('nationalite')}
Demeurant : {g('adresse')}
Téléphone : {g('tel')} - Profession : {g('profession')}
Pièce présentée : {g('piece')}

FAITS
Nature : {g('infraction')}
Date : {g('date_faits')} - Lieu : {g('lieu_faits')}
Auteur : {g('auteur')} - Préjudice : {g('prejudice')}

DÉCLARATION
{self.recit.get('1.0', 'end').strip() or 'non renseigné'}

DROITS ET SUITES
"""
        if motif == "Dépôt de plainte":
            pv += ("[x] Droits de la victime rappelés (art. 10-2 CPP)\n"
                   "[x] Récépissé de dépôt de plainte remis\n"
                   + ("[x] Transmission au parquet effectuée\n" if g("statut") in
                      ("Transmis au parquet", "Classé sans suite", "Clôturé")
                      else "[ ] Transmission au parquet à effectuer\n"))
        elif motif == "Main courante":
            pv += "[x] Déclaration consignée - aucune suite judiciaire automatique\n"
        else:
            pv += "[x] Personne renseignée / orientée\n"
        pv += f"\nSUIVI DU DOSSIER\nStatut actuel : {g('statut').upper()}\nService en charge : {g('service')}\nJournal :\n"
        for e in self.suivi:
            pv += f"  - {e['date']} | {e['auteur']} | {e['action']}" + (f" : {e['note']}" if e["note"] else "") + "\n"
        if not self.suivi:
            pv += "  (aucune action enregistrée)\n"
        pv += "\nLecture faite, persiste et signe.\n\nLe déclarant : ________   L'agent : ________\n"
        self.sortie.delete("1.0", "end")
        self.sortie.insert("1.0", pv)

    def exporter(self):
        p = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=f"{self.num}.txt")
        if p:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(self.sortie.get("1.0", "end"))

    def copier(self):
        self.clipboard_clear()
        self.clipboard_append(self.sortie.get("1.0", "end"))

    def reset(self):
        self.chargement = True
        for var in self.v.values():
            var.set("")
        self.v["nationalite"].set("Française")
        self.v["statut"].set(STATUTS[0])
        self.suivi = []
        self.ouverture = ""
        self.rafraichir_suivi()
        self.chargement = False
        self.recit.delete("1.0", "end")
        self.sortie.delete("1.0", "end")
        self.num = ""
        self.nb.select(0)


if __name__ == "__main__":
    App().mainloop()
