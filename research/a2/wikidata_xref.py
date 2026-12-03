# For every FMA id in fma_map.json, ask Wikidata (CC0) for the item, TA98, TA2, UBERON ids, Latin + en label, enwiki title.
# Writes wd_xref.json. Read-only public SPARQL endpoint; no personal data sent.
import json, urllib.request, urllib.parse
m = json.load(open("fma_map.json"))
ids = sorted({x[3:] for v in m.values() if v for x in (v["fma"], v.get("generic_fma")) if x})
q = """SELECT ?fma ?item ?itemLabel ?ta98 ?ta2 ?uberon ?la ?wp WHERE {
 VALUES ?fma { %s } ?item wdt:P1402 ?fma .
 OPTIONAL { ?item wdt:P1323 ?ta98 } OPTIONAL { ?item wdt:P7173 ?ta2 } OPTIONAL { ?item wdt:P1554 ?uberon }
 OPTIONAL { ?item rdfs:label ?la FILTER(lang(?la)="la") }
 OPTIONAL { ?wp schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> }
 SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }""" % " ".join(f'"{i}"' for i in ids)
req = urllib.request.Request("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q),
                             headers={"User-Agent": "bones-viewer-research/0.1 (generic research script)"})
rows = json.load(urllib.request.urlopen(req, timeout=120))["results"]["bindings"]
out = {}
for r in rows:
    g = lambda k: r[k]["value"] if k in r else None
    out.setdefault("FMA" + g("fma"), {"item": g("item").rsplit("/", 1)[1], "en": g("itemLabel"), "ta98": g("ta98"),
                                      "ta2": g("ta2"), "uberon": g("uberon"), "la": g("la"), "enwiki": g("wp")})
json.dump(out, open("wd_xref.json", "w"), indent=1)
n = len(ids); f = lambda k: sum(1 for v in out.values() if v[k])
print(f"FMA ids {n}; on Wikidata {len(out)}; ta98 {f('ta98')}; ta2 {f('ta2')}; uberon {f('uberon')}; latin {f('la')}; enwiki {f('enwiki')}")
for k in ["FMA9611", "FMA12234", "FMA23709"]:
    print(k, out.get(k))
