"""scraper/evenements_pro.json : seuls les événements professionnels complets,
datés et vérifiés sur une page officielle sortent, avec kind="pro"."""
import json
from datetime import date, timedelta

import pytest

import scrape

DAY = (date.today() + timedelta(days=30)).isoformat()
NEXT = (date.today() + timedelta(days=31)).isoformat()


def pro(**kw):
    base = dict(titre="Salon de test professionnel", organisateur="Organisateur test", type="Salon",
                date=DAY, date_fin=NEXT, heure="09:00", fin="18:00",
                lieu="Paris Expo Porte de Versailles, Paris 15e", url="https://example.org/salon",
                description="Deux jours", theme="Tech et IA", statut_date="officiel", verifie_le="2026-12-25")
    base.update(kw)
    return base


@pytest.fixture
def read(tmp_path, monkeypatch):
    def _read(*evts):
        f = tmp_path / "evenements_pro.json"
        f.write_text(json.dumps({"evenements": list(evts)}), encoding="utf-8")
        monkeypatch.setattr(scrape, "EVENEMENTS_PRO_FILE", f)
        return scrape.scrape_evenements_pro()
    return _read


def test_valid_event(read):
    [ev] = read(pro(prix="Gratuit"))
    assert ev["kind"] == "pro" and ev["source_type"] == "entreprise"
    assert ev["title"] == "Salon de test professionnel" and ev["institution"] == "Organisateur test"
    assert (ev["date"], ev["time"], ev["end_time"]) == (DAY, "09:00", "18:00")
    assert ev["discipline"] == "Sciences" and ev["price"] == "Gratuit"


@pytest.mark.parametrize("bad", [
    {"date": "2027-02-30"}, {"date": "bientôt"}, {"date": ""}, {"date": None},
    {"titre": ""}, {"titre": "   "}, {"organisateur": ""},
    {"url": "http://example.org/salon"}, {"url": "javascript:alert(1)"}, {"url": ""},
    {"date_fin": (date.today() + timedelta(days=29)).isoformat()}, {"date_fin": "2027-13-01"},
    {"statut_date": "agenda"}, {"statut_date": "concordant"}, {"statut_date": "conflit"}, {"statut_date": ""},
    {"verifie_le": ""},
], ids=str)
def test_invalid_event_is_skipped_alone(read, bad):
    evs = read(pro(**bad), pro(titre="Congrès valide de contrôle"))
    assert [e["title"] for e in evs] == ["Congrès valide de contrôle"]


def test_missing_date_is_skipped(read):
    x = pro()
    del x["date"]
    assert read(x) == []


def test_duplicate_is_skipped(read):
    # Même jour, même titre aux accents et à la ponctuation près
    evs = read(pro(titre="Congrès Énergie : Paris"), pro(titre="congres energie, paris"),
               pro(titre="Congrès Énergie : Paris", date=NEXT))
    assert [e["date"] for e in evs] == [DAY, NEXT]


def test_unreadable_file(tmp_path, monkeypatch):
    monkeypatch.setattr(scrape, "EVENEMENTS_PRO_FILE", tmp_path / "absent.json")
    assert scrape.scrape_evenements_pro() == []


def test_pro_event_does_not_absorb_a_main_feed_event(read):
    """Même titre, même jour dans le fil principal : c'est la fiche du fil
    principal qui reste, sinon l'événement en disparaîtrait."""
    main = scrape.new_event("Université PSL", "Salon de test professionnel", date.fromisoformat(DAY),
                            location="Paris", url="https://psl.eu/salon")
    out = scrape.merge_cross_source(read(pro()) + [main])
    assert len(out) == 1 and not out[0].get("kind")


def test_published_file_is_clean():
    """Chaque entrée du vrai fichier passe les contrôles (hors dates passées)."""
    evts = json.loads(scrape.EVENEMENTS_PRO_FILE.read_text(encoding="utf-8"))["evenements"]
    assert evts and [scrape._evenement_pro_refus(x) for x in evts if scrape._evenement_pro_refus(x)] == []
    keys = [(x["date"], scrape.slugify(x["titre"])) for x in evts]
    assert len(keys) == len(set(keys))
