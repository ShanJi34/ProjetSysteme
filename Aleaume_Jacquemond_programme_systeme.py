#!/usr/bin/env python3	
# -*- coding: utf-8 -*-
"""
Projet Système (HAI724I) - ICo & Géomatique 2026-2027

I : parcours récursif de l'arborescence, extraction (pymupdf) des entêtes de chapitres/paragraphes de chaque PDF.
II : présentation à l'utilisateur des entêtes contenant un mot-clef et écriture dans un fichier résultat de ceux qu'il valide.
"""

import os
import re
import sys
import pymupdf

Result = "resultat.txt"

REGEX_ENTETE = re.compile(r"^\s*(\d+(?:\.\d+)?\s?[.:]?)\s+(\D.*)$")

# Étape 1

def trouv_pdf(dossier):
    resultats = []
    for nom in sorted(os.listdir(dossier)):
        chemin = os.path.join(dossier, nom)
        if os.path.isdir(chemin):
            resultats.extend(trouv_pdf(chemin))
        elif nom.lower().endswith(".pdf"):
            resultats.append(chemin)
    return resultats


def text_pdf(chemin):
    texte = ""
    with pymupdf.open(chemin) as doc:
        for page in doc:
            texte += page.get_text() + "\n"
    return texte


def extraire_entetes(texte):
    entrees = []
    courante = None
    lignes_texte = []

    def cloturer():
        if courante is not None:
            courante[2] = " ".join(lignes_texte).strip()

    for ligne in texte.splitlines():
        ligne = ligne.replace("\xa0", " ")
        m = REGEX_ENTETE.match(ligne)
        if m:
            cloturer()           
            numero = m.group(1).strip()
            titre = m.group(2).strip().rstrip(":").strip()
            courante = [numero, titre, ""]
            entrees.append(courante)
            lignes_texte = []
        elif courante is not None and ligne.strip():
            lignes_texte.append(ligne.strip())
    cloturer()                      
    return entrees


def numero_vers_tuple(numero):
    return tuple(int(x) for x in re.findall(r"\d+", numero))


def valider_ordre(entrees):
    anomalies = []
    chap, para = 0, 0
    for numero, titre, _ in entrees:
        n = numero_vers_tuple(numero)
        if len(n) == 1:
            if n[0] != chap + 1:
                anomalies.append(f"chapitre {numero} après le chapitre {chap}")
            chap, para = n[0], 0
        else:
            if n[0] != chap or n[1] != para + 1:
                anomalies.append(f"paragraphe {numero} inattendu (après {chap}.{para})")
            else:
                para = n[1]
    return anomalies


def construire_dictionnaire(base):
    donnees = {}
    for chemin in trouv_pdf(base):
        try:
            texte = text_pdf(chemin)
        except Exception as e:
            print(f"Erreur de lecture de {chemin} : {e}", file=sys.stderr)
            continue
        entrees = extraire_entetes(texte)
        donnees[os.path.relpath(chemin)] = entrees

        for anomalie in valider_ordre(entrees):
            print(f"[avertissement] {chemin} : {anomalie}", file=sys.stderr)
    return donnees


# Étape 2 : sélection par mots-clefs et reconstitution

def contient_mot_clef(titre, tag):
    titre = titre.lower()
    return any(mot in titre for mot in tag)


def demander_validation():
    while True:
        rep = input("Garder cette entrée dans le fichier résultat ? [o/n] ").strip().lower()
        if rep in ("o", "oui", "y", "yes"):
            return True
        if rep in ("n", "non", "no"):
            return False
        print("Répondez par 'o' ou 'n'.")


def reconstituer(donnees, tag, fichier_sortie):
    nb_gardees = 0
    with open(fichier_sortie, "w", encoding="utf-8") as sortie:
        for chemin, entrees in donnees.items():
            for numero, titre, texte in entrees:
                if not contient_mot_clef(titre, tag):
                    continue
                print("\n" + "=" * 70)
                print(f"Fichier : {chemin}")
                print(f"{numero} {titre}")
                print(texte)
                print("-" * 70)
                if demander_validation():
                    sortie.write(f"{titre}\n{texte}\n")
                    sortie.write(f"(source : {chemin})\n\n")
                    nb_gardees += 1
    print(f"\n{nb_gardees} entrée(s) écrite(s) dans {fichier_sortie}")

# Programme principal

def main():
    if len(sys.argv) < 3:
        print("Usage : python3 projet_Aleaume.py répertoire tag1 tag2 ...")
        sys.exit(1)

    base = sys.argv[1]
    tag = [m.lower() for m in sys.argv[2:]]
    
    if not os.path(base):
        print(f"{base} n'est pas un répertoire valide.")
        sys.exit(1)
    
    donnees = construire_dictionnaire(base)
    print(f"{len(donnees)} fichier(s) PDF analysé(s).")
    reconstituer(donnees, tag, Result)


if __name__ == "__main__":
    main()
