"""Sources ajoutées fin 2026 : Maison de la Poésie (un mois par page) et
France Digitale (dates sans année, rencontres passées encore affichées)."""
from datetime import date, timedelta

from bs4 import BeautifulSoup

import scrape

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]


def _pages(monkeypatch, pages):
    monkeypatch.setattr(scrape, "_soup", lambda u: BeautifulSoup(pages[u], "lxml"))


def _card(slug, title, d, kind="Rencontre"):
    return f"""<article class="event" id="{slug}"><header>
      <div class="dates"><span class="datetime-date">{d.day} {MOIS[d.month - 1]} {d.year}</span>
      <span class="datetime-sep"> – </span><span class="datetime-time">19h30</span></div>
      <div class="category">{kind} </div>
      <h2 class="entry-title"><a href="https://maisondelapoesieparis.com/programme/{slug}/">{title}</a></h2>
      <div class="subtitle">Avec une autrice</div></header></article>"""


def test_maison_poesie_reads_following_months(monkeypatch):
    base = "https://maisondelapoesieparis.com/programme/"
    d1, d2 = date.today() + timedelta(days=2), date.today() + timedelta(days=40)
    old, nxt = "200001", f"{d2:%Y%m}"
    nav = f'<a href="{base}?mois={old}">x</a><a href="{base}?mois={nxt}">y</a>'
    _pages(monkeypatch, {
        base: f"<body>{nav}{_card('a', 'Rencontre avec une romancière', d1)}"
              f"{_card('c', 'Grand concert de clôture', d1, 'Concert littéraire')}</body>",
        f"{base}?mois={nxt}": f"<body>{nav}{_card('b', 'Lecture du mois suivant', d2, 'Lecture musicale')}</body>"})
    evs = scrape.scrape_maison_poesie()
    assert [(e["title"], e["date"], e["time"]) for e in evs] == [
        ("Rencontre avec une romancière", d1.isoformat(), "19:30"),
        ("Lecture du mois suivant", d2.isoformat(), "19:30")]
    assert evs[0]["url"] == base + "a/" and evs[0]["institution"] == "Maison de la Poésie"


def test_france_digitale_year_and_place(monkeypatch):
    d = date.today() + timedelta(days=20)
    past = date.today() - timedelta(days=60)

    def card(slug, title, day, place):
        return (f'<a href="/agenda/{slug}"><span class="DateLabel_date-label__text__x">{day.day:02d} '
                f'{MOIS[day.month - 1]}</span><div class="Cards_card__pretitle__x"><span>{place}</span></div>'
                f'<h3>{title}</h3></a>')
    _pages(monkeypatch, {"https://francedigitale.org/agenda": "<body>" + "".join([
        card(f"cfo-day-{d.year}", f"CFO Day {d.year}", d, "Qonto, Paris, France"),
        card(f"cfo-day-{d.year}", f"CFO Day {d.year}", d, "Qonto, Paris, France"),
        card(f"fdtour-cfo-day-{d.year}", f"FDTour x CFO Day {d.year}", d, "Qonto, Paris, France"),
        card(f"fdtour-lille-{d.year}", "FDTour Lille", d, "EuraTechnologies, Lille"),
        card(f"hr-day-{past.year}", f"HR Day {past.year}", past, "Paris, France"),
        card("sans-annee", "Rencontre sans année", d, "Paris, France")]) + "</body>"})
    [ev] = scrape.scrape_france_digitale()
    assert (ev["title"], ev["date"], ev["kind"]) == (f"CFO Day {d.year}", d.isoformat(), "pro")
    assert ev["location"] == "Qonto, Paris" and ev["url"].endswith(f"/agenda/cfo-day-{d.year}")


def test_local_refresh_reads_the_verified_lists():
    """La maj locale publie aussi les listes vérifiées et les sources ajoutées
    fin 2026 : elle doit suffire quand le robot GitHub ne tourne pas."""
    import refresh_local
    used = refresh_local.main.__code__.co_names
    for fn in ("scrape_evenements_pro", "scrape_associations_verifiees", "scrape_carrieres_verifiees",
               "scrape_maison_poesie", "scrape_france_digitale"):
        assert fn in used
