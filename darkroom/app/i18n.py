"""The darkroom's words in its four languages: Dutch, English, French and German. The page says
which one it shows (the X-Lang header); the black window follows the computer's language."""

import locale

LANGS = ("nl", "en", "fr", "de")

T = {
    "dir_missing": {"nl": "Die map bestaat niet", "en": "That folder does not exist",
                    "fr": "Ce dossier n'existe pas", "de": "Dieser Ordner existiert nicht"},
    "no_dcim": {"nl": "Geen DCIM-map of RAW-bestanden gevonden: is dit een camerakaart?",
                "en": "No DCIM folder or RAW files found: is this a camera card?",
                "fr": "Aucun dossier DCIM ni fichier RAW trouvé : est-ce une carte d'appareil photo ?",
                "de": "Kein DCIM-Ordner und keine RAW-Dateien gefunden: Ist das eine Kamerakarte?"},
    "forbidden": {"nl": "niet toegestaan", "en": "not allowed", "fr": "non autorisé", "de": "nicht erlaubt"},
    "this_page_only": {"nl": "alleen vanaf deze pagina", "en": "only from this page",
                       "fr": "uniquement depuis cette page", "de": "nur von dieser Seite aus"},
    "no_preview": {"nl": "geen voorbeeld", "en": "no preview", "fr": "pas d'aperçu", "de": "keine Vorschau"},
    "not_found": {"nl": "niet gevonden", "en": "not found", "fr": "introuvable", "de": "nicht gefunden"},
    "unknown_job": {"nl": "onbekende opdracht", "en": "unknown job", "fr": "tâche inconnue", "de": "unbekannter Auftrag"},
    "read_card_first": {"nl": "Lees eerst de kaart in", "en": "Read the card first",
                        "fr": "Lisez d'abord la carte", "de": "Lies zuerst die Karte ein"},
    "choose_size_roll": {"nl": "Kies een grootte en minstens een rol", "en": "Choose a size and at least one roll",
                         "fr": "Choisissez une taille et au moins une pellicule",
                         "de": "Wähle eine Größe und mindestens eine Rolle"},
    "unknown_film": {"nl": "Onbekende film", "en": "Unknown film", "fr": "Film inconnu", "de": "Unbekannter Film"},
    "give_folder": {"nl": "Geef een map op", "en": "Enter a folder", "fr": "Indiquez un dossier", "de": "Gib einen Ordner an"},
    "raw_unreadable": {"nl": "het RAW-bestand kon niet gelezen worden ({e})", "en": "the RAW file could not be read ({e})",
                       "fr": "le fichier RAW n'a pas pu être lu ({e})", "de": "die RAW-Datei konnte nicht gelesen werden ({e})"},
    "engine_code": {"nl": "de motor stopte met code {code}", "en": "the engine stopped with code {code}",
                    "fr": "le moteur s'est arrêté avec le code {code}", "de": "die Engine stoppte mit Code {code}"},
    "engine_timeout": {"nl": "de motor reageerde niet (meer dan 10 minuten)",
                       "en": "the engine did not respond (more than 10 minutes)",
                       "fr": "le moteur n'a pas répondu (plus de 10 minutes)",
                       "de": "die Engine hat nicht reagiert (mehr als 10 Minuten)"},
    "roll_gone": {"nl": "{rid} staat niet (meer) op de kaart", "en": "{rid} is not on the card (any more)",
                  "fr": "{rid} n'est pas (plus) sur la carte", "de": "{rid} ist nicht (mehr) auf der Karte"},
    "choose_film": {"nl": "{label}: kies een film", "en": "{label}: choose a film",
                    "fr": "{label} : choisissez un film", "de": "{label}: Wähle einen Film"},
    "film_unknown": {"nl": "{label}: film '{key}' is onbekend; kies een andere film",
                     "en": "{label}: film '{key}' is unknown; choose another film",
                     "fr": "{label} : le film « {key} » est inconnu ; choisissez-en un autre",
                     "de": "{label}: Film „{key}“ ist unbekannt; wähle einen anderen Film"},
    "frame_jpeg": {"nl": "{label} opname {no}: als JPEG geschoten, geen RAW",
                   "en": "{label} frame {no}: shot as JPEG, no RAW",
                   "fr": "{label} vue {no} : prise en JPEG, pas de RAW",
                   "de": "{label} Aufnahme {no}: als JPEG aufgenommen, kein RAW"},
    "frame_missing": {"nl": "{label} opname {no}: bestand ontbreekt", "en": "{label} frame {no}: file missing",
                      "fr": "{label} vue {no} : fichier manquant", "de": "{label} Aufnahme {no}: Datei fehlt"},
    "frame_error": {"nl": "{label} opname {no}: {err}", "en": "{label} frame {no}: {err}",
                    "fr": "{label} vue {no} : {err}", "de": "{label} Aufnahme {no}: {err}"},
    "contact_error": {"nl": "Contactafdruk {label}: {e}", "en": "Contact sheet {label}: {e}",
                      "fr": "Planche-contact {label} : {e}", "de": "Kontaktabzug {label}: {e}"},
    "roll": {"nl": "Rol {n:03d}", "en": "Roll {n:03d}", "fr": "Pellicule {n:03d}", "de": "Rolle {n:03d}"},
    "contact_file": {"nl": "contactafdruk.jpg", "en": "contact-sheet.jpg", "fr": "planche-contact.jpg",
                     "de": "kontaktabzug.jpg"},
    # the black window
    "engine_missing": {"nl": "De motor ontbreekt: {path}", "en": "The engine is missing: {path}",
                       "fr": "Le moteur est introuvable : {path}", "de": "Die Engine fehlt: {path}"},
    "already_running": {"nl": "De darkroom draait al op {url}: die wordt geopend. Sluit eerst het andere zwarte venster als je deze versie wilt.",
                        "en": "The darkroom is already running at {url}: opening that one. Close the other black window first if you want this version.",
                        "fr": "La chambre noire tourne déjà sur {url} : elle va s'ouvrir. Fermez d'abord l'autre fenêtre noire si vous voulez cette version.",
                        "de": "Die Dunkelkammer läuft bereits unter {url}: Sie wird geöffnet. Schließe zuerst das andere schwarze Fenster, wenn du diese Version willst."},
    "running": {"nl": "M-Film Darkroom draait op {url}  (sluit dit venster om te stoppen)",
                "en": "M-Film Darkroom is running at {url}  (close this window to stop)",
                "fr": "M-Film Darkroom tourne sur {url}  (fermez cette fenêtre pour arrêter)",
                "de": "M-Film Darkroom läuft unter {url}  (dieses Fenster schließen zum Beenden)"},
    "prints_in": {"nl": "Prints komen in: {out}", "en": "Prints go to: {out}",
                  "fr": "Les tirages vont dans : {out}", "de": "Abzüge kommen nach: {out}"},
}

# every contact sheet's name, whichever language made it
CONTACT_FILES = {v.lower() for v in T["contact_file"].values()}


def pick(lang):
    """A language the darkroom has: 'fr-BE' -> 'fr'; anything else English."""
    lang = (lang or "").strip().lower()[:2]
    return lang if lang in LANGS else "en"


def system_lang():
    """The computer's language, for the black window."""
    try:
        name = (locale.getlocale()[0] or "").lower()
    except Exception:
        name = ""
    for code, words in (("nl", ("nl", "dutch")), ("fr", ("fr", "french")), ("de", ("de", "german"))):
        if any(name.startswith(w) for w in words):
            return code
    return "en"


def t(lang, key, **kw):
    s = T[key].get(pick(lang)) or T[key]["en"]
    return s.format(**kw) if kw else s
