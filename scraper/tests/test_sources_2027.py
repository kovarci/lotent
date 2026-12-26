"""Sources ajoutées fin 2026 : Maison de la Poésie (un mois par page), France
Digitale (dates sans année, rencontres passées encore affichées), Petit Palais
(date dans le lien), SMF (« Du 12 au 16.07.2027 »), AFGAP (jour sous un mois),
Maison Heinrich Heine et Académie d'agriculture (heure sur la fiche), Conseil
d'État (date sans année)."""
from datetime import date, datetime, timedelta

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


def test_petit_palais_reads_the_date_in_the_link(monkeypatch):
    base = "https://www.petitpalais.paris.fr/decouvrir-la-programmation/agenda"
    day = datetime.combine(date.today() + timedelta(days=20), datetime.min.time(), scrape.PARIS_TZ)
    noon, evening = day.replace(hour=12, minute=30), day.replace(hour=19)

    def card(slug, title, kind, when):
        link = f"{base[len('https://www.petitpalais.paris.fr'):]}/{slug}" + (
            f"?datetime={int(when.timestamp())}" if when else "")
        return (f'<div class="card card-inline"><span class="card-category">{kind}</span>'
                f'<a href="{link}"><h3 class="card-title">{title}</h3></a></div>')
    empty = "<body></body>"
    pages = {f"{base}?type={t}": empty for t in (96, 97, 100, 102, 116)}
    pages[f"{base}?type=96"] = (f'<body>{card("a", "Eva Gonzalès à Dieppe", "Conférence", noon)}'
                                f'{card("x", "Conférence sans date", "Conférence", None)}'
                                '<a href="?type=96&amp;page=1">2</a></body>')
    pages[f"{base}?type=96&page=1"] = f'<body>{card("b", "« Les Belges à Paris »", "Conférence", evening)}</body>'
    _pages(monkeypatch, pages)
    evs = scrape.scrape_petit_palais()
    assert [(e["title"], e["date"], e["time"]) for e in evs] == [
        ("Eva Gonzalès à Dieppe", noon.date().isoformat(), "12:30"),
        ("Les Belges à Paris", noon.date().isoformat(), "19:00")]
    assert evs[0]["url"] == f"{base}/a" and evs[0]["description"] == "Conférence"


def test_smf_keeps_paris_and_the_first_day(monkeypatch):
    d = date.today().replace(day=1) + timedelta(days=62)
    d = d.replace(day=12)

    def card(slug, title, when, place, chapo="Chapeau."):
        return (f'<a class="node_teaser__new_event-container" href="/evenements-smf/{slug}">'
                f'<div class="node_teaser__new_event-date">{when}</div>'
                f'<h2 class="node_teaser__new_event-titre">{title}</h2>'
                f'<div class="node_teaser__new_event-chapo">{chapo}</div>'
                f'<div class="node_teaser__new_event-place"><span>{place}</span></div></a>')
    _pages(monkeypatch, {"https://smf.emath.fr/evenements": "<body>" + "".join([
        card("a", "Journée des jeunes probabilistes", f"{d:%d.%m.%Y}", "IHP, Paris"),
        card("b", "Colloque de trois jours", f"Du 12 au {d + timedelta(days=2):%d.%m.%Y}", "BnF, Paris"),
        card("c", "Session au CIRM", f"{d:%d.%m.%Y}", "CIRM, Marseille"),
        card("e", "Congrès à La Haye", f"{d:%d.%m.%Y}", "La Haye, Pays-Bas"),
        # cycle déjà publié par Mon Île de Sciences, sous un autre titre
        card("g", "Le problème des rencontres", f"{d:%d.%m.%Y}", "BnF, Paris",
             'Dans le cadre du cycle "Un texte, une aventure mathématique".'),
        card("f", "Rencontre sans lieu", f"{d:%d.%m.%Y}", "")]) + "</body>"})
    evs = scrape.scrape_smf()
    assert [(e["title"], e["date"], e["location"]) for e in evs] == [
        ("Journée des jeunes probabilistes", d.isoformat(), "IHP, Paris"),
        ("Colloque de trois jours", d.isoformat(), "BnF, Paris")]
    assert evs[0]["url"] == "https://smf.emath.fr/evenements-smf/a" and evs[0]["discipline"] == "Mathématiques"


def test_afgap_joins_the_day_and_the_month(monkeypatch):
    d, past = date.today() + timedelta(days=30), date.today() - timedelta(days=60)

    def month(day, title, place="Paris", label="Séance · ALM"):
        return (f"<div><div><h3>{MOIS[day.month - 1].capitalize()} {day.year}</h3><span>1 séance</span></div>"
                f'<ul><li><div><div class="tabular-nums">{day.day}</div><div>jeu.</div><div>· 08h30</div></div>'
                f'<div><div>{label}</div><h3><a href="https://www.afgap.org/evenements/s-{day}/">{title}</a></h3>'
                f"<div>· {place}</div></div></li></ul></div>")
    _pages(monkeypatch, {"https://www.afgap.org/evenements/": "<body>" + "".join([
        month(d, f"Petit-déjeuner du {d.day} {MOIS[d.month - 1]} {d.year} – « Covered Bonds : un levier»"),
        month(d, "Petit-déjeuner à Lyon", "Lyon"),
        month(d, "Bonnes fêtes de fin d’année !", label="Actualité"),
        month(past, "Petit-déjeuner passé")]) + "</body>"})
    [ev] = scrape.scrape_afgap()
    assert (ev["title"], ev["date"], ev["kind"]) == ("Covered Bonds : un levier", d.isoformat(), "pro")
    assert ev["time"] == "08:30" and ev["location"] == "Paris" and ev["url"] == f"https://www.afgap.org/evenements/s-{d}/"


def test_heinrich_heine_reads_the_hour_on_the_event_page(monkeypatch):
    base = "https://www.maison-heinrich-heine.org/culture/agenda/"
    d = date.today() + timedelta(days=20)

    def card(slug, title, kind):
        return (f'<div class="event_item"><p class="evnt_date"><span>{d.day} {MOIS[d.month - 1]} {d.year}</span></p>'
                f'<h3><a href="{base}{slug}/">{title}</a></h3><p class="evnt_cats">{kind}</p></div>')
    _pages(monkeypatch, {
        base: "<body>" + card("a", "Ce qui fait bouger l’Allemagne", "Conférences et débats")
              + card("b", "Lacombe Lucien", "Ciné-club") + card("c", "Écho temporel", "Concert") + "</body>",
        base + "?mhh_p=2": "<body>" + card("d", "Karla", "Ciné-débat") + "</body>",
        base + "?mhh_p=3": "<body></body>",
        base + "a/": '<body><h5 class="event-format-time">18:30</h5></body>'})      # page « d » illisible
    evs = scrape.scrape_heinrich_heine()
    assert [(e["title"], e["date"], e["time"]) for e in evs] == [
        ("Ce qui fait bouger l’Allemagne", d.isoformat(), "18:30"), ("Ciné-débat : Karla", d.isoformat(), "")]
    assert evs[0]["url"] == base + "a/" and "75014 Paris" in evs[0]["location"]


def test_conseil_etat_finds_the_year_from_the_weekday(monkeypatch):
    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    d, past = date.today() + timedelta(days=100), date.today() - timedelta(days=9)
    head = lambda x, hours: f"<h2><strong>{jours[x.weekday()]} {x.day} {MOIS[x.month - 1]} ({hours})</strong></h2>"
    _pages(monkeypatch, {scrape.CONSEIL_ETAT_AGENDA: '<body><div class="ezrichtext-field">'
        + head(past, "9h15-12h30") + '<p><a href="/site/x">Entretiens passés</a></p>'
        + head(d, "17h30 - 19h30") + "<p>3<sup>e</sup> et dernière conférence du cycle</p><p> </p></div></body>"})
    [ev] = scrape.scrape_conseil_etat()
    assert (ev["title"], ev["date"]) == ("3e et dernière conférence du cycle", d.isoformat())
    assert (ev["time"], ev["end_time"], ev["url"]) == ("17:30", "19:30", scrape.CONSEIL_ETAT_AGENDA)
    assert "Source : site internet du Conseil d'État" in ev["description"]


def test_academie_agriculture_reads_public_sessions(monkeypatch):
    base = "https://www.academie-agriculture.fr"
    d, waits = date.today() + timedelta(days=20), []

    def row(slug, title, kind):
        return (f'<tr><td><div class="seance-date"><span class="date">{d.day:02d}<span class="sep">/</span>{d.month:02d}</span>'
                f'<span class="year">{d.year}</span></div></td><td class="views-field-title"><a href="/s/{slug}">{title}</a></td>'
                f'<td class="views-field-type">{kind}</td></tr>')
    _pages(monkeypatch, {
        base + "/actualites/academie/agenda": '<table class="views-table">'
            + row("a", "Les biostimulants des plantes", "Séances hebdomadaires publiques / Colloques")
            + row("b", "Réunion de section", "Séances internes") + "</table>",
        base + "/s/a": f"<body><p>{d:%d/%m/%Y} à 14h30</p></body>"})
    monkeypatch.setattr(scrape.time, "sleep", waits.append)
    [ev] = scrape.scrape_academie_agriculture()
    assert (ev["title"], ev["date"], ev["time"]) == ("Les biostimulants des plantes", d.isoformat(), "14:30")
    assert ev["url"] == base + "/s/a" and "Bellechasse" in ev["location"]
    assert waits == [10]                       # robots.txt : Crawl-delay 10


def test_added_series_fall_back_on_their_field():
    d = date.today() + timedelta(days=20)
    field = lambda name, title: scrape.new_event(name, title, d)["discipline"]
    assert field("Société astronomique de France", "Mercure et BepiColombo") == "Sciences"
    assert field("Le Grand Continent", "Le centre peut-il survivre ?") == "Droit & Sciences politiques"


def test_local_refresh_reads_the_verified_lists():
    """La maj locale publie aussi les listes vérifiées et les sources ajoutées
    fin 2026 : elle doit suffire quand le robot GitHub ne tourne pas."""
    import refresh_local
    used = refresh_local.main.__code__.co_names
    for fn in ("scrape_evenements_pro", "scrape_associations_verifiees", "scrape_carrieres_verifiees",
               "scrape_maison_poesie", "scrape_france_digitale", "scrape_petit_palais", "scrape_smf",
               "scrape_afgap", "scrape_heinrich_heine", "scrape_conseil_etat", "scrape_academie_agriculture",
               "scrape_psl", "scrape_universite_ouverte", "scrape_prairie", "scrape_france_fintech", "scrape_openagenda"):
        assert fn in used


def test_psl_shown_hour_real_place_and_no_end_date_event(monkeypatch):
    """L'attribut datetime finit par « +00:00 » mais porte l'heure de Paris ; la
    date de fin n'est pas un 2e événement ; la carte mise en avant, répétée sur
    chaque page, ne fait pas lire toutes les archives."""
    d, past = date.today() + timedelta(days=25), date.today() - timedelta(days=20)

    def card(slug, title, start, end=None, place="", featured=False):
        end = end or start
        return (f'<article class="crd crd--event{"" if featured else " crd--event-list"}">'
                f'<time class="event-dates__start" datetime="{start}T18:00:00+00:00">x</time>'
                f'<div class="event-hours"><time class="event-hours__start" datetime="{start}T18:00:00+00:00">18h00</time>'
                f'<time class="event-hours__end" datetime="{end}T20:00:00+00:00"> - 20h00</time></div>'
                f'<h2 class="crd__title"><a href="https://www.psl.eu/agenda-psl/{slug}/">{title}</a></h2>'
                + (f'<p class="event-venue__text">{place}</p>' if place else "") + "</article>")
    top = card("jpo", "Journées portes ouvertes : Licences PSL", d, d + timedelta(days=10), featured=True)
    url = "https://www.psl.eu/agenda-psl/?_pagination="
    _pages(monkeypatch, {
        url + "1": f"<body>{top}{card('soir', 'Les environnements face au numérique', d, place='16 bis rue de l’Estrapade')}</body>",
        url + "2": f"<body>{top}{card('vieux', 'Conférence déjà passée', past)}</body>"})   # page 3 : KeyError
    evs = {e["title"]: e for e in scrape.scrape_psl()}
    assert len(evs) == 2
    soir = evs["Les environnements face au numérique"]
    assert (soir["time"], soir["end_time"], soir["location"]) == ("18:00", "20:00", "16 bis rue de l’Estrapade, Paris")
    jpo = evs["Journées portes ouvertes : Licences PSL"]
    assert (jpo["date"], jpo["end_time"]) == (d.isoformat(), "") and "Jusqu'au" in jpo["description"]


def test_universite_ouverte_takes_the_year_of_the_article(monkeypatch):
    """« Le 7 décembre » dans un article de novembre de l'an dernier était
    annoncé pour l'année suivante."""
    d = date.today() + timedelta(days=20)
    past = date.today() - timedelta(days=60)

    def art(slug, title, published, day):
        return (f'<article><h2><a href="https://u-paris.fr/{slug}/">{title}</a></h2> {published.day} '
                f'{MOIS[published.month - 1]} {published.year} | Conférences gratuites. Rendez-vous le '
                f'{day.day} {MOIS[day.month - 1]} à 17h.</article>')
    _pages(monkeypatch, {"https://u-paris.fr/universite-ouverte/category/conferences-gratuites/": "<body>"
           + art("a", "La vie sensible des plantes", past - timedelta(days=20), past)
           + art("b", "Démocratie : mode d'emploi", date.today() - timedelta(days=5), d) + "</body>"})
    [ev] = scrape.scrape_universite_ouverte()
    assert (ev["title"], ev["date"], ev["time"]) == ("Démocratie : mode d'emploi", d.isoformat(), "17:00")


def test_wrong_events_already_published_are_withdrawn():
    """Sans cela, le report d'un passage à l'autre les garderait jusqu'à leur fausse date."""
    d = date.today() + timedelta(days=30)
    keep = scrape.new_event("Université PSL", "Les environnements face au numérique", d,
                            url="https://www.psl.eu/agenda-psl/les-environnements/")
    wrong = {**scrape.new_event("Université Paris Cité", "La vie sensible des plantes", d), "id": "f3d008baa9a6"}
    old_site = scrape.new_event("Université PSL", "Game Night au Campus", d, url="https://psl.eu/agenda/game-night-18")
    assert [e["title"] for e in scrape.finalize_events([keep, wrong, old_site])] == [keep["title"]]


def test_prairie_trainings_go_to_the_companies_view(monkeypatch):
    d = date.today() + timedelta(days=30)
    parts = "".join(f"<span>{p}</span>" for p in [f"{d:%b}", f"{d:%d}", str(d.year)] * 2)
    card = lambda t: (f'<li class="wp-block-post evenement"><div class="wp-pattern-event-card__dates">{parts}</div>'
                      f'<h3><a href="https://www.prairie-psai.fr/agenda/x{len(t)}/">{t}</a></h3><p>Site Cochin</p></li>')
    _pages(monkeypatch, {"https://www.prairie-psai.fr/agenda/": "<body>"
           + card("Formation qualifiante : Conduire un projet IA en santé") + card("Séminaire de l'institut") + "</body>"})
    assert [(e["title"], e.get("kind")) for e in scrape.scrape_prairie()] == [
        ("Formation qualifiante : Conduire un projet IA en santé", "pro"), ("Séminaire de l'institut", None)]


class _Json:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


def test_france_fintech_own_events_only(monkeypatch):
    d, asked = date.today() + timedelta(days=20), []
    ev = {"title": "[France FinTech] Club Métier | Conformité", "url": "https://francefintech.org/evenement/x/",
          "start_date": f"{d} 09:00:00", "end_date": f"{d} 10:00:00", "venue": {"venue": "En ligne"},
          "description": "[et_pb_section fb_built= »1″]<p>Cet événement est réservé aux membres de France FinTech</p>"}
    monkeypatch.setattr(scrape.requests, "get", lambda url, **k: asked.append(url) or _Json({"events": [ev]}))
    [got] = scrape.finalize_events(scrape.scrape_france_fintech())
    assert "categories=nos-evenements" in asked[0]     # les autres sont relayés d'organisateurs déjà lus
    assert (got["title"], got["time"], got["location"], got["kind"], got["source_type"], got["members"]) == (
        "Club Métier | Conformité", "09:00", "En ligne", "pro", "entreprise", True)


def test_openagenda_needs_the_private_key(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAGENDA_KEY", raising=False)
    monkeypatch.setattr(scrape, "OPENAGENDA_KEY_FILE", tmp_path / "absent.key")
    monkeypatch.setattr(scrape.requests, "get", lambda *a, **k: 1 / 0)
    assert scrape.scrape_openagenda() == []


def test_openagenda_reads_talks_and_never_shows_the_key(monkeypatch, tmp_path, capsys):
    d, key = date.today() + timedelta(days=20), "oa_pk_test"
    (tmp_path / "oa.key").write_text(key + "\r\n")
    monkeypatch.delenv("OPENAGENDA_KEY", raising=False)
    monkeypatch.setattr(scrape, "OPENAGENDA_KEY_FILE", tmp_path / "oa.key")
    monkeypatch.setattr(scrape, "OPENAGENDA_AGENDAS", {"ficepparis": "FICEP"})

    def event(slug, title, city="Paris", **more):
        return {"slug": slug, "title": title, "description": "Avec une historienne", "keywords": ["histoire"],
                "timings": [{"begin": f"{d}T19:00:00+0{2 if _summer(d) else 1}00", "end": f"{d}T20:30:00+0{2 if _summer(d) else 1}00"}],
                "location": {"name": "Institut hongrois", "address": "92 rue Bonaparte, 75006 Paris", "city": city,
                             "region": "Île-de-France" if city == "Paris" else "Occitanie"}, "status": 1, **more}
    pages = [{"events": [event("a", "Conférence : Budapest 1956"), event("b", "Concert de clôture"),
                         event("c", "Conférence à Toulouse", "Toulouse")], "after": [1, 2]},
             {"events": [event("d", "Rencontre annulée au dernier moment", status=6),
                         event("e", "Table ronde sur la traduction", attendanceMode=2)], "after": None}]
    calls = []

    def get(url, headers=None, params=None, **k):
        calls.append((url, headers, params))
        if url.endswith("/v2/agendas"):
            return _Json({"agendas": [{"uid": 42, "slug": "ficepparis"}]})
        return _Json(pages[1 if "after[]" in params else 0])
    monkeypatch.setattr(scrape.requests, "get", get)
    a, e = scrape.scrape_openagenda()
    assert (a["title"], a["date"], a["time"], a["end_time"], a["institution"], a["via"]) == (
        "Conférence : Budapest 1956", d.isoformat(), "19:00", "20:30", "FICEP", "OpenAgenda")
    assert a["url"] == "https://openagenda.com/ficepparis/events/a" and "OpenAgenda" in a["description"]
    assert e["location"] == "En ligne"
    assert all(h["key"] == key and key not in u and key not in str(p) for u, h, p in calls)
    assert key not in capsys.readouterr().out


def _summer(d):
    from zoneinfo import ZoneInfo
    return bool(datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo("Europe/Paris")).dst())


def test_paid_courses_are_not_announced_free():
    """Prix non indiqué : ni les formations professionnelles de Prairie, ni les
    cours du soir de PSL (« offres spéciales » pour ses étudiants) ne sont « Gratuit »."""
    d = date.today() + timedelta(days=30)
    pro = {**scrape.new_event("PR[AI]RIE", "Formation qualifiante : Conduire un projet IA", d), "kind": "pro"}
    soir = scrape.new_event("Université PSL", "Cours du soir – Les arts décoratifs au XIXe siècle", d)
    conf = scrape.new_event("Université PSL", "Les environnements face au numérique", d)
    assert [e.get("price") for e in scrape.finalize_events([pro, soir, conf])] == [None, None, "Gratuit"]
