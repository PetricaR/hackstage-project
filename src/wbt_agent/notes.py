"""What a graph step read at each node ("found") and what it took from there into its result ("insight").

The UI shows these beside the node while it replays the step. They are written from the tool's own result,
not by a model, so they never say more than the agent was given. Romanian, as the rest of the UI.
"""
from __future__ import annotations

from typing import Any, Iterable

from wbt_agent.kg import KnowledgeGraph

Note = dict[str, Any]
MAX_STOPS = 6  # nodes the replay pauses at; the others can still be opened one by one
MAX_NAMES = 4


def _n(n: int, one: str, many: str) -> str:
    """Romanian count: 1 talent, 2 talente, 20 de talente."""
    if n == 1:
        return f"1 {one}"
    return f"{n} {'de ' if n and (n % 100 == 0 or n % 100 >= 20) else ''}{many}"


def _names(names: Iterable[str]) -> str:
    names = list(dict.fromkeys(names))
    rest = len(names) - MAX_NAMES
    return ", ".join(names[:MAX_NAMES]) + (f" și încă {rest}" if rest > 0 else "")


def _years(years: Iterable[int | None]) -> str:
    ys = sorted({y for y in years if y})
    if not ys:
        return "an necunoscut"
    return str(ys[0]) if len(ys) == 1 else f"{ys[0]}–{ys[-1]}"


def _followers(aud: dict | None) -> str | None:
    if not aud or not aud.get("followers"):
        return None
    n = aud["followers"]
    size = f"{n / 1e6:.1f} mil.".replace(".", ",", 1) if n >= 1e6 else f"{round(n / 1e3)} mii" if n >= 1e3 else str(n)
    return f"{size} urmăritori pe {(aud.get('platform') or 'social').capitalize()}"


def _past(ties: list[dict]) -> str:
    return _names(f"{t['brand']} ({_years(t['years'])})" for t in ties)


class _Notes:
    def __init__(self, kg: KnowledgeGraph):
        self.kg, self.notes = kg, {}

    def add(self, node_id: str | None, found: Iterable[str | None], insight: str | None = None) -> None:
        if node_id and node_id not in self.notes:
            self.notes[node_id] = {
                "name": self.kg.name(node_id),
                "type": self.kg.nodes.get(node_id, {}).get("type"),
                "found": [f for f in found if f],
                "insight": insight,
            }

    def pack(self, stops: Iterable[str | None]) -> dict[str, Any]:
        return {"notes": self.notes, "stops": [s for s in dict.fromkeys(stops) if s in self.notes][:MAX_STOPS]}


def brand_notes(kg: KnowledgeGraph, bid: str, filled: list[str]) -> dict[str, Any]:
    p, out = kg.props(bid), _Notes(kg)
    out.add(bid, [" · ".join(filter(None, [p.get("category"), p.get("subcategory")])), p.get("parent_group") and f"Grup: {p['parent_group']}"],
            f"A completat în brief: {' și '.join(filled)}" if filled else "Brandul din brief există în graf")
    return out.pack([bid])


def audit_notes(kg: KnowledgeGraph, res: dict[str, Any]) -> dict[str, Any]:
    out, brand, client = _Notes(kg), res["brand"], res["wbt_client"]
    out.add(
        res["brand_id"],
        [client and " ".join(filter(None, ["Apare drept client WBT", client["last_seen"] and f"(sursă din {client['last_seen']})"])),
         " · ".join(filter(None, [res["category"], res["subcategory"]])), res["group"] and f"Grup: {res['group']}",
         f"{_n(len(res['campaigns']), 'campanie proprie', 'campanii proprii')}, {_n(res['n_talents'], 'talent', 'talente')}"],
        f"{_n(res['n_wbt_talents'], 'talent din rosterul WBT a', 'talente din rosterul WBT au')} deja istoric cu brandul",
    )
    for c in res["campaigns"]:
        out.add(c["campaign_id"], [" · ".join(str(x) for x in (c["year"], c["format"]) if x), c["talents"] and f"Talente: {_names(c['talents'])}"],
                f"Campanie premiată: {c['recognition']}" if c["recognition"] else f"Intră în istoricul {brand}")
    for t in res["talents"]:
        out.add(t["talent_id"], [f"Colaborare cu {brand}: {_years(t['years'])}", "Legătură directă" if t["direct"] else "Legătură prin campanie"],
                "Cunoaște brandul și e în rosterul WBT" if t["wbt"] else "Cunoaște brandul, dar nu e în rosterul WBT")
    for a in res["agencies"]:
        on = [x for x in a["on"] if x != "client"]
        out.add(a["id"], [on and f"Creditată la: {_names(on)}", "client" in a["on"] and f"{brand} apare drept client"], f"Partener din trecutul {brand}")
    for f in res["festivals"]:
        out.add(f["id"], [f"Activare prin: {_names(f['via'])}"], f"{brand} a mai fost prezent aici")
    for c in res["competitors"]:
        out.add(c["brand_id"], [c["last_activity_year"] and f"Ultima activitate: {c['last_activity_year']}", _n(c["n_campaigns"], "campanie", "campanii"),
                                c["top_talents"] and f"Talente: {_names(c['top_talents'])}"],
                f"Competitor în {res['subcategory']}")
    first = [rows[0][key] for rows, key in ((res["campaigns"], "campaign_id"), (res["talents"], "talent_id"), (res["agencies"], "id"),
                                            (res["festivals"], "id"), (res["competitors"], "brand_id")) if rows]
    return out.pack([res["brand_id"], *first])


def influence_notes(kg: KnowledgeGraph, res: dict[str, Any]) -> dict[str, Any]:
    out, v, bid = _Notes(kg), res["vectors"], res.get("brand_id")
    field = res.get("subcategory") or res.get("category")
    if bid:
        out.add(bid, [" · ".join(filter(None, [res["category"], res["subcategory"]]))],
                f"Punctul de plecare: {_n(sum(map(len, v.values())), 'vector', 'vectori')} de influență în jur")
    for t in v["creatori_si_artisti"]:
        out.add(t["id"], [f"Scor de potrivire: {round(t['score'] * 100)} din 100", _followers(kg.audience(t["id"]))],
                f"Creator relevant pentru {field}" + (", din rosterul WBT" if t["wbt"] else ", din afara rosterului WBT"))
    for b in v["branduri_partenere"]:
        out.add(b["id"], [b["category"], f"Talente comune: {_names(b['via_talents'])}"],
                f"Posibil partener: {_n(len(b['via_talents']), 'talent comun', 'talente comune')}, altă subcategorie")
    for key, what in (("festivaluri_si_evenimente", "Loc de activare folosit în"), ("agentii", "Agenție cu experiență în")):
        for x in v[key]:
            out.add(x["id"], [f"Prin campaniile: {_names(x['via_brands'])}"], f"{what} {field}")
    return out.pack([bid, *[rows[i]["id"] for i in (0, 1) for rows in v.values() if len(rows) > i]])


def match_notes(kg: KnowledgeGraph, res: dict[str, Any]) -> dict[str, Any]:
    """`res` is the full result of kg.match_talents: each talent still has its list of brands."""
    out, bid = _Notes(kg), res.get("brand_id")
    excluded = res["excluded_conflicts"]
    if bid:
        out.add(bid, [" · ".join(filter(None, [res["category"], res["subcategory"]])), f"{_n(res['n_candidates'], 'talent evaluat', 'talente evaluate')}"],
                f"{_n(len(res['talents']), 'talent propus', 'talente propuse')}, {_n(len(excluded), 'exclus', 'excluse')} pentru conflict")
    linked: dict[str, list[str]] = {}
    for i, t in enumerate(res["talents"], 1):
        ex = t.get("exclusivity") or {}
        history, undated = ex.get("history") or [], ex.get("undated") or []
        out.add(t["talent_id"], [*[r[:1].upper() + r[1:] for r in t["reasons"]], _followers(t.get("audience"))],
                f"Propus pe locul {i}, scor {round(t['score'] * 100)} din 100"
                + (f". Exclusivitate neverificată: {_past(undated)}" if undated else "") + (f". Atenție, istoric cu {_past(history)}" if history else ""))
        for b in t["brands"]:
            linked.setdefault(b["brand_id"], []).append(t["name"])
    blocked: dict[str, list[str]] = {}
    for x in excluded:
        out.add(x["talent_id"], [f"A lucrat cu {_past(x['conflicts'])}"], f"Exclus: conflict cu {_names(c['brand'] for c in x['conflicts'])}")
        for c in x["conflicts"]:
            blocked.setdefault(c["brand_id"], []).append(x["name"])
    for b in dict.fromkeys([*blocked, *linked]):
        out.add(b, [kg.props(b).get("subcategory"), b in linked and f"A lucrat cu: {_names(linked[b])}"],
                f"Competitor: a dus la excluderea {_names(blocked[b])}" if b in blocked
                else f"A contat la potrivirea de categorie pentru {_n(len(set(linked[b])), 'talent propus', 'talente propuse')}")
    return out.pack([bid, *[t["talent_id"] for t in res["talents"][:3]], *[x["talent_id"] for x in excluded[:1]], *list(blocked)[:1]])


EXCLUSIVITY = ("conflict", "unverified", "warning", "ok")  # worst first


def exclusivity_notes(kg: KnowledgeGraph, res: dict[str, Any]) -> dict[str, Any]:
    out = _Notes(kg)
    rows = [r for r in res["results"] if r.get("talent_id")]
    count = {s: sum(r["status"] == s for r in rows) for s in EXCLUSIVITY}
    out.add(res["brand_id"], [res["subcategory"], f"{_n(len(rows), 'talent verificat', 'talente verificate')}"],
            f"{count['conflict']} în conflict, " + (f"{count['unverified']} de verificat, " if count["unverified"] else "") + f"{count['warning']} cu atenționare, {count['ok']} fără probleme")
    rivals: dict[str, list[str]] = {}
    for r in rows:
        older = [c for c in r["older_or_same_group"] if not c.get("same_group")]
        out.add(
            r["talent_id"],
            [r["conflicts"] and f"Recent cu un competitor: {_past(r['conflicts'])}",
             r["undated"] and f"Cu un competitor, fără dată în graf: {_past(r['undated'])}", older and f"În trecut cu un competitor: {_past(older)}",
             not r["conflicts"] and not r["undated"] and not older and "Nicio colaborare cu un competitor în graf"],
            {"conflict": "Conflict de exclusivitate", "unverified": "Neverificat: confirmă data colaborării înainte să îl propui", "warning": "Se poate, dar verifică istoricul în contract", "ok": "Fără conflict în graf"}[r["status"]],
        )
        for c in [*r["conflicts"], *r["undated"], *older]:
            rivals.setdefault(c["brand_id"], []).append(f"{r['talent']} ({_years(c['years'])})")
    for b, who in rivals.items():
        out.add(b, [f"A lucrat cu: {_names(who)}"], f"Competitor al {res['brand']} în {res['subcategory']}")
    order = sorted(rows, key=lambda r: EXCLUSIVITY.index(r["status"]))
    return out.pack([res["brand_id"], *[r["talent_id"] for r in order[:4]], *rivals])


def profile_notes(kg: KnowledgeGraph, res: dict[str, Any]) -> dict[str, Any]:
    out = _Notes(kg)
    out.add(
        res["talent_id"],
        [_followers(res["audience"]), res["label"] and f"Label: {res['label']}", res["pagerank_rank"] and f"Locul {res['pagerank_rank']} ca influență în graf (PageRank)",
         f"{_n(len(res['brands']), 'brand', 'branduri')}, {_n(len(res['campaigns']), 'campanie', 'campanii')}"],
        "În rosterul WBT" if res["wbt"] else "Nu e în rosterul WBT",
    )
    for b in res["brands"]:
        out.add(b["brand_id"], [" · ".join(filter(None, [b["category"], b["subcategory"]])), f"Colaborare: {_years(b['years'])}"],
                f"Experiență {'directă ' if b['direct'] else ''}în {b['subcategory'] or b['category'] or 'alt domeniu'}")
    return out.pack([res["talent_id"], *[b["brand_id"] for b in res["brands"][:4]]])


_ROLE = {
    "FOR_BRAND": "Brandul campaniei", "PARTICIPATED_IN": "Talent în campanie", "CREDITED_ON": "Creditat la campanie",
    "ACTIVATED_AT": "Loc de activare", "WON_AWARD": "Premiu câștigat", "PART_OF_CAMPAIGN": "Conținut din campanie", "USED_IN": "Piesă folosită în campanie",
}


def campaign_notes(kg: KnowledgeGraph, cid: str) -> dict[str, Any]:
    out, p = _Notes(kg), kg.props(cid)
    links = [(e["o"], e) for e in kg.out[cid]] + [(e["s"], e) for e in kg.inn[cid]]
    by_role: dict[str, list[str]] = {}
    for other, e in links:
        by_role.setdefault(e["pred"], []).append(other)
    talents = [kg.name(t) for t in by_role.get("PARTICIPATED_IN", [])]
    out.add(cid, [" · ".join(str(x) for x in (p.get("year"), p.get("format")) if x), talents and f"Talente: {_names(talents)}"],
            p.get("recognition") and f"Recunoaștere: {p['recognition']}")
    for other, e in links:
        if e["pred"] in _ROLE:
            o = kg.props(other)
            views = o.get("views")
            out.add(other, [_ROLE[e["pred"]], o.get("subcategory") or o.get("format"), views and f"{views:,} vizualizări".replace(",", ".")])
    return out.pack([cid, *[by_role[r][0] for r in _ROLE if r in by_role]])


def shortlist_notes(kg: KnowledgeGraph, bid: str | None, ids: list[str]) -> dict[str, Any]:
    out = _Notes(kg)
    for i, tid in enumerate(ids, 1):
        out.add(tid, [_followers(kg.audience(tid)), "În rosterul WBT" if tid in kg.wbt_roster else "Nu e în rosterul WBT"], f"Ales pe locul {i} în shortlist")
    if bid:
        out.add(bid, [kg.props(bid).get("subcategory")], f"{_n(len(ids), 'talent merge', 'talente merg')} mai departe în strategie")
    return out.pack([*ids, bid])
