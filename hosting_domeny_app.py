import copy
import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_FILE = Path(__file__).with_name("hosting_domeny_data.json")
TRANSFER_CSV = Path("/Users/andreahudikova/Downloads/Převod webů na nové servery 2025 - List 2.csv")
DOMENY_CSV = Path("/Users/andreahudikova/Downloads/ShopUp - databáze hostingů a domén - domény.csv")


def mk_service():
    return {
        "spravujeme": False,
        "poskytovatel": "",
        "prijata": {
            "cena": 0,
            "perioda": "ročně",
            "datumSplatnosti": "",
            "zaplaceno": False,
            "zaplacenoKdy": None,
        },
        "vydana": {
            "cena": 0,
            "perioda": "ročně",
            "fakturujeme": True,
            "sablona": "",
            "odeslanoDatum": None,
            "zaplaceno": False,
            "zaplacenoKdy": None,
        },
    }


def default_data():
    return [
        {
            "id": "1",
            "klient": "Demo klient s.r.o.",
            "web": "demo-klient.cz",
            "kontakt": "info@demo-klient.cz",
            "aktivni": True,
            "poznamka": "Dlouhodobý klient",
            "hosting": {
                "spravujeme": True,
                "poskytovatel": "Wedos",
                "prijata": {
                    "cena": 900,
                    "perioda": "ročně",
                    "datumSplatnosti": "2026-06-15",
                    "zaplaceno": True,
                    "zaplacenoKdy": "2026-06-10",
                },
                "vydana": {
                    "cena": 1200,
                    "perioda": "ročně",
                    "fakturujeme": True,
                    "sablona": "https://caflou.cz/sablona/1",
                    "odeslanoDatum": "2026-01-10",
                    "zaplaceno": True,
                    "zaplacenoKdy": "2026-01-20",
                },
            },
            "domena": {
                "spravujeme": True,
                "poskytovatel": "Subreg.cz",
                "prijata": {
                    "cena": 220,
                    "perioda": "ročně",
                    "datumSplatnosti": "2026-03-20",
                    "zaplaceno": False,
                    "zaplacenoKdy": None,
                },
                "vydana": {
                    "cena": 350,
                    "perioda": "ročně",
                    "fakturujeme": True,
                    "sablona": "https://caflou.cz/sablona/2",
                    "odeslanoDatum": None,
                    "zaplaceno": False,
                    "zaplacenoKdy": None,
                },
            },
        },
        {
            "id": "2",
            "klient": "Nový web Praha",
            "web": "novyweb-praha.cz",
            "kontakt": "novyweb@example.cz",
            "aktivni": True,
            "poznamka": "",
            "hosting": {
                "spravujeme": False,
                "poskytovatel": "",
                "prijata": {
                    "cena": 0,
                    "perioda": "ročně",
                    "datumSplatnosti": "",
                    "zaplaceno": False,
                    "zaplacenoKdy": None,
                },
                "vydana": {
                    "cena": 0,
                    "perioda": "ročně",
                    "fakturujeme": False,
                    "sablona": "",
                    "odeslanoDatum": None,
                    "zaplaceno": False,
                    "zaplacenoKdy": None,
                },
            },
            "domena": {
                "spravujeme": True,
                "poskytovatel": "Subreg.cz",
                "prijata": {
                    "cena": 210,
                    "perioda": "ročně",
                    "datumSplatnosti": "2026-04-05",
                    "zaplaceno": True,
                    "zaplacenoKdy": "2026-03-28",
                },
                "vydana": {
                    "cena": 280,
                    "perioda": "ročně",
                    "fakturujeme": True,
                    "sablona": "https://caflou.cz/sablona/3",
                    "odeslanoDatum": "2026-02-01",
                    "zaplaceno": False,
                    "zaplacenoKdy": None,
                },
            },
        },
    ]


def normalize_domain(raw):
    if raw is None or pd.isna(raw):
        return ""
    domain = str(raw).strip().lower()
    if domain in {"", "nan", "none"}:
        return ""
    domain = domain.replace("http://", "").replace("https://", "")
    domain = domain.split("/", 1)[0]
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def bool_from_cz(v):
    s = str(v).strip().lower()
    return s in {"ano", "yes", "true", "1"}


def period_from_freq(freq_value):
    s = str(freq_value).strip().lower()
    if "měs" in s:
        return "měsíčně"
    if "čtvrt" in s:
        return "čtvrtletně"
    return "ročně"


def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def parse_cz_date(value):
    raw = clean_text(value)
    if not raw:
        return None
    m = raw.replace(" ", "")
    parts = m.split(".")
    parts = [p for p in parts if p]
    if len(parts) < 2:
        return None
    try:
        day = int(parts[0])
        month = int(parts[1])
        year = int(parts[2]) if len(parts) >= 3 else date.today().year
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def load_records_from_source_csvs():
    transfer_df = pd.read_csv(TRANSFER_CSV)
    domeny_df = pd.read_csv(DOMENY_CSV)

    domain_meta = {}
    for _, row in domeny_df.iterrows():
        domain = normalize_domain(row.get("doména"))
        if not domain:
            continue
        domain_meta[domain] = {
            "firma": clean_text(row.get("Firma")),
            "sablona": clean_text(row.get("šablona k FAV")),
            "frekvence": period_from_freq(row.get("frekvence")),
            "datum_vystaveni": parse_cz_date(row.get("datum vystaení")),
        }

    records_by_domain = {}
    records = []
    for idx, row in transfer_df.iterrows():
        domain = normalize_domain(row.get("ph"))
        if not domain:
            continue

        meta = domain_meta.get(domain, {})
        klient = meta.get("firma") or ""
        hosting_active = bool_from_cz(row.get("Hosting aktivní (fakturujeme)"))
        domena_active = bool_from_cz(row.get("Doména / DNS ve správě"))
        provider = "ShopUp infrastruktura"
        note_parts = [
            f"Technologie: {clean_text(row.get('Technologie'))}" if clean_text(row.get("Technologie")) else "",
            f"PM: {clean_text(row.get('PM'))}" if clean_text(row.get("PM")) else "",
            f"Stav: {clean_text(row.get('Stav'))}" if clean_text(row.get("Stav")) else "",
        ]
        period = meta.get("frekvence", "ročně")
        sablona = meta.get("sablona", "")

        hosting = mk_service()
        hosting["spravujeme"] = hosting_active
        hosting["poskytovatel"] = provider if hosting_active else ""
        hosting["vydana"]["fakturujeme"] = hosting_active
        hosting["vydana"]["sablona"] = sablona
        hosting["prijata"]["perioda"] = period
        hosting["vydana"]["perioda"] = period

        domena = mk_service()
        domena["spravujeme"] = domena_active
        domena["poskytovatel"] = "Subreg.cz" if domena_active else ""
        domena["vydana"]["fakturujeme"] = domena_active or bool(sablona)
        domena["vydana"]["sablona"] = sablona
        domena["vydana"]["odeslanoDatum"] = meta.get("datum_vystaveni")
        domena["prijata"]["perioda"] = period
        domena["vydana"]["perioda"] = period

        record = {
            "id": f"src-{idx + 1}",
            "klient": klient,
            "web": domain,
            "kontakt": "",
            "aktivni": hosting_active or domena_active,
            "poznamka": " | ".join([p for p in note_parts if p]),
            "hosting": hosting,
            "domena": domena,
        }
        records.append(record)
        records_by_domain[domain] = record

    next_id = len(records) + 1
    for domain, meta in domain_meta.items():
        if domain in records_by_domain:
            continue
        only_domain = {
            "id": f"src-{next_id}",
            "klient": meta.get("firma") or "",
            "web": domain,
            "kontakt": "",
            "aktivni": True,
            "poznamka": "Doplněno z doménového CSV",
            "hosting": mk_service(),
            "domena": mk_service(),
        }
        only_domain["domena"]["spravujeme"] = True
        only_domain["domena"]["poskytovatel"] = "Subreg.cz"
        only_domain["domena"]["vydana"]["fakturujeme"] = True
        only_domain["domena"]["vydana"]["sablona"] = meta.get("sablona", "")
        only_domain["domena"]["vydana"]["odeslanoDatum"] = meta.get("datum_vystaveni")
        only_domain["domena"]["prijata"]["perioda"] = meta.get("frekvence", "ročně")
        only_domain["domena"]["vydana"]["perioda"] = meta.get("frekvence", "ročně")
        records.append(only_domain)
        next_id += 1

    return records


def merge_service_preserve_manual(existing_svc, source_svc):
    merged = copy.deepcopy(existing_svc)

    # Systémové informace můžeme přebrat ze zdroje.
    merged["spravujeme"] = source_svc.get("spravujeme", merged.get("spravujeme", False))
    merged["poskytovatel"] = source_svc.get("poskytovatel", merged.get("poskytovatel", ""))

    # Převzít frekvenci jen když v existujících datech chybí.
    if not merged["prijata"].get("perioda"):
        merged["prijata"]["perioda"] = source_svc["prijata"].get("perioda", "ročně")
    if not merged["vydana"].get("perioda"):
        merged["vydana"]["perioda"] = source_svc["vydana"].get("perioda", "ročně")

    # Nechat ruční ceny/stavy; doplnit ze zdroje jen pokud chybí.
    if not merged["prijata"].get("datumSplatnosti"):
        merged["prijata"]["datumSplatnosti"] = source_svc["prijata"].get("datumSplatnosti", "")
    if not merged["vydana"].get("sablona"):
        merged["vydana"]["sablona"] = source_svc["vydana"].get("sablona", "")
    if not merged["vydana"].get("odeslanoDatum"):
        merged["vydana"]["odeslanoDatum"] = source_svc["vydana"].get("odeslanoDatum")

    # Fakturujeme nastavíme na True, když je to True ve zdroji.
    if source_svc["vydana"].get("fakturujeme"):
        merged["vydana"]["fakturujeme"] = True

    return merged


def normalize_service(service):
    base = mk_service()
    merged = copy.deepcopy(base)
    if isinstance(service, dict):
        merged["spravujeme"] = bool(service.get("spravujeme", False))
        merged["poskytovatel"] = str(service.get("poskytovatel", "") or "").strip()
        if isinstance(service.get("prijata"), dict):
            merged["prijata"].update(service["prijata"])
        if isinstance(service.get("vydana"), dict):
            merged["vydana"].update(service["vydana"])
    return merged


def normalize_record(record):
    normalized = copy.deepcopy(record)
    normalized["hosting"] = normalize_service(record.get("hosting", {}))
    normalized["domena"] = normalize_service(record.get("domena", {}))
    return normalized


def merge_records_preserve_manual(existing_records, source_records):
    existing_by_web = {normalize_domain(r.get("web")): r for r in existing_records if normalize_domain(r.get("web"))}
    merged = []
    used_webs = set()

    for src in source_records:
        web = normalize_domain(src.get("web"))
        prev = existing_by_web.get(web)
        if not prev:
            merged.append(src)
            used_webs.add(web)
            continue

        rec = copy.deepcopy(prev)
        # Klient doplnit ze zdroje jen pokud byl prázdný.
        if not (rec.get("klient") or "").strip():
            rec["klient"] = src.get("klient", "")
        # Poznámku doplnit jen pokud prázdná.
        if not (rec.get("poznamka") or "").strip():
            rec["poznamka"] = src.get("poznamka", "")
        # Aktivní nastavíme na OR, aby se nic "neztratilo".
        rec["aktivni"] = bool(rec.get("aktivni", False) or src.get("aktivni", False))

        rec["hosting"] = merge_service_preserve_manual(rec["hosting"], src["hosting"])
        rec["domena"] = merge_service_preserve_manual(rec["domena"], src["domena"])

        merged.append(rec)
        used_webs.add(web)

    # Zachovej i staré ručně přidané weby, které nejsou ve zdroji.
    for prev in existing_records:
        web = normalize_domain(prev.get("web"))
        if web and web not in used_webs:
            merged.append(prev)

    return merged


def load_records():
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            return [normalize_record(record) for record in data]
        except (json.JSONDecodeError, OSError):
            return default_data()
    return [normalize_record(record) for record in default_data()]


def save_records(records):
    DATA_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_date(s):
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def fmt(s):
    d = parse_date(s)
    return d.strftime("%d.%m.%Y") if d else "-"


def to_iso_date(value):
    if value is None:
        return ""
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return ""
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        return ""


def today_str():
    return date.today().isoformat()


def days_until(s):
    d = parse_date(s)
    if not d:
        return None
    return (d - date.today()).days


def urgency_label(days):
    if days is None:
        return "bez data"
    if days < 0:
        return f"{abs(days)}d po splatnosti"
    return f"{days}d"


def build_upcoming(records):
    out = []
    for r in records:
        for typ in ("hosting", "domena"):
            svc = r[typ]
            if not svc["spravujeme"] or not svc["prijata"]["datumSplatnosti"]:
                continue
            out.append(
                {
                    "id": r["id"],
                    "web": r["web"],
                    "klient": r["klient"],
                    "typ": "Hosting" if typ == "hosting" else "Doména",
                    "typ_key": typ,
                    "smer": "přijatá",
                    "datum": svc["prijata"]["datumSplatnosti"],
                    "days": days_until(svc["prijata"]["datumSplatnosti"]),
                    "zaplaceno": svc["prijata"]["zaplaceno"],
                    "odeslano": False,
                    "popis": f"Zaplatit {svc['poskytovatel'] or 'poskytovateli'}",
                }
            )
            if svc["vydana"]["fakturujeme"]:
                out.append(
                    {
                        "id": r["id"],
                        "web": r["web"],
                        "klient": r["klient"],
                        "typ": "Hosting" if typ == "hosting" else "Doména",
                        "typ_key": typ,
                        "smer": "vydaná",
                        "datum": svc["prijata"]["datumSplatnosti"],
                        "days": days_until(svc["prijata"]["datumSplatnosti"]),
                        "zaplaceno": svc["vydana"]["zaplaceno"],
                        "odeslano": bool(svc["vydana"]["odeslanoDatum"]),
                        "popis": "Fakturovat klientovi",
                    }
                )

    return sorted(out, key=lambda e: (e["datum"] or "9999-12-31", e["web"]))


def toggle_paid(records, rec_id, typ, side):
    for r in records:
        if r["id"] == rec_id:
            cur = r[typ][side]["zaplaceno"]
            r[typ][side]["zaplaceno"] = not cur
            r[typ][side]["zaplacenoKdy"] = today_str() if not cur else None
            break


def toggle_sent(records, rec_id, typ):
    for r in records:
        if r["id"] == rec_id:
            cur = r[typ]["vydana"]["odeslanoDatum"]
            r[typ]["vydana"]["odeslanoDatum"] = None if cur else today_str()
            break


def render_dashboard(records, alerts):
    total_prijata = sum(
        (r["hosting"]["prijata"]["cena"] if r["hosting"]["spravujeme"] else 0)
        + (r["domena"]["prijata"]["cena"] if r["domena"]["spravujeme"] else 0)
        for r in records
    )
    total_vydana = sum(
        (r["hosting"]["vydana"]["cena"] if r["hosting"]["vydana"]["fakturujeme"] else 0)
        + (r["domena"]["vydana"]["cena"] if r["domena"]["vydana"]["fakturujeme"] else 0)
        for r in records
    )

    st.subheader("Dashboard")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Aktivní weby", sum(1 for r in records if r["aktivni"]))
    c2.metric("Hostingy", sum(1 for r in records if r["hosting"]["spravujeme"]))
    c3.metric("Domény", sum(1 for r in records if r["domena"]["spravujeme"]))
    c4.metric("Akce do 30 dní", len(alerts))

    p1, p2 = st.columns(2)
    p1.metric("Faktury přijaté / rok", f"{total_prijata:,.0f} Kč")
    p2.metric("Faktury vydané / rok", f"{total_vydana:,.0f} Kč")

    if alerts:
        st.markdown("#### Nejbližší akce (do 30 dní)")
        for e in alerts[:8]:
            tags = [e["typ"], e["smer"], urgency_label(e["days"]), fmt(e["datum"])]
            if e["smer"] == "vydaná" and not e["odeslano"]:
                tags.append("NEODESLÁNO")
            if not e["zaplaceno"]:
                tags.append("NEZAPLACENO")
            st.write(f"- **{e['web']}** ({e['klient']}) | " + " | ".join(tags))

    st.divider()
    st.markdown("#### Rychlá editace dat (přímo v Dashboardu)")
    edit_rows = []
    for r in records:
        edit_rows.append(
            {
                "id": r["id"],
                "klient": r["klient"],
                "web": r["web"],
                "aktivni": r["aktivni"],
                "hosting_spravujeme": r["hosting"]["spravujeme"],
                "hosting_poskytovatel": r["hosting"]["poskytovatel"],
                "hosting_prijata_cena": int(r["hosting"]["prijata"]["cena"]),
                "hosting_prijata_perioda": r["hosting"]["prijata"]["perioda"],
                "hosting_prijata_splatnost": to_iso_date(r["hosting"]["prijata"]["datumSplatnosti"]),
                "hosting_prijata_zaplaceno": r["hosting"]["prijata"]["zaplaceno"],
                "hosting_vydana_cena": int(r["hosting"]["vydana"]["cena"]),
                "hosting_vydana_perioda": r["hosting"]["vydana"]["perioda"],
                "hosting_vydana_sablona": r["hosting"]["vydana"]["sablona"],
                "hosting_vydana_odeslano": bool(r["hosting"]["vydana"]["odeslanoDatum"]),
                "hosting_vydana_zaplaceno": r["hosting"]["vydana"]["zaplaceno"],
                "domena_spravujeme": r["domena"]["spravujeme"],
                "domena_poskytovatel": r["domena"]["poskytovatel"],
                "domena_prijata_cena": int(r["domena"]["prijata"]["cena"]),
                "domena_prijata_perioda": r["domena"]["prijata"]["perioda"],
                "domena_prijata_splatnost": to_iso_date(r["domena"]["prijata"]["datumSplatnosti"]),
                "domena_prijata_zaplaceno": r["domena"]["prijata"]["zaplaceno"],
                "domena_vydana_cena": int(r["domena"]["vydana"]["cena"]),
                "domena_vydana_perioda": r["domena"]["vydana"]["perioda"],
                "domena_vydana_sablona": r["domena"]["vydana"]["sablona"],
                "domena_vydana_odeslano": bool(r["domena"]["vydana"]["odeslanoDatum"]),
                "domena_vydana_zaplaceno": r["domena"]["vydana"]["zaplaceno"],
            }
        )

    edit_df = pd.DataFrame(edit_rows)
    for col in ("hosting_prijata_splatnost", "domena_prijata_splatnost"):
        edit_df[col] = pd.to_datetime(edit_df[col], errors="coerce").dt.date

    edited_df = st.data_editor(
        edit_df,
        key="dashboard_data_editor",
        use_container_width=True,
        hide_index=True,
        disabled=["id"],
        column_config={
            "hosting_prijata_splatnost": st.column_config.DateColumn("hosting_prijata_splatnost", format="YYYY-MM-DD"),
            "domena_prijata_splatnost": st.column_config.DateColumn("domena_prijata_splatnost", format="YYYY-MM-DD"),
            "hosting_prijata_perioda": st.column_config.SelectboxColumn(
                "hosting_prijata_perioda", options=["měsíčně", "čtvrtletně", "ročně"]
            ),
            "hosting_vydana_perioda": st.column_config.SelectboxColumn(
                "hosting_vydana_perioda", options=["měsíčně", "čtvrtletně", "ročně"]
            ),
            "domena_prijata_perioda": st.column_config.SelectboxColumn(
                "domena_prijata_perioda", options=["měsíčně", "čtvrtletně", "ročně"]
            ),
            "domena_vydana_perioda": st.column_config.SelectboxColumn(
                "domena_vydana_perioda", options=["měsíčně", "čtvrtletně", "ročně"]
            ),
        },
    )

    if st.button("Uložit změny z Dashboardu", type="primary"):
        row_map = {str(row["id"]): row for row in edited_df.to_dict("records")}
        for r in records:
            row = row_map.get(str(r["id"]))
            if not row:
                continue
            r["klient"] = str(row.get("klient", "") or "").strip()
            r["web"] = str(row.get("web", "") or "").strip()
            r["aktivni"] = bool(row.get("aktivni", False))

            r["hosting"]["spravujeme"] = bool(row.get("hosting_spravujeme", False))
            r["hosting"]["poskytovatel"] = str(row.get("hosting_poskytovatel", "") or "").strip()
            r["hosting"]["prijata"]["cena"] = int(row.get("hosting_prijata_cena", 0) or 0)
            r["hosting"]["prijata"]["perioda"] = str(row.get("hosting_prijata_perioda", "ročně") or "ročně")
            r["hosting"]["prijata"]["datumSplatnosti"] = to_iso_date(row.get("hosting_prijata_splatnost"))
            h_pr_paid = bool(row.get("hosting_prijata_zaplaceno", False))
            if h_pr_paid != r["hosting"]["prijata"]["zaplaceno"]:
                r["hosting"]["prijata"]["zaplacenoKdy"] = today_str() if h_pr_paid else None
            r["hosting"]["prijata"]["zaplaceno"] = h_pr_paid
            r["hosting"]["vydana"]["cena"] = int(row.get("hosting_vydana_cena", 0) or 0)
            r["hosting"]["vydana"]["perioda"] = str(row.get("hosting_vydana_perioda", "ročně") or "ročně")
            r["hosting"]["vydana"]["sablona"] = str(row.get("hosting_vydana_sablona", "") or "").strip()
            h_sent = bool(row.get("hosting_vydana_odeslano", False))
            r["hosting"]["vydana"]["odeslanoDatum"] = today_str() if h_sent else None
            h_paid = bool(row.get("hosting_vydana_zaplaceno", False))
            if h_paid != r["hosting"]["vydana"]["zaplaceno"]:
                r["hosting"]["vydana"]["zaplacenoKdy"] = today_str() if h_paid else None
            r["hosting"]["vydana"]["zaplaceno"] = h_paid

            r["domena"]["spravujeme"] = bool(row.get("domena_spravujeme", False))
            r["domena"]["poskytovatel"] = str(row.get("domena_poskytovatel", "") or "").strip()
            r["domena"]["prijata"]["cena"] = int(row.get("domena_prijata_cena", 0) or 0)
            r["domena"]["prijata"]["perioda"] = str(row.get("domena_prijata_perioda", "ročně") or "ročně")
            r["domena"]["prijata"]["datumSplatnosti"] = to_iso_date(row.get("domena_prijata_splatnost"))
            d_pr_paid = bool(row.get("domena_prijata_zaplaceno", False))
            if d_pr_paid != r["domena"]["prijata"]["zaplaceno"]:
                r["domena"]["prijata"]["zaplacenoKdy"] = today_str() if d_pr_paid else None
            r["domena"]["prijata"]["zaplaceno"] = d_pr_paid
            r["domena"]["vydana"]["cena"] = int(row.get("domena_vydana_cena", 0) or 0)
            r["domena"]["vydana"]["perioda"] = str(row.get("domena_vydana_perioda", "ročně") or "ročně")
            r["domena"]["vydana"]["sablona"] = str(row.get("domena_vydana_sablona", "") or "").strip()
            d_sent = bool(row.get("domena_vydana_odeslano", False))
            r["domena"]["vydana"]["odeslanoDatum"] = today_str() if d_sent else None
            d_paid = bool(row.get("domena_vydana_zaplaceno", False))
            if d_paid != r["domena"]["vydana"]["zaplaceno"]:
                r["domena"]["vydana"]["zaplacenoKdy"] = today_str() if d_paid else None
            r["domena"]["vydana"]["zaplaceno"] = d_paid

        save_records(records)
        st.success("Změny z Dashboardu uloženy.")
        st.rerun()


def render_database(records):
    st.subheader("Databáze webů")
    query = st.text_input("Hledat web nebo klienta", "")
    q = query.lower().strip()
    filtered = [r for r in records if q in r["web"].lower() or q in r["klient"].lower()] if q else records

    grouped = {}
    for r in filtered:
        grouped.setdefault(r["klient"], []).append(r["web"])

    st.markdown("#### Klienti a jejich weby")
    for klient in sorted(grouped.keys(), key=lambda x: x.lower()):
        webs = sorted(grouped[klient])
        with st.expander(f"{klient} ({len(webs)} webů)"):
            for web in webs:
                st.write(f"- {web}")

    rows = []
    for r in filtered:
        rows.append(
            {
                "ID": r["id"],
                "Web": r["web"],
                "Klient": r["klient"],
                "Aktivní": "Ano" if r["aktivni"] else "Ne",
                "Hosting": "Ano" if r["hosting"]["spravujeme"] else "Ne",
                "Hosting poskytovatel": r["hosting"]["poskytovatel"] or "-",
                "Hosting přijatá": "✓" if r["hosting"]["prijata"]["zaplaceno"] else "✗",
                "Hosting odeslána": "✓" if r["hosting"]["vydana"]["odeslanoDatum"] else "✗",
                "Hosting uhrazena": "✓" if r["hosting"]["vydana"]["zaplaceno"] else "✗",
                "Doména": "Ano" if r["domena"]["spravujeme"] else "Ne",
                "Doména poskytovatel": r["domena"]["poskytovatel"] or "-",
                "Doména přijatá": "✓" if r["domena"]["prijata"]["zaplaceno"] else "✗",
                "Doména odeslána": "✓" if r["domena"]["vydana"]["odeslanoDatum"] else "✗",
                "Doména uhrazena": "✓" if r["domena"]["vydana"]["zaplaceno"] else "✗",
            }
        )

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    ids = [r["id"] for r in records]
    if not ids:
        return

    st.markdown("#### Rychlé přepínače")
    rec_id = st.selectbox("Záznam", options=ids, format_func=lambda x: next(r["web"] for r in records if r["id"] == x))
    typ = st.selectbox("Typ", options=["hosting", "domena"], format_func=lambda x: "Hosting" if x == "hosting" else "Doména")
    col1, col2, col3 = st.columns(3)
    if col1.button("Přepnout přijatá: zaplaceno"):
        toggle_paid(records, rec_id, typ, "prijata")
        save_records(records)
        st.rerun()
    if col2.button("Přepnout vydaná: odesláno"):
        toggle_sent(records, rec_id, typ)
        save_records(records)
        st.rerun()
    if col3.button("Přepnout vydaná: uhrazeno"):
        toggle_paid(records, rec_id, typ, "vydana")
        save_records(records)
        st.rerun()


def render_faktury(records):
    st.subheader("Přehled faktur")

    prijate = []
    vydane = []
    for r in records:
        for typ in ("hosting", "domena"):
            svc = r[typ]
            if not svc["spravujeme"]:
                continue
            prijate.append(
                {
                    "Web": r["web"],
                    "Typ": "Hosting" if typ == "hosting" else "Doména",
                    "Poskytovatel": svc["poskytovatel"] or "-",
                    "Cena": svc["prijata"]["cena"],
                    "Splatnost": fmt(svc["prijata"]["datumSplatnosti"]),
                    "Stav": "Zaplaceno" if svc["prijata"]["zaplaceno"] else "Nezaplaceno",
                }
            )
            if svc["vydana"]["fakturujeme"]:
                vydane.append(
                    {
                        "Web": r["web"],
                        "Typ": "Hosting" if typ == "hosting" else "Doména",
                        "Cena": svc["vydana"]["cena"],
                        "Šablona": svc["vydana"]["sablona"] or "-",
                        "Odesláno": fmt(svc["vydana"]["odeslanoDatum"]),
                        "Uhrazeno": "Ano" if svc["vydana"]["zaplaceno"] else "Ne",
                    }
                )

    left, right = st.columns(2)
    left.markdown("#### Přijaté")
    left.dataframe(pd.DataFrame(prijate), use_container_width=True, hide_index=True)
    right.markdown("#### Vydané")
    right.dataframe(
        pd.DataFrame(vydane),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Šablona": st.column_config.LinkColumn("Caflou faktura", display_text="Otevřít"),
        },
    )


def render_kalendar(upcoming):
    st.subheader("Kalendář plateb")
    if not upcoming:
        st.info("Nejsou žádné události.")
        return

    data = []
    for e in upcoming:
        data.append(
            {
                "Datum": fmt(e["datum"]),
                "Web": e["web"],
                "Klient": e["klient"],
                "Typ": e["typ"],
                "Směr": e["smer"],
                "Do splatnosti": urgency_label(e["days"]),
                "Stav": "Zaplaceno" if e["zaplaceno"] else "Nezaplaceno",
            }
        )

    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def render_alerts(upcoming):
    st.subheader("Upozornění")

    buckets = [
        ("PO SPLATNOSTI", [e for e in upcoming if e["days"] is not None and e["days"] < 0]),
        ("DO 14 DNÍ", [e for e in upcoming if e["days"] is not None and 0 <= e["days"] <= 14]),
        ("DO 30 DNÍ", [e for e in upcoming if e["days"] is not None and 14 < e["days"] <= 30]),
        ("DO 60 DNÍ", [e for e in upcoming if e["days"] is not None and 30 < e["days"] <= 60]),
    ]

    if sum(len(items) for _, items in buckets) == 0:
        st.success("Žádné nadcházející platby v příštích 60 dnech.")
        return

    for label, items in buckets:
        if not items:
            continue
        st.markdown(f"#### {label}")
        for e in items:
            tags = [e["typ"], e["smer"], fmt(e["datum"]), urgency_label(e["days"])]
            if e["smer"] == "vydaná" and not e["odeslano"]:
                tags.append("NEODESLÁNO")
            if not e["zaplaceno"]:
                tags.append("NEZAPLACENO")
            st.write(f"- **{e['web']}** ({e['klient']}) | {e['popis']} | " + " | ".join(tags))


def render_editor(records):
    st.sidebar.markdown("### Editace záznamu")
    options = ["Nový záznam"] + [f"{r['web']} ({r['id']})" for r in records]
    choice = st.sidebar.selectbox("Vyber záznam", options=options)

    if choice == "Nový záznam":
        base = {
            "id": str(int(datetime.now().timestamp())),
            "klient": "",
            "web": "",
            "kontakt": "",
            "aktivni": True,
            "poznamka": "",
            "hosting": mk_service(),
            "domena": mk_service(),
        }
        edit_idx = None
    else:
        rid = choice.rsplit("(", 1)[1].rstrip(")")
        edit_idx = next(i for i, r in enumerate(records) if r["id"] == rid)
        base = copy.deepcopy(records[edit_idx])

    with st.sidebar.form("edit_form"):
        existing_clients = sorted({r["klient"] for r in records if r["klient"]})
        client_options = ["Nový klient"] + existing_clients
        default_client_choice = base["klient"] if base["klient"] in existing_clients else "Nový klient"
        selected_client = st.selectbox("Klient", options=client_options, index=client_options.index(default_client_choice))
        if selected_client == "Nový klient":
            base["klient"] = st.text_input("Název nového klienta", base["klient"])
        else:
            base["klient"] = selected_client
        base["web"] = st.text_input("Web", base["web"])
        base["kontakt"] = st.text_input("Kontakt", base["kontakt"])
        base["aktivni"] = st.checkbox("Aktivní", base["aktivni"])
        base["poznamka"] = st.text_input("Poznámka", base["poznamka"])

        for typ in ("hosting", "domena"):
            st.markdown(f"**{('Hosting' if typ == 'hosting' else 'Doména')}**")
            svc = base[typ]
            svc["spravujeme"] = st.checkbox(f"Spravujeme {typ}", svc["spravujeme"], key=f"spr_{typ}_{base['id']}")
            if svc["spravujeme"]:
                svc["poskytovatel"] = st.text_input(f"Poskytovatel ({typ})", svc["poskytovatel"], key=f"pos_{typ}_{base['id']}")
                svc["prijata"]["cena"] = int(st.number_input(f"Přijatá cena ({typ})", min_value=0, value=int(svc["prijata"]["cena"]), key=f"pc_{typ}_{base['id']}"))
                svc["prijata"]["datumSplatnosti"] = st.date_input(
                    f"Přijatá splatnost ({typ})",
                    value=parse_date(svc["prijata"]["datumSplatnosti"]) or date.today(),
                    key=f"pd_{typ}_{base['id']}",
                ).isoformat()
                svc["vydana"]["fakturujeme"] = st.checkbox(
                    f"Fakturujeme klientovi ({typ})", svc["vydana"]["fakturujeme"], key=f"vf_{typ}_{base['id']}"
                )
                if svc["vydana"]["fakturujeme"]:
                    svc["vydana"]["cena"] = int(st.number_input(f"Vydaná cena ({typ})", min_value=0, value=int(svc["vydana"]["cena"]), key=f"vc_{typ}_{base['id']}"))
                    svc["vydana"]["sablona"] = st.text_input(f"Šablona URL ({typ})", svc["vydana"]["sablona"], key=f"vs_{typ}_{base['id']}")

        save_btn = st.form_submit_button("Uložit")
        delete_btn = st.form_submit_button("Smazat")

    if save_btn:
        if edit_idx is None:
            records.append(base)
        else:
            records[edit_idx] = base
        save_records(records)
        st.success("Záznam uložen.")
        st.rerun()

    if delete_btn and edit_idx is not None:
        records.pop(edit_idx)
        save_records(records)
        st.warning("Záznam smazán.")
        st.rerun()


def main():
    st.set_page_config(page_title="HostingDB", layout="wide")
    st.title("HostingDB - domény a hostingy")
    st.caption("Přepis aplikace podle `hosting-domeny-app.jsx`.")

    if "loaded_source_once" not in st.session_state:
        st.session_state.loaded_source_once = False

    records = load_records()

    c1, c2 = st.columns([1, 2])
    if c1.button("Načíst data ze zdrojových CSV"):
        try:
            source_records = load_records_from_source_csvs()
            merged_records = merge_records_preserve_manual(records, source_records)
            save_records(merged_records)
            st.session_state.loaded_source_once = True
            st.success(
                f"Synchronizováno {len(source_records)} záznamů ze zdrojových CSV, "
                "ručně vyplněné hodnoty zůstaly zachované."
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Načtení CSV selhalo: {exc}")
    if st.session_state.loaded_source_once:
        c2.caption("Data byla naposledy načtena ze zdrojových CSV souborů.")

    upcoming = build_upcoming(records)
    alerts = [e for e in upcoming if e["days"] is not None and e["days"] <= 30]

    render_editor(records)

    t1, t2, t3, t4, t5 = st.tabs(["Dashboard", "Databáze", "Faktury", "Kalendář", "Upozornění"])
    with t1:
        render_dashboard(records, alerts)
    with t2:
        render_database(records)
    with t3:
        render_faktury(records)
    with t4:
        render_kalendar(upcoming)
    with t5:
        render_alerts(upcoming)


if __name__ == "__main__":
    main()
