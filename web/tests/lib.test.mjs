// `npm test` : filtres de l'agenda (espaces, nouveautés, sites sources), sans navigateur.
import test from "node:test";
import assert from "node:assert/strict";
import { EMPTY_FILTERS, TODAY, today, iso, addDays, matches, siteOf, siteNames, lastAdded, filtersFromURL, urlFromState } from "../src/lib.js";

const ago = n => iso(addDays(today, -n));
const ev = o => ({ id: "x", title: "T", institution: "Org", date: TODAY, source_type: "institution", url: "https://www.exemple.fr/a", added_at: ago(30), ...o });
const none = new Set();
const ok = (e, f) => matches(ev(e), { ...EMPTY_FILTERS, ...f }, none);
const at = (search, fn) => { globalThis.location = { search, pathname: "/" }; return fn(); };

test("les deux espaces ne se mélangent pas", () => {
  const pro = { kind: "pro", source_type: "entreprise" };
  assert.equal(ok({}, {}), true);
  assert.equal(ok(pro, {}), false);
  assert.equal(ok({}, { pro: true }), false);
  assert.equal(ok(pro, { pro: true }), true);
  // une recherche reste dans son espace
  assert.equal(ok({ ...pro, title: "VivaTech" }, { q: "vivatech" }), false);
  assert.equal(ok({ ...pro, title: "VivaTech" }, { q: "vivatech", pro: true }), true);
});

test("les favoris réunissent les deux espaces", () => {
  const favs = new Set(["x"]), f = { ...EMPTY_FILTERS, fav: true };
  assert.equal(matches(ev({ kind: "pro" }), f, favs), true);
  assert.equal(matches(ev({}), { ...f, pro: true }, favs), true);
});

test("soutenances et carrières restent masquées, sauf case cochée", () => {
  assert.equal(ok({ kind: "soutenance" }, {}), false);
  assert.equal(ok({ kind: "soutenance" }, { pro: true }), false);
  assert.equal(ok({ kind: "soutenance" }, { cat: new Set(["soutenance"]) }), true);
});

test("dernière mise à jour : le jour d'ajout le plus récent", () => {
  assert.equal(lastAdded([ev({ added_at: ago(3) }), ev({ added_at: ago(5) }), ev({ added_at: undefined })]), ago(3));
  assert.equal(lastAdded([]), "");
});

test("nouveautés : dernière mise à jour, ou 7 derniers jours", () => {
  const last = { when: "new", newDay: ago(3) }, week = { when: "newweek" };
  assert.equal(ok({ added_at: ago(3) }, last), true);
  assert.equal(ok({ added_at: ago(4) }, last), false);
  assert.equal(ok({ added_at: ago(6) }, week), true);
  assert.equal(ok({ added_at: ago(7) }, week), false);
  assert.equal(ok({ added_at: undefined }, week), false);
});

test("site source : nom de domaine, sans www ni variantes Luma", () => {
  assert.equal(siteOf(ev({ url: "https://www.psl.eu/agenda" })), "psl.eu");
  assert.equal(siteOf(ev({ url: "https://luma.com/x" })), "lu.ma");
  assert.equal(siteOf(ev({ url: "https://lu.ma/x" })), "lu.ma");
  assert.equal(siteOf(ev({ url: "pas une adresse" })), "");
  assert.equal(siteOf(ev({ url: "" })), "");
});

test("filtre par site source", () => {
  const e = { url: "https://www.prairie-psai.fr/agenda/1" };
  assert.equal(ok(e, { site: new Set(["prairie-psai.fr"]) }), true);
  assert.equal(ok(e, { site: new Set(["psl.eu"]) }), false);
});

test("nom d'un site : son organisateur s'il est seul ou presque, sinon l'adresse", () => {
  const many = (n, institution, url) => Array.from({ length: n }, () => ev({ institution, url }));
  const names = siteNames([...many(9, "Collège de France", "https://www.college-de-france.fr/a"), ...many(1, "Autre", "https://www.college-de-france.fr/b"),
    ...many(1, "Labo A", "https://indico.fr/a"), ...many(1, "Labo B", "https://indico.fr/b"), ...many(1, "Un hôte", "https://lu.ma/a")]);
  assert.equal(names.get("college-de-france.fr").name, "Collège de France");
  assert.equal(names.get("indico.fr").name, "indico.fr");
  assert.equal(names.get("lu.ma").name, "Luma");
  assert.deepEqual([...names.get("indico.fr").orgs].sort(), ["Labo A", "Labo B"]);
});

test("deux sites du même organisateur se distinguent par leur adresse", () => {
  const names = siteNames([ev({ institution: "ENS Paris", url: "https://www.ens.psl.eu/a" }), ev({ institution: "ENS Paris", url: "https://www.item.ens.fr/a" })]);
  assert.equal(names.get("ens.psl.eu").name, "ENS Paris (ens.psl.eu)");
  assert.equal(names.get("item.ens.fr").name, "ENS Paris (item.ens.fr)");
});

test("adresse ⇄ filtres", () => {
  const f = at("?pros=1&site=psl.eu,lu.ma&date=newweek", filtersFromURL).filters;
  assert.equal(f.pro, true);
  assert.equal(f.cat.size, 0);
  assert.deepEqual([...f.site], ["psl.eu", "lu.ma"]);
  const url = at("", () => urlFromState({ filters: f, view: "list", history: false, rawQ: "" }));
  assert.equal(new URLSearchParams(url).get("pros"), "1");
  assert.deepEqual([...at(url, filtersFromURL).filters.site], ["psl.eu", "lu.ma"]);
  assert.equal(at(url, filtersFromURL).filters.when, "newweek");
  // les anciens liens restent valides
  assert.equal(at("?date=new", filtersFromURL).filters.when, "new");
  assert.equal(at("?soutenances=1", filtersFromURL).filters.cat.has("soutenance"), true);
});
