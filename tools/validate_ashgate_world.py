# Standalone engine-agnostic 3D Seam Solver & Fractal Slice Balance Validator for Ashgate.
# Runs against canonical GamesOS/engine/lila-foundation/data/ashgate/ashgate-world.json
# (and verifies Firebird's local mirror matches byte-for-byte!).
#
# Usage: python tools/validate_ashgate_world.py
import collections
import hashlib
import json
import os
import sys

CANONICAL = r"D:\TE-Code\ProductOS\GamesOS\engine\lila-foundation\data\ashgate\ashgate-world.json"
MIRROR = r"D:\Phoenix\nix-code\games\firebird-ue\engine\Content\Firebird\Data\Ashgate\ashgate-world.json"
FACTIONS = r"D:\Phoenix\nix-code\games\firebird-ue\engine\Content\Firebird\Data\Ashgate\ashgate-factions.json"
FIRE_STATES = r"D:\Phoenix\nix-code\games\firebird-ue\engine\Content\Firebird\Data\Ashgate\ashgate-fire-states.json"


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def solve_gates(world, active_districts, active_strata, hour):
    """3D Seam Solver: decides Open vs Shut for every named gate in Ashgate."""
    active_d = set(active_districts)
    active_s = set(active_strata)
    result = {}
    for g in world["gates"]:
        gid = g["id"]
        a, b = g["from"], g["to"]
        both_in = (a in active_d) and (b in active_d)
        stratum_ok = (g["stratum"] in active_s) or (g.get("vertical") and len(active_s) > 1)
        hours = g.get("open_hours")
        hour_ok = (not hours) or (hour in hours)
        result[gid] = "open" if (both_in and stratum_ok and hour_ok) else "shut"
    return result


def check_connectivity(world, active_districts, gate_states):
    """BFS connectivity across active districts through Open gates."""
    active_d = list(active_districts)
    if len(active_d) <= 1:
        return True, []
    adj = collections.defaultdict(set)
    for g in world["gates"]:
        if gate_states.get(g["id"]) == "open" and g["from"] != g["to"]:
            adj[g["from"]].add(g["to"])
            adj[g["to"]].add(g["from"])
    seen = {active_d[0]}
    q = collections.deque([active_d[0]])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if nxt in active_d and nxt not in seen:
                seen.add(nxt)
                q.append(nxt)
    missing = [d for d in active_d if d not in seen]
    return len(missing) == 0, missing


def validate(world):
    checks = 0
    fails = []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append("FAIL " + msg)

    check(world.get("schema") == "gamesos/ashgate-world/v1", "schema == gamesos/ashgate-world/v1")
    by_id = {d["id"]: d for d in world["districts"]}
    check(len(by_id) >= 7, "at least 7 Ashgate districts defined")

    # Law checks on every district (Fractal Topology Laws 1-5)
    for d in world["districts"]:
        did = d["id"]
        check(d["internal_loops"] >= 2, f"district {did} has >= 2 internal loops (no dead-end trap when sealed)")
        check(bool(d.get("central_anchor")), f"district {did} declares a central sightline-breaker anchor")
        hc = d.get("hour_changes", {})
        check(all(h in hc for h in ("dawn", "day", "dusk", "night")), f"district {did} defines all 4 hours")
        if "day" in hc and "night" in hc:
            check(hc["day"]["route"] != hc["night"]["route"], f"district {did} changes >=1 route between day and night")
            check(hc["day"]["sightline"] != hc["night"]["sightline"], f"district {did} changes >=1 sightline between day and night")

    # Gate integrity
    gate_ids = set()
    for g in world["gates"]:
        gid = g["id"]
        check(gid not in gate_ids, f"unique gate id {gid}")
        gate_ids.add(gid)
        check(g["from"] in by_id and g["to"] in by_id, f"gate {gid} connects valid districts")

    # Validate every curated slice
    for s in world["slices"]:
        sid = s["id"]
        ds = s["districts"]
        strata = s["strata"]
        hour = s["hour"]
        check(all(d in by_id for d in ds), f"slice {sid} districts exist")
        gates = solve_gates(world, ds, strata, hour)
        ok_conn, missing = check_connectivity(world, ds, gates)
        check(ok_conn, f"slice {sid} fully connected across open gates (missing={missing})")
        # Ensure perimeter gates leading OUT of slice are all SHUT (zero leak into out-of-bounds!)
        leaks = [g["id"] for g in world["gates"] if ((g["from"] in ds) ^ (g["to"] in ds)) and gates[g["id"]] == "open"]
        check(len(leaks) == 0, f"slice {sid} seals all perimeter gates (leaks={leaks})")
        # Verify vertical hybrid slice actually opens vertical stairs!
        if "square" in ds and "central_station" in ds:
            check(gates["gate_square_subway_n"] == "open" and gates["gate_square_subway_s"] == "open",
                  f"slice {sid} opens grand surface-to-subway stair gates")
        if ds == ["central_station"] and hour == "day":
            check(gates["gate_subway_culvert_w"] == "shut" and gates["gate_subway_culvert_e"] == "shut",
                  f"slice {sid} keeps south culvert shut in day")
        if ds == ["central_station"] and hour == "night":
            check(gates["gate_subway_culvert_w"] == "open" and gates["gate_subway_culvert_e"] == "open",
                  f"slice {sid} unbars south culvert at night")

    # Verify every 1-district solo slice across all 4 hours seals cleanly with zero softlocks
    for did, d in by_id.items():
        for hour in ("dawn", "day", "dusk", "night"):
            gates = solve_gates(world, [did], d["strata"], hour)
            leaks = [g["id"] for g in world["gates"] if ((g["from"] == did) ^ (g["to"] == did)) and gates[g["id"]] == "open"]
            check(len(leaks) == 0, f"solo slice {did}@{hour} seals all perimeter portals")

    return checks, fails


def validate_factions(world, factions):
    checks = 0
    fails = []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append("FAIL " + msg)

    check(factions.get("schema") == "gamesos/ashgate-factions/v1", "factions schema == gamesos/ashgate-factions/v1")
    world_districts = {d["id"] for d in world["districts"]}
    quarters = factions.get("quarters", [])
    q_ids = {q["id"] for q in quarters}
    check(len(quarters) >= 8, f"at least 8 cultural quarters defined (got {len(quarters)})")

    seen_tints = set()
    for q in quarters:
        qid = q["id"]
        check(bool(q.get("street_gang", {}).get("id")), f"quarter {qid} has Tier-1 street gang")
        check(bool(q.get("syndicate", {}).get("id")), f"quarter {qid} has Tier-2 organized syndicate")
        check(bool(q.get("noble_house", {}).get("id")), f"quarter {qid} has Tier-3 noble house/patron")
        check(bool(q.get("rebuilder_sabotage")), f"quarter {qid} defines Rebuilder false-flag sabotage hook")
        check(bool(q.get("street_gang", {}).get("grudge_against_syndicate")), f"quarter {qid} defines intra-cultural gang-vs-syndicate tension")
        for did in q.get("districts", []):
            check(did in world_districts, f"quarter {qid} district {did} exists in ashgate-world.json")
        syn = q.get("syndicate", {})
        for r in syn.get("rivals", []):
            check(r in q_ids and r != qid, f"quarter {qid} rival {r} is a valid distinct quarter")
        for ally in syn.get("secret_deals", []):
            check(ally in q_ids and ally != qid, f"quarter {qid} secret deal {ally} is a valid distinct quarter")
        tint = tuple(round(c, 2) for c in q.get("coat_tint", []))
        check(len(tint) == 3 and tint not in seen_tints, f"quarter {qid} has unique 3-channel coat_tint")
        seen_tints.add(tint)

    for seam in factions.get("border_seams", []):
        bt = seam.get("between", [])
        check(len(bt) == 2 and bt[0] in q_ids and bt[1] in q_ids and bt[0] != bt[1],
              f"border seam {seam.get('id')} connects two distinct quarters")

    # Validate Phase B World Drama Director fields (CAMPAIGN_DESIGN.md §7.4-7.5)
    check(len(factions.get("civic_allies", [])) >= 4, "at least 4 civic_allies defined")
    ak = factions.get("subterranean_faction", {})
    check(ak.get("id") == "ant_kin" and bool(ak.get("alliance_reward")), "subterranean Ant-Kin faction defined")
    valid_rel_ids = q_ids | {"ant_kin"}
    for rel in factions.get("pairwise_relations", []):
        check(rel.get("a") in valid_rel_ids and rel.get("b") in valid_rel_ids and rel["a"] != rel["b"],
              f"pairwise relation {rel.get('a')} <-> {rel.get('b')} valid")
        check(-100 <= rel.get("score", 0) <= 100, f"pairwise score in [-100, 100] for {rel.get('a')} <-> {rel.get('b')}")
    for cl in factions.get("contract_links", []):
        check(cl.get("quarter") in q_ids, f"contract {cl.get('contract')} maps to valid quarter")

    # Validate Live Map Underworld Drama: convoy_routes & syndicate_offers
    convoys = factions.get("convoy_routes", [])
    check(len(convoys) >= 10, f"at least 10 Ashgate bridge/lane convoy_routes defined (got {len(convoys)})")
    seen_convoy_ids = set()
    for cr in convoys:
        cid = cr.get("id", "")
        check(bool(cid) and cid not in seen_convoy_ids, f"unique convoy_route id {cid}")
        seen_convoy_ids.add(cid)
        check(cr.get("district") in world_districts, f"convoy_route {cid} district {cr.get('district')} exists in ashgate-world.json")
        check(cr.get("quarter") in q_ids, f"convoy_route {cid} quarter {cr.get('quarter')} exists in ashgate-factions.json")
        check(cr.get("kind") in ("smuggler", "cartel"), f"convoy_route {cid} kind is smuggler or cartel")
        check(cr.get("faction_tier") in ("crew", "syndicate"), f"convoy_route {cid} faction_tier is crew or syndicate")
        check(bool(cr.get("map")) and bool(cr.get("route_name")) and bool(cr.get("cargo")), f"convoy_route {cid} has map, route_name & cargo")
        wps = cr.get("waypoints", [])
        check(len(wps) >= 2 and all(isinstance(p, list) and len(p) == 3 for p in wps), f"convoy_route {cid} has >= 2 valid 3D waypoints")
        check(cr.get("speed_cm_s", 0) >= 120, f"convoy_route {cid} has valid speed_cm_s >= 120")
        bt = cr.get("banner_tint", [])
        check(isinstance(bt, list) and len(bt) == 3, f"convoy_route {cid} has 3-channel banner_tint")

    offers = factions.get("syndicate_offers", [])
    check(len(offers) >= 5, f"at least 5 live mid-battle syndicate_offers defined (got {len(offers)})")
    valid_offer_kinds = {"safe_passage_bribe", "mercenary_flank", "black_market_drop", "antkin_truce", "grudge_ultimatum"}
    seen_offer_ids = set()
    for of in offers:
        oid = of.get("id", "")
        check(bool(oid) and oid not in seen_offer_ids, f"unique syndicate_offer id {oid}")
        seen_offer_ids.add(oid)
        check(of.get("kind") in valid_offer_kinds, f"syndicate_offer {oid} has valid kind")
        check(of.get("broker_quarter") in q_ids, f"syndicate_offer {oid} broker_quarter exists in ashgate-factions.json")
        check(bool(of.get("broker_name")) and bool(of.get("title")) and bool(of.get("pitch")), f"syndicate_offer {oid} has broker_name, title & pitch")
        check(bool(of.get("accept_tag")) and bool(of.get("decline_tag")), f"syndicate_offer {oid} has accept_tag & decline_tag")
        check(of.get("duration_sec", 0) >= 8, f"syndicate_offer {oid} duration_sec >= 8")

    return checks, fails


def validate_fire_states(world, factions, fire_states):
    checks = 0
    fails = []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append("FAIL " + msg)

    req_phases = ("intact", "burning", "charred", "rebuilt_plain", "restored_guild")
    check(fire_states.get("schema") == "gamesos/ashgate-fire-states/v1", "fire_states schema == gamesos/ashgate-fire-states/v1")
    check(tuple(fire_states.get("phases", [])) == req_phases, "fire_states declares exact 5 canonical phases")
    causes = set(fire_states.get("fire_causes", {}).keys())
    wall_types = set(fire_states.get("wall_story_types", {}).keys())
    check(len(causes) >= 4, "at least 4 fire_causes defined")
    check(len(wall_types) >= 6, "at least 6 wall_story_types defined")

    world_districts = {d["id"] for d in world["districts"]}
    q_ids = {q["id"] for q in (factions or {}).get("quarters", [])}
    valid_actors = q_ids | {"rebuilder", "ant_kin"}

    nodes = fire_states.get("fire_nodes", [])
    check(len(nodes) >= 6, f"at least 6 fire_nodes defined (got {len(nodes)})")
    seen_ids = set()
    for n in nodes:
        nid = n.get("id", "")
        check(bool(nid) and nid not in seen_ids, f"unique fire_node id {nid}")
        seen_ids.add(nid)
        check(n.get("district") in world_districts, f"fire_node {nid} district exists in ashgate-world.json")
        if q_ids:
            check(n.get("quarter") in q_ids, f"fire_node {nid} quarter exists in ashgate-factions.json")
        check(n.get("tag_prefix") == f"FBState:{nid}:", f"fire_node {nid} tag_prefix follows FBState:<id>:")
        check(n.get("story_cause") in causes, f"fire_node {nid} has valid story_cause")
        check(n.get("min_open_routes_during_fire", 0) >= 2, f"fire_node {nid} keeps >=2 open routes during fire")
        check(bool(n.get("extinguish_hook")), f"fire_node {nid} defines extinguish_hook")
        culprit = n.get("culprit_faction")
        framed = n.get("framed_faction")
        check(culprit in valid_actors and framed in valid_actors and culprit != framed,
              f"fire_node {nid} has distinct valid culprit ({culprit}) and framed ({framed}) factions")

        phases = n.get("phases", {})
        for p in req_phases:
            pd = phases.get(p, {})
            check(bool(pd.get("route_change")) and bool(pd.get("sightline_change")) and bool(pd.get("clue_text")),
                  f"fire_node {nid} phase {p} defines route_change, sightline_change & clue_text")
            ws = pd.get("wall_story", [])
            check(all(w in wall_types for w in ws), f"fire_node {nid} phase {p} wall_story types are valid")
        if all(p in phases for p in req_phases):
            check(len(phases["charred"].get("wall_story", [])) >= 1,
                  f"fire_node {nid} charred phase includes >=1 forensic wall_story clue")
            check(bool(phases["rebuilt_plain"].get("buried_stratum_link")),
                  f"fire_node {nid} rebuilt_plain phase defines True-Earth buried_stratum_link")
            check(phases["intact"]["route_change"] != phases["burning"]["route_change"]
                  and phases["intact"]["sightline_change"] != phases["burning"]["sightline_change"],
                  f"fire_node {nid} burning phase alters both route and sightline vs intact")
            check(phases["rebuilt_plain"]["route_change"] != phases["restored_guild"]["route_change"]
                  and phases["rebuilt_plain"]["sightline_change"] != phases["restored_guild"]["sightline_change"],
                  f"fire_node {nid} rebuilt_plain and restored_guild diverge in route and sightline")

    return checks, fails


def main():
    source_path = CANONICAL
    mirror_checked = False
    try:
        with open(CANONICAL, "r", encoding="utf-8") as f:
            world = json.load(f)
    except (OSError, PermissionError):
        if not os.path.exists(MIRROR):
            print("FAIL missing canonical and local mirror " + MIRROR)
            return 1
        source_path = MIRROR
        with open(MIRROR, "r", encoding="utf-8") as f:
            world = json.load(f)

    checks, fails = validate(world)
    factions = None
    if os.path.exists(FACTIONS):
        with open(FACTIONS, "r", encoding="utf-8") as f:
            factions = json.load(f)
        fc, ff = validate_factions(world, factions)
        checks += fc
        fails.extend(ff)
    if os.path.exists(FIRE_STATES):
        with open(FIRE_STATES, "r", encoding="utf-8") as f:
            fire_states = json.load(f)
        fsc, fsf = validate_fire_states(world, factions, fire_states)
        checks += fsc
        fails.extend(fsf)
    if source_path == CANONICAL:
        if os.path.exists(MIRROR):
            checks += 1
            mirror_checked = True
            if sha256(CANONICAL) != sha256(MIRROR):
                fails.append("FAIL mirror out of sync with canonical ashgate-world.json")
        else:
            checks += 1
            fails.append("FAIL missing Firebird mirror " + MIRROR)

    for line in fails[:25]:
        print(line)
    mode = "canonical+mirror" if mirror_checked else "local-mirror"
    print(f"ASHGATE_WORLD_VALIDATOR {'PASS' if not fails else 'FAIL'} {checks} checks, {len(fails)} failed ({len(world['districts'])} districts, {len(world['gates'])} gates, {len(world['slices'])} slices, {mode})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
