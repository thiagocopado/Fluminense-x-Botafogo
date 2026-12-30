import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
import urllib.request
import urllib.error

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"
DATA_FILE = "dados.json"

LEAGUES = [
    ("bra.1", "brasileirao"),
    ("conmebol.libertadores", "libertadores"),
    ("conmebol.sudamericana", "sulamericana"),
    ("bra.copa_do_brazil", "copa_do_brasil"),
    ("bra.camp.carioca", "carioca"),
]

COMP_LABELS = {
    "brasileirao": "Brasileirão",
    "libertadores": "Libertadores",
    "sulamericana": "Sul-Americana",
    "copa_do_brasil": "Copa do Brasil",
    "carioca": "Carioca",
}

CUP_COMPS = ("libertadores", "sulamericana", "copa_do_brasil")

PHASE_METRIC_MAP = {
    ("libertadores", "8"): "lib_8",
    ("libertadores", "4"): "lib_4",
    ("libertadores", "2"): "lib_2",
    ("libertadores", "fin"): "lib_fin",
    ("copa_do_brasil", "8"): "cdb_8",
    ("copa_do_brasil", "4"): "cdb_4",
    ("copa_do_brasil", "2"): "cdb_2",
    ("copa_do_brasil", "fin"): "cdb_fin",
    ("sulamericana", "8"): "sula_8",
    ("sulamericana", "4"): "sula_4",
    ("sulamericana", "2"): "sula_2",
    ("sulamericana", "fin"): "sula_fin",
}

BRT = timezone(timedelta(hours=-3))


def norm(text):
    if not text:
        return ""
    return "".join(
        c for c in unicodedata.normalize("NFD", text.lower())
        if unicodedata.category(c) != "Mn"
    )


def identify_club(team_obj):
    name = norm(team_obj.get("displayName") or team_obj.get("name") or "")
    short = norm(team_obj.get("shortDisplayName") or "")
    full = f"{name} {short}"

    if "fluminense" in full and not any(x in full for x in ("-pi", " pi", "feira")):
        return "flu"
    if "botafogo" in full and not any(x in full for x in ("-sp", " sp", "-pb", " pb", "ribeir", "paraib")):
        return "bota"
    return None


def extract_stage_text(ev, comp):
    parts = []
    for note in comp.get("notes") or []:
        if isinstance(note, dict):
            parts.append(note.get("headline") or "")
            parts.append(note.get("text") or "")

    comp_type_obj = comp.get("type") or {}
    parts.append(comp_type_obj.get("text") or "")

    series_obj = comp.get("series") or {}
    parts.append(series_obj.get("title") or "")
    parts.append(series_obj.get("summary") or "")

    season_obj = ev.get("season") or {}
    parts.append(season_obj.get("slug") or "")

    week_obj = ev.get("week") or {}
    if isinstance(week_obj, dict):
        parts.append(week_obj.get("text") or "")

    return " | ".join(str(p) for p in parts if p)


def detect_knockout_phase(stage_text):
    if not stage_text:
        return None
    if any(k in stage_text for k in ("semifinal", "semi-final", "semi final", "semifinais")):
        return "2"
    if any(k in stage_text for k in ("quarterfinal", "quarter-final", "quarter final", "quartas", "cuartos")):
        return "4"
    if any(k in stage_text for k in ("round of 16", "last 16", "oitavas", "octavos")):
        return "8"
    if re.search(r"\bfinals?\b", stage_text):
        return "fin"
    return None


def espn_get(league_slug, date_str):
    url = f"{BASE_URL}/{league_slug}/scoreboard?dates={date_str}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
            "Origin": "https://www.espn.com.br",
            "Referer": "https://www.espn.com.br/",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"Aviso HTTP {e.code} em {league_slug} ({date_str})")
        return {}
    except Exception as e:
        print(f"Aviso de rede em {league_slug} ({date_str}): {e}")
        return {}


def get_metric(dados, metric_id):
    for m in dados["metrics"]:
        if m["id"] == metric_id:
            return m
    return None


def parse_iso(dt_str):
    return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))


def format_sg(sg):
    return f"+{sg}" if sg > 0 else str(sg)


def append_year_str(current, year_str):
    if not current or current.strip() in ("—", "-"):
        return year_str
    if re.search(rf"\b{re.escape(year_str)}\b", current):
        return current
    return f"{current}, {year_str}"


def sync_pontos_corridos_cards(dados):
    pc = dados["pontos_corridos"]
    flu = pc["flu"]
    bota = pc["bota"]

    m_pts = get_metric(dados, "pts_pc")
    if m_pts:
        m_pts["flu"] = flu["pts"]
        m_pts["bota"] = bota["pts"]
        m_pts["noteF"] = f'{flu["j"]}J • {flu["v"]}V • {flu["e"]}E • {flu["d"]}D (+2 STJD 03)'
        m_pts["noteB"] = f'{bota["j"]}J • {bota["v"]}V • {bota["e"]}E • {bota["d"]}D'

    m_gp = get_metric(dados, "gp_pc")
    if m_gp:
        sg_f = flu["gp"] - flu["gc"]
        sg_b = bota["gp"] - bota["gc"]
        m_gp["flu"] = flu["gp"]
        m_gp["bota"] = bota["gp"]
        m_gp["noteF"] = f'GS: {flu["gc"]} • SG: {format_sg(sg_f)}'
        m_gp["noteB"] = f'GS: {bota["gc"]} • SG: {format_sg(sg_b)}'


def sync_cdb_pct(dados):
    m_jog = get_metric(dados, "cdb_jog")
    m_vit = get_metric(dados, "cdb_vit")
    if m_jog and m_vit:
        if m_jog["flu"] > 0:
            pct_f = (m_vit["flu"] / m_jog["flu"]) * 100
            m_vit["noteF"] = f"{pct_f:.2f}%".replace(".", ",")
        if m_jog["bota"] > 0:
            pct_b = (m_vit["bota"] / m_jog["bota"]) * 100
            m_vit["noteB"] = f"{pct_b:.2f}%".replace(".", ",")


def sync_cdb_phase_pct(dados):
    m_part = get_metric(dados, "cdb_part")
    if not m_part:
        return

    for mid in ("cdb_8", "cdb_4", "cdb_2", "cdb_fin"):
        m = get_metric(dados, mid)
        if not m:
            continue
        for club_key, note_key in (("flu", "noteF"), ("bota", "noteB")):
            part = m_part.get(club_key, 0)
            if part <= 0:
                continue
            pct = (m[club_key] / part) * 100
            pct_str = f"{pct:.1f}%".replace(".", ",")
            base_note = f"{pct_str} ({part} participações)"

            existing = m.get(note_key, "")
            if mid == "cdb_fin" and "•" in existing:
                anos_parte = existing.split("•", 1)[1].strip()
                m[note_key] = f"{base_note} • {anos_parte}"
            else:
                m[note_key] = base_note


def sync_classico_cards(dados):
    rec = dados["classico_recortes"]
    mapping = [
        ("cl_vit", rec["geral"]["flu"], rec["geral"]["bota"]),
        ("cl_gols", rec["geral"]["gf"], rec["geral"]["gb"]),
        ("cl_car", rec["carioca"]["flu"], rec["carioca"]["bota"]),
        ("cl_br", rec["brasileirao"]["flu"], rec["brasileirao"]["bota"]),
        ("cl_mar", rec["maracana"]["flu"], rec["maracana"]["bota"]),
        ("cl_eng", rec["engenhao"]["flu"], rec["engenhao"]["bota"]),
    ]
    for metric_id, val_f, val_b in mapping:
        m = get_metric(dados, metric_id)
        if m:
            m["flu"] = val_f
            m["bota"] = val_b


def update_classico_bucket(bucket, gf, gb):
    bucket["jogos"] += 1
    bucket["gf"] += gf
    bucket["gb"] += gb
    if gf > gb:
        bucket["flu"] += 1
    elif gb > gf:
        bucket["bota"] += 1
    else:
        bucket["emp"] += 1


def process_team_match(dados, match, club_key):
    is_home = match["home_club"] == club_key
    gf = match["home_goals"] if is_home else match["away_goals"]
    gc = match["away_goals"] if is_home else match["home_goals"]
    won = gf > gc
    drew = gf == gc
    lost = gf < gc

    comp = match["comp_type"]

    if comp == "brasileirao":
        pc = dados["pontos_corridos"][club_key]
        pts_add = 3 if won else (1 if drew else 0)
        pc["j"] += 1
        pc["v"] += 1 if won else 0
        pc["e"] += 1 if drew else 0
        pc["d"] += 1 if lost else 0
        pc["pts"] += pts_add
        pc["gp"] += gf
        pc["gc"] += gc

        m_71 = get_metric(dados, "pts_unif71")
        if m_71:
            m_71[club_key] += pts_add

    elif comp == "libertadores":
        for mid, inc in [
            ("lib_jog", 1),
            ("lib_vit", 1 if won else 0),
            ("lib_fora", 1 if (won and not is_home) else 0),
            ("lib_gols", gf),
        ]:
            m = get_metric(dados, mid)
            if m and inc:
                m[club_key] += inc

    elif comp == "copa_do_brasil":
        for mid, inc in [
            ("cdb_jog", 1),
            ("cdb_vit", 1 if won else 0),
            ("cdb_gols", gf),
        ]:
            m = get_metric(dados, mid)
            if m and inc:
                m[club_key] += inc


def process_knockout_phase(dados, match, club_key, fases_processadas):
    phase = match.get("phase")
    if not phase:
        return

    metric_id = PHASE_METRIC_MAP.get((match["comp_type"], phase))
    if not metric_id:
        return

    year_str = str(match["dt"].astimezone(BRT).year)
    phase_key = f'{match["comp_type"]}_{phase}_{year_str}_{club_key}'
    if phase_key in fases_processadas:
        return

    m = get_metric(dados, metric_id)
    if not m:
        return

    years_key = "yearsF" if club_key == "flu" else "yearsB"
    note_key = "noteF" if club_key == "flu" else "noteB"

    # Trava extra: se o ano já consta na lista do quesito, apenas marca como processado
    existing_ref = m.get(years_key) or m.get(note_key) or ""
    if re.search(rf"\b{re.escape(year_str)}\b", existing_ref):
        fases_processadas.add(phase_key)
        return

    m[club_key] += 1

    if years_key in m:
        m[years_key] = append_year_str(m[years_key], year_str)
    elif metric_id == "lib_fin":
        m[note_key] = append_year_str(m.get(note_key, ""), year_str)
    elif metric_id == "cdb_fin":
        existing_note = m.get(note_key, "")
        if "•" in existing_note:
            prefixo, anos = existing_note.split("•", 1)
            m[note_key] = f"{prefixo.strip()} • {append_year_str(anos.strip(), year_str)}"
        else:
            m[note_key] = append_year_str(existing_note, year_str)

    fases_processadas.add(phase_key)
    print(f"Fase registrada [{phase_key}] -> {metric_id} ({club_key}): {m[club_key]}")


def process_classico(dados, match):
    gf = match["home_goals"] if match["home_club"] == "flu" else match["away_goals"]
    gb = match["away_goals"] if match["home_club"] == "flu" else match["home_goals"]

    rec = dados["classico_recortes"]
    update_classico_bucket(rec["geral"], gf, gb)

    if match["comp_type"] == "brasileirao":
        update_classico_bucket(rec["brasileirao"], gf, gb)
    elif match["comp_type"] == "carioca":
        update_classico_bucket(rec["carioca"], gf, gb)

    venue = norm(match["venue"])
    if "maracan" in venue:
        update_classico_bucket(rec["maracana"], gf, gb)
    elif "nilton santos" in venue or "engenh" in venue:
        update_classico_bucket(rec["engenhao"], gf, gb)

    dt_brt = match["dt"].astimezone(BRT)
    data_str = dt_brt.strftime("%d/%m/%Y")
    comp_nome = COMP_LABELS.get(match["comp_type"], match["comp_type"].title())
    comp_str = f"{comp_nome} {dt_brt.year}"

    home_label = "Fluminense" if match["home_club"] == "flu" else "Botafogo"
    away_label = "Botafogo" if match["home_club"] == "flu" else "Fluminense"
    placar_str = f'{home_label} {match["home_goals"]} x {match["away_goals"]} {away_label}'

    win_str = "flu" if gf > gb else ("bota" if gb > gf else "emp")
    novo_item = {
        "data": data_str,
        "comp": comp_str,
        "placar": placar_str,
        "win": win_str,
    }

    lista = dados.setdefault("ultimos_classicos", [])
    if not any(x.get("data") == data_str and x.get("placar") == placar_str for x in lista):
        lista.insert(0, novo_item)
        dados["ultimos_classicos"] = lista[:5]


def build_dates(start_dt, end_dt):
    dates = []
    cur = start_dt.date()
    end_d = end_dt.date()
    while cur <= end_d:
        dates.append(cur.strftime("%Y%m%d"))
        cur += timedelta(days=1)
    return dates


def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        dados = json.load(f)

    last_iso = dados.get("ultimo_jogo_processado_iso", "2026-11-26T12:00:00-03:00")
    last_dt = parse_iso(last_iso)
    processed = set(str(x) for x in dados.get("ids_processados", []))
    fases_processadas = set(str(x) for x in dados.get("fases_processadas", []))

    now_utc = datetime.now(timezone.utc)
    dates = build_dates(last_dt, now_utc)
    print(f"Corte atual: {last_iso} | Dias consultados: {dates}")

    found_matches = {}

    for league_slug, comp_type in LEAGUES:
        total_events = 0
        for d_str in dates:
            res = espn_get(league_slug, d_str)
            events = res.get("events", [])
            total_events += len(events)

            for ev in events:
                ev_id = f"espn_{ev.get('id')}"
                if ev_id in processed:
                    continue

                comps = ev.get("competitions") or []
                if not comps:
                    continue
                comp = comps[0]

                status_type = (comp.get("status") or {}).get("type") or {}
                if not status_type.get("completed"):
                    continue

                ev_date_str = ev.get("date")
                if not ev_date_str:
                    continue
                ev_dt = parse_iso(ev_date_str)
                if ev_dt <= last_dt:
                    continue

                competitors = comp.get("competitors") or []
                home = next((c for c in competitors if c.get("homeAway") == "home"), None)
                away = next((c for c in competitors if c.get("homeAway") == "away"), None)
                if not home or not away:
                    continue

                home_club = identify_club(home.get("team") or {})
                away_club = identify_club(away.get("team") or {})
                if not home_club and not away_club:
                    continue

                try:
                    home_goals = int(home.get("score"))
                    away_goals = int(away.get("score"))
                except (TypeError, ValueError):
                    continue

                raw_stage_text = extract_stage_text(ev, comp)
                phase = detect_knockout_phase(norm(raw_stage_text))

                found_matches[ev_id] = {
                    "id": ev_id,
                    "dt": ev_dt,
                    "comp_type": comp_type,
                    "league_name": league_slug,
                    "home_name": (home.get("team") or {}).get("displayName", ""),
                    "away_name": (away.get("team") or {}).get("displayName", ""),
                    "home_club": home_club,
                    "away_club": away_club,
                    "home_goals": home_goals,
                    "away_goals": away_goals,
                    "venue": (comp.get("venue") or {}).get("fullName", ""),
                    "raw_stage_text": raw_stage_text,
                    "phase": phase,
                }

        print(f"ESPN {league_slug}: {total_events} evento(s) no período")

    if not found_matches:
        print("Nenhum jogo novo finalizado desde a última atualização.")
        return

    sorted_matches = sorted(found_matches.values(), key=lambda x: x["dt"])
    max_dt = last_dt

    for m in sorted_matches:
        if m["home_club"] == "flu" or m["away_club"] == "flu":
            process_team_match(dados, m, "flu")
            process_knockout_phase(dados, m, "flu", fases_processadas)
        if m["home_club"] == "bota" or m["away_club"] == "bota":
            process_team_match(dados, m, "bota")
            process_knockout_phase(dados, m, "bota", fases_processadas)
        if {m["home_club"], m["away_club"]} == {"flu", "bota"}:
            process_classico(dados, m)

        processed.add(m["id"])
        if m["dt"] > max_dt:
            max_dt = m["dt"]

        if m["comp_type"] in CUP_COMPS:
            fase_info = f' | fase={m["phase"]}' if m["phase"] else " | fase=não detectada"
            print(
                f'Processado [{m["id"]}] ({m["comp_type"]}{fase_info}): '
                f'{m["home_name"]} {m["home_goals"]} x {m["away_goals"]} {m["away_name"]}'
            )
            bruto = m["raw_stage_text"] or "(vazio)"
            print(f'   ↳ Texto bruto da fase (ESPN): {bruto}')
        else:
            print(
                f'Processado [{m["id"]}] ({m["comp_type"]}): '
                f'{m["home_name"]} {m["home_goals"]} x {m["away_goals"]} {m["away_name"]}'
            )

    sync_pontos_corridos_cards(dados)
    sync_cdb_pct(dados)
    sync_cdb_phase_pct(dados)
    sync_classico_cards(dados)

    dados["ids_processados"] = sorted(processed)
    if fases_processadas or "fases_processadas" in dados:
        dados["fases_processadas"] = sorted(fases_processadas)
    dados["ultimo_jogo_processado_iso"] = max_dt.astimezone(BRT).isoformat()
    dados["ultima_atualizacao"] = datetime.now(BRT).strftime("%d/%m/%Y")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

    print(f"Atualização concluída! {len(sorted_matches)} jogo(s) somado(s).")


if __name__ == "__main__":
    main()
