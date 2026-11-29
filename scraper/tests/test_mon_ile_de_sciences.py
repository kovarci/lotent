"""Source Mon Île de Sciences (API JSON de l'agenda régional) et règles qui
l'accompagnent : copies de la source directe écartées, Crous hors « Sciences »,
titres des hubs."""
from datetime import date, timedelta

import scrape


class _Resp:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        pass


def _when(d):
    return f'<time datetime="{d.isoformat()}T12:00:00Z" class="datetime">x</time>'


def test_scrape_keeps_real_events_with_their_organizer(monkeypatch):
    d = date.today() + timedelta(days=10)
    far = d + timedelta(days=400)
    rows = [
        {"id": "1", "title": "Conférence « Les neutrinos »", "dates": _when(d), "city": "Paris",
         "address": "98 bis Bd Arago, 75014 Paris", "zipCode": "75014", "location": "En présentiel",
         "themes": "Physique, chimie", "imgExt": "https://img.openagenda.com/x.jpg", "img": ""},
        {"id": "2", "title": "Appel à projets « La science pour tous » 2027", "dates": _when(d),
         "city": "", "address": "", "zipCode": "", "location": "En ligne", "themes": ""},
        {"id": "3", "title": "Valorisation de la recherche", "dates": _when(d) + " - " + _when(far),
         "city": "Paris", "address": "", "zipCode": "", "location": "En présentiel", "themes": ""},
        {"id": "4", "title": "Stage 1re étoile", "dates": _when(d), "city": "Paris", "zipCode": "",
         "address": "Parc Montsouris 17 rue Emile Deutsch-de-la-Meurthe", "location": "En présentiel",
         "themes": "Physique"},
    ]
    details = {
        "1": [{"organizer": "Institut d&#039;Astrophysique de Paris", "urlLink": "",
               "description": f"<p>Rendez-vous le {d.day} {scrape._MOIS_FR[d.month - 1]} de 18h à 20h. "
                              "Entrée libre.</p>"}],
        "4": [{"organizer": "NON_PRECISE", "urlLink": "https://www.afastronomie.fr/manifestations/stage",
               "description": "<p>Initiation à l'observation du ciel. Tarifs réduits pour adhérents.</p>"}],
    }

    def fake_get(url, headers=None, timeout=None):
        if "/events?page=" in url:
            return _Resp({"rows": rows, "pager": {"total_pages": 1}})
        return _Resp(details.get(url.rsplit("/", 1)[1], [{}]))

    monkeypatch.setattr(scrape.requests, "get", fake_get)
    monkeypatch.setattr(scrape.time, "sleep", lambda s: None)
    evs = scrape.scrape_mon_ile_de_sciences()
    assert [e["title"] for e in evs] == ["Conférence « Les neutrinos »", "Stage 1re étoile"]
    iap, afa = evs
    assert iap["institution"] == "Institut d'astrophysique de Paris" and iap["via"] == "Mon Île de Sciences"
    assert (iap["time"], iap["end_time"]) == ("18:00", "20:00") and iap["price"] == "Gratuit"
    assert iap["location"] == "98 bis Bd Arago, 75014 Paris" and iap["discipline"] == "Sciences"
    assert iap["url"].endswith("/agenda/1/node%2F1") and iap["image"].startswith("https://img.openagenda")
    assert afa["institution"] == "Association française d'astronomie"     # déduit du lien
    assert "price" not in afa                                             # payant, tarif inconnu : rien d'inventé
    assert afa["location"].endswith(", Paris")


def test_republished_copy_gives_way_to_direct_source():
    day = (date.today() + timedelta(days=5)).isoformat()
    direct = dict(id="aaaaaaaaaaaa", title="Le Labo au Lumen : chocolat", date=day, time="12:00",
                  institution="Université Paris-Saclay", url="https://www.universite-paris-saclay.fr/x")
    copy = dict(direct, id="bbbbbbbbbbbb", time="15:00", url="https://moniledesciences.smartidf.services/agenda/1",
                via="Mon Île de Sciences")
    out = scrape._drop_city_duplicates([direct, copy])
    assert out == [direct] and "aliases" not in direct      # copie jamais publiée : pas d'alias


def test_student_life_sport_is_not_sciences():
    desc = "Séance de remise en forme : santé, nutrition, sommeil et prévention, avec une diététicienne."
    assert scrape.detect_discipline("Toutes en forme", desc, "Crous de Paris") != "Sciences"
    assert scrape.detect_discipline("Conférence sur la biologie du sommeil", desc, "Crous de Paris") == "Sciences"


def test_hub_titles_match_searches():
    assert scrape._inst_title("Inalco") == "Agenda Inalco : toutes les conférences à venir · Lotent"
    assert scrape._inst_title("Université Paris 1 Panthéon-Sorbonne").endswith(": conférences à venir · Lotent")
    assert scrape._plus_de(1772) == "plus de " + scrape._fmt_n(1700)
    assert scrape._plus_de(57) == "57"
    assert "Crous de Paris" not in scrape._top_orgs([dict(institution="Crous de Paris")] * 9
                                                    + [dict(institution="Collège de France")])
