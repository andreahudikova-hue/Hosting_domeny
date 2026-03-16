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
        "historiePlateb": [],
        "kontaktSpravy": "",
        "pristupyPoznamka": "",
        "expiraceDatum": "",
        "sslExpiraceDatum": "",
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
            "kategorie": "klientská",
            "web": "demo-klient.cz",
            "kontakt": "info@demo-klient.cz",
            "spravce": "",
            "stitky": ["dlouhodoby"],
            "auditLog": [],
            "aktivni": True,
            "poznamka": "Dlouhodobý klient",
            "hosting": {
                "spravujeme": True,
                "poskytovatel": "Wedos",
                "historiePlateb": [],
                "kontaktSpravy": "",
                "pristupyPoznamka": "",
                "expiraceDatum": "2026-06-15",
                "sslExpiraceDatum": "2026-05-30",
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
                "historiePlateb": [],
                "kontaktSpravy": "",
                "pristupyPoznamka": "",
                "expiraceDatum": "2026-03-20",
                "sslExpiraceDatum": "",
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
            "kategorie": "klientská",
            "web": "novyweb-praha.cz",
            "kontakt": "novyweb@example.cz",
            "spravce": "",
            "stitky": [],
            "auditLog": [],
            "aktivni": True,
            "poznamka": "",
            "hosting": {
                "spravujeme": False,
                "poskytovatel": "",
                "historiePlateb": [],
                "kontaktSpravy": "",
                "pristupyPoznamka": "",
                "expiraceDatum": "",
                "sslExpiraceDatum": "",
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
                "historiePlateb": [],
                "kontaktSpravy": "",
                "pristupyPoznamka": "",
                "expiraceDatum": "2026-04-05",
                "sslExpiraceDatum": "",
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
            "kategorie": "klientská",
            "web": domain,
            "kontakt": "",
            "spravce": "",
            "stitky": [],
            "auditLog": [],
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
            "kategorie": "klientská",
            "web": domain,
            "kontakt": "",
            "spravce": "",
            "stitky": [],
            "auditLog": [],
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
        if isinstance(service.get("historiePlateb"), list):
            merged["historiePlateb"] = copy.deepcopy(service["historiePlateb"])
        merged["kontaktSpravy"] = str(service.get("kontaktSpravy", "") or "").strip()
        merged["pristupyPoznamka"] = str(service.get("pristupyPoznamka", "") or "").strip()
        merged["expiraceDatum"] = to_iso_date(service.get("expiraceDatum"))
        merged["sslExpiraceDatum"] = to_iso_date(service.get("sslExpiraceDatum"))
        if isinstance(service.get("prijata"), dict):
            merged["prijata"].update(service["prijata"])
        if isinstance(service.get("vydana"), dict):
            merged["vydana"].update(service["vydana"])
    for side in ("prijata", "vydana"):
        if merged[side].get("zaplaceno") and merged[side].get("zaplacenoKdy"):
            history_exists = any(
                entry.get("smer") == side and entry.get("datum") == merged[side]["zaplacenoKdy"]
                for entry in merged["historiePlateb"]
            )
            if not history_exists:
                merged["historiePlateb"].append(
                    {
                        "smer": side,
                        "datum": merged[side]["zaplacenoKdy"],
                        "castka": int(merged[side].get("cena", 0) or 0),
                        "poznamka": "Doplněno z existujícího stavu",
                    }
                )
    return merged


def normalize_record(record):
    normalized = copy.deepcopy(record)
    normalized["kategorie"] = str(record.get("kategorie", "klientská") or "klientská").strip().lower()
    if normalized["kategorie"] not in {"klientská", "interní"}:
        normalized["kategorie"] = "klientská"
    normalized["spravce"] = str(record.get("spravce", "") or "").strip()
    tags = record.get("stitky", [])
    if isinstance(tags, str):
        tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
    normalized["stitky"] = [str(tag).strip() for tag in tags if str(tag).strip()]
    audit = record.get("auditLog", [])
    normalized["auditLog"] = copy.deepcopy(audit) if isinstance(audit, list) else []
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
        if not (rec.get("spravce") or "").strip():
            rec["spravce"] = src.get("spravce", "")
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
            return [normalize_record(record) for record in default_data()]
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


def add_period(base_date, period):
    d = parse_date(base_date)
    if not d:
        return ""
    if period == "měsíčně":
        month = d.month + 1
        year = d.year + (1 if month > 12 else 0)
        month = 1 if month > 12 else month
    elif period == "čtvrtletně":
        month = d.month + 3
        year = d.year + ((month - 1) // 12)
        month = ((month - 1) % 12) + 1
    else:
        year = d.year + 1
        month = d.month
    day = min(d.day, 28)
    return date(year, month, day).isoformat()


def calculate_next_due(service):
    manual_due = to_iso_date(service["prijata"].get("datumSplatnosti"))
    if service["prijata"].get("zaplaceno") and service["prijata"].get("zaplacenoKdy"):
        derived_due = add_period(service["prijata"]["zaplacenoKdy"], service["prijata"].get("perioda", "ročně"))
        if derived_due and (not manual_due or derived_due > manual_due):
            return derived_due
    return manual_due


def record_payment(service, side, paid_date=None, note=""):
    paid_on = to_iso_date(paid_date) or today_str()
    amount = int(service[side].get("cena", 0) or 0)
    exists = any(
        entry.get("smer") == side and entry.get("datum") == paid_on and int(entry.get("castka", 0) or 0) == amount
        for entry in service["historiePlateb"]
    )
    if not exists:
        service["historiePlateb"].append(
            {
                "smer": side,
                "datum": paid_on,
                "castka": amount,
                "poznamka": note,
            }
        )


def set_paid_status(record, typ, side, is_paid, paid_date=None, note=""):
    service = record[typ]
    current_paid = bool(service[side].get("zaplaceno", False))
    if is_paid and (not current_paid or paid_date):
        effective_paid_date = to_iso_date(paid_date) or service[side].get("zaplacenoKdy") or today_str()
        service[side]["zaplacenoKdy"] = effective_paid_date
        record_payment(service, side, effective_paid_date, note=note)
    elif not is_paid:
        service[side]["zaplacenoKdy"] = None
    service[side]["zaplaceno"] = is_paid


def build_payment_history(records):
    history = []
    for record in records:
        for typ in ("hosting", "domena"):
            service = record[typ]
            for entry in service.get("historiePlateb", []):
                history.append(
                    {
                        "Datum": fmt(entry.get("datum")),
                        "DatumSort": entry.get("datum") or "",
                        "Klient": record.get("klient", ""),
                        "Web": record.get("web", ""),
                        "Typ": "Hosting" if typ == "hosting" else "Doména",
                        "Směr": "Přijatá" if entry.get("smer") == "prijata" else "Vydaná",
                        "Poskytovatel": service.get("poskytovatel") or "-",
                        "Částka": int(entry.get("castka", 0) or 0),
                        "Poznámka": entry.get("poznamka", "") or "-",
                    }
                )
    return sorted(history, key=lambda item: (item["DatumSort"], item["Web"]), reverse=True)


def flatten_record_for_audit(record):
    return {
        "kategorie": record.get("kategorie", ""),
        "klient": record.get("klient", ""),
        "web": record.get("web", ""),
        "kontakt": record.get("kontakt", ""),
        "spravce": record.get("spravce", ""),
        "aktivni": bool(record.get("aktivni", False)),
        "poznamka": record.get("poznamka", ""),
        "stitky": ",".join(record.get("stitky", [])),
        "hosting_poskytovatel": record["hosting"].get("poskytovatel", ""),
        "hosting_spravujeme": bool(record["hosting"].get("spravujeme", False)),
        "hosting_perioda": record["hosting"]["prijata"].get("perioda", ""),
        "hosting_splatnost": to_iso_date(record["hosting"]["prijata"].get("datumSplatnosti")),
        "hosting_expirace": to_iso_date(record["hosting"].get("expiraceDatum")),
        "hosting_ssl_expirace": to_iso_date(record["hosting"].get("sslExpiraceDatum")),
        "hosting_kontakt": record["hosting"].get("kontaktSpravy", ""),
        "hosting_pristupy": record["hosting"].get("pristupyPoznamka", ""),
        "domena_poskytovatel": record["domena"].get("poskytovatel", ""),
        "domena_spravujeme": bool(record["domena"].get("spravujeme", False)),
        "domena_perioda": record["domena"]["prijata"].get("perioda", ""),
        "domena_splatnost": to_iso_date(record["domena"]["prijata"].get("datumSplatnosti")),
        "domena_expirace": to_iso_date(record["domena"].get("expiraceDatum")),
        "domena_ssl_expirace": to_iso_date(record["domena"].get("sslExpiraceDatum")),
        "domena_kontakt": record["domena"].get("kontaktSpravy", ""),
        "domena_pristupy": record["domena"].get("pristupyPoznamka", ""),
    }


def append_audit_changes(record, before, after, actor="aplikace"):
    before_map = flatten_record_for_audit(before)
    after_map = flatten_record_for_audit(after)
    for field, old_value in before_map.items():
        new_value = after_map[field]
        if old_value == new_value:
            continue
        record["auditLog"].append(
            {
                "cas": datetime.now().isoformat(timespec="seconds"),
                "pole": field,
                "puvodni": str(old_value),
                "nova": str(new_value),
                "uzivatel": actor,
            }
        )


def build_audit_rows(records):
    rows = []
    for record in records:
        for entry in record.get("auditLog", []):
            rows.append(
                {
                    "Čas": entry.get("cas", ""),
                    "Klient": record.get("klient", ""),
                    "Web": record.get("web", ""),
                    "Pole": entry.get("pole", ""),
                    "Původní hodnota": entry.get("puvodni", ""),
                    "Nová hodnota": entry.get("nova", ""),
                    "Uživatel": entry.get("uzivatel", "aplikace"),
                }
            )
    return sorted(rows, key=lambda item: item["Čas"], reverse=True)


def build_expiry_alerts(records):
    alerts = []
    for record in records:
        for typ in ("hosting", "domena"):
            service = record[typ]
            expiry_fields = [("Expirace služby", service.get("expiraceDatum"))]
            if typ == "hosting":
                expiry_fields.append(("SSL expirace", service.get("sslExpiraceDatum")))
            for label, raw_date in expiry_fields:
                iso_date = to_iso_date(raw_date)
                if not iso_date:
                    continue
                days = days_until(iso_date)
                alerts.append(
                    {
                        "Web": record.get("web", ""),
                        "Klient": record.get("klient", ""),
                        "Kategorie": record.get("kategorie", ""),
                        "Typ": "Hosting" if typ == "hosting" else "Doména",
                        "Událost": label,
                        "Datum": fmt(iso_date),
                        "DatumSort": iso_date,
                        "Do termínu": urgency_label(days),
                        "Priorita": days if days is not None else 9999,
                    }
                )
    return sorted(alerts, key=lambda item: (item["Priorita"], item["DatumSort"], item["Web"]))


def count_soon_expiry_alerts(expiry_alerts, days_limit=30):
    return sum(1 for item in expiry_alerts if item["Priorita"] <= days_limit)


def create_empty_record():
    return normalize_record(
        {
            "id": str(int(datetime.now().timestamp())),
            "klient": "",
            "kategorie": "klientská",
            "web": "",
            "kontakt": "",
            "spravce": "",
            "stitky": [],
            "auditLog": [],
            "aktivni": True,
            "poznamka": "",
            "hosting": mk_service(),
            "domena": mk_service(),
        }
    )


def save_new_record(records, record):
    web = normalize_domain(record.get("web"))
    if not web:
        return False, "Pole Web / doména je povinné."
    if any(normalize_domain(existing.get("web")) == web for existing in records):
        return False, f"Záznam pro `{web}` už v databázi existuje."
    record["web"] = web
    record["auditLog"].append(
        {
            "cas": datetime.now().isoformat(timespec="seconds"),
            "pole": "record",
            "puvodni": "",
            "nova": "vytvořen",
            "uzivatel": "formular",
        }
    )
    records.append(record)
    save_records(records)
    return True, f"Nový záznam `{web}` byl uložen."


def build_upcoming(records):
    out = []
    for r in records:
        for typ in ("hosting", "domena"):
            svc = r[typ]
            next_due = calculate_next_due(svc)
            if not svc["spravujeme"] or not next_due:
                continue
            out.append(
                {
                    "id": r["id"],
                    "web": r["web"],
                    "klient": r["klient"],
                    "kategorie": r.get("kategorie", "klientská"),
                    "typ": "Hosting" if typ == "hosting" else "Doména",
                    "typ_key": typ,
                    "smer": "přijatá",
                    "datum": next_due,
                    "days": days_until(next_due),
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
                        "kategorie": r.get("kategorie", "klientská"),
                        "typ": "Hosting" if typ == "hosting" else "Doména",
                        "typ_key": typ,
                        "smer": "vydaná",
                        "datum": next_due,
                        "days": days_until(next_due),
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
            set_paid_status(r, typ, side, not cur)
            break


def toggle_sent(records, rec_id, typ):
    for r in records:
        if r["id"] == rec_id:
            cur = r[typ]["vydana"]["odeslanoDatum"]
            r[typ]["vydana"]["odeslanoDatum"] = None if cur else today_str()
            break


def render_dashboard(records, alerts, expiry_alerts):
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
    c4.metric("Akce do 30 dní", len(alerts) + count_soon_expiry_alerts(expiry_alerts))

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

    with st.expander("Přidat nový web / doménu", expanded=False):
        with st.form("quick_add_record_form"):
            c1, c2 = st.columns(2)
            klient = c1.text_input("Klient")
            web = c2.text_input("Web / doména")
            c3, c4 = st.columns(2)
            kategorie = c3.selectbox("Kategorie", options=["klientská", "interní"])
            kontakt = c4.text_input("Kontakt")
            c5, c6 = st.columns(2)
            hosting_on = c5.checkbox("Spravujeme hosting", value=True)
            domena_on = c6.checkbox("Spravujeme doménu", value=True)
            submitted = st.form_submit_button("Vytvořit záznam", type="primary")

        if submitted:
            new_record = create_empty_record()
            new_record["klient"] = klient.strip()
            new_record["web"] = web.strip()
            new_record["kategorie"] = kategorie
            new_record["kontakt"] = kontakt.strip()
            new_record["hosting"]["spravujeme"] = hosting_on
            new_record["hosting"]["vydana"]["fakturujeme"] = hosting_on
            new_record["domena"]["spravujeme"] = domena_on
            new_record["domena"]["vydana"]["fakturujeme"] = domena_on
            success, message = save_new_record(records, new_record)
            if success:
                st.success(message)
                st.rerun()
            st.error(message)

    st.divider()
    st.markdown("#### Rychlá editace dat (přímo v Dashboardu)")
    edit_rows = []
    for r in records:
        edit_rows.append(
            {
                "id": r["id"],
                "kategorie": r.get("kategorie", "klientská"),
                "klient": r["klient"],
                "web": r["web"],
                "spravce": r.get("spravce", ""),
                "stitky": ", ".join(r.get("stitky", [])),
                "aktivni": r["aktivni"],
                "hosting_spravujeme": r["hosting"]["spravujeme"],
                "hosting_poskytovatel": r["hosting"]["poskytovatel"],
                "hosting_expirace": to_iso_date(r["hosting"].get("expiraceDatum")),
                "hosting_ssl_expirace": to_iso_date(r["hosting"].get("sslExpiraceDatum")),
                "hosting_prijata_cena": int(r["hosting"]["prijata"]["cena"]),
                "hosting_prijata_perioda": r["hosting"]["prijata"]["perioda"],
                "hosting_prijata_splatnost": to_iso_date(r["hosting"]["prijata"]["datumSplatnosti"]),
                "hosting_pristi_splatnost": calculate_next_due(r["hosting"]),
                "hosting_prijata_zaplaceno": r["hosting"]["prijata"]["zaplaceno"],
                "hosting_vydana_cena": int(r["hosting"]["vydana"]["cena"]),
                "hosting_vydana_perioda": r["hosting"]["vydana"]["perioda"],
                "hosting_vydana_sablona": r["hosting"]["vydana"]["sablona"],
                "hosting_vydana_odeslano": bool(r["hosting"]["vydana"]["odeslanoDatum"]),
                "hosting_vydana_zaplaceno": r["hosting"]["vydana"]["zaplaceno"],
                "domena_spravujeme": r["domena"]["spravujeme"],
                "domena_poskytovatel": r["domena"]["poskytovatel"],
                "domena_expirace": to_iso_date(r["domena"].get("expiraceDatum")),
                "domena_prijata_cena": int(r["domena"]["prijata"]["cena"]),
                "domena_prijata_perioda": r["domena"]["prijata"]["perioda"],
                "domena_prijata_splatnost": to_iso_date(r["domena"]["prijata"]["datumSplatnosti"]),
                "domena_pristi_splatnost": calculate_next_due(r["domena"]),
                "domena_prijata_zaplaceno": r["domena"]["prijata"]["zaplaceno"],
                "domena_vydana_cena": int(r["domena"]["vydana"]["cena"]),
                "domena_vydana_perioda": r["domena"]["vydana"]["perioda"],
                "domena_vydana_sablona": r["domena"]["vydana"]["sablona"],
                "domena_vydana_odeslano": bool(r["domena"]["vydana"]["odeslanoDatum"]),
                "domena_vydana_zaplaceno": r["domena"]["vydana"]["zaplaceno"],
            }
        )

    edit_df = pd.DataFrame(edit_rows)
    for col in (
        "hosting_prijata_splatnost",
        "domena_prijata_splatnost",
        "hosting_expirace",
        "hosting_ssl_expirace",
        "domena_expirace",
        "hosting_pristi_splatnost",
        "domena_pristi_splatnost",
    ):
        edit_df[col] = pd.to_datetime(edit_df[col], errors="coerce").dt.date

    edited_df = st.data_editor(
        edit_df,
        key="dashboard_data_editor",
        use_container_width=True,
        hide_index=True,
        disabled=["id", "hosting_pristi_splatnost", "domena_pristi_splatnost"],
        column_config={
            "kategorie": st.column_config.SelectboxColumn("kategorie", options=["klientská", "interní"]),
            "hosting_prijata_splatnost": st.column_config.DateColumn("hosting_prijata_splatnost", format="YYYY-MM-DD"),
            "hosting_expirace": st.column_config.DateColumn("hosting_expirace", format="YYYY-MM-DD"),
            "hosting_ssl_expirace": st.column_config.DateColumn("hosting_ssl_expirace", format="YYYY-MM-DD"),
            "hosting_pristi_splatnost": st.column_config.DateColumn("hosting_pristi_splatnost", format="YYYY-MM-DD"),
            "domena_prijata_splatnost": st.column_config.DateColumn("domena_prijata_splatnost", format="YYYY-MM-DD"),
            "domena_expirace": st.column_config.DateColumn("domena_expirace", format="YYYY-MM-DD"),
            "domena_pristi_splatnost": st.column_config.DateColumn("domena_pristi_splatnost", format="YYYY-MM-DD"),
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
            before = copy.deepcopy(r)
            r["kategorie"] = str(row.get("kategorie", "klientská") or "klientská").strip().lower()
            r["klient"] = str(row.get("klient", "") or "").strip()
            r["web"] = str(row.get("web", "") or "").strip()
            r["spravce"] = str(row.get("spravce", "") or "").strip()
            r["stitky"] = [tag.strip() for tag in str(row.get("stitky", "") or "").split(",") if tag.strip()]
            r["aktivni"] = bool(row.get("aktivni", False))

            r["hosting"]["spravujeme"] = bool(row.get("hosting_spravujeme", False))
            r["hosting"]["poskytovatel"] = str(row.get("hosting_poskytovatel", "") or "").strip()
            r["hosting"]["expiraceDatum"] = to_iso_date(row.get("hosting_expirace"))
            r["hosting"]["sslExpiraceDatum"] = to_iso_date(row.get("hosting_ssl_expirace"))
            r["hosting"]["prijata"]["cena"] = int(row.get("hosting_prijata_cena", 0) or 0)
            r["hosting"]["prijata"]["perioda"] = str(row.get("hosting_prijata_perioda", "ročně") or "ročně")
            r["hosting"]["prijata"]["datumSplatnosti"] = to_iso_date(row.get("hosting_prijata_splatnost"))
            h_pr_paid = bool(row.get("hosting_prijata_zaplaceno", False))
            set_paid_status(r, "hosting", "prijata", h_pr_paid)
            r["hosting"]["vydana"]["cena"] = int(row.get("hosting_vydana_cena", 0) or 0)
            r["hosting"]["vydana"]["perioda"] = str(row.get("hosting_vydana_perioda", "ročně") or "ročně")
            r["hosting"]["vydana"]["sablona"] = str(row.get("hosting_vydana_sablona", "") or "").strip()
            h_sent = bool(row.get("hosting_vydana_odeslano", False))
            r["hosting"]["vydana"]["odeslanoDatum"] = today_str() if h_sent else None
            h_paid = bool(row.get("hosting_vydana_zaplaceno", False))
            set_paid_status(r, "hosting", "vydana", h_paid)

            r["domena"]["spravujeme"] = bool(row.get("domena_spravujeme", False))
            r["domena"]["poskytovatel"] = str(row.get("domena_poskytovatel", "") or "").strip()
            r["domena"]["expiraceDatum"] = to_iso_date(row.get("domena_expirace"))
            r["domena"]["prijata"]["cena"] = int(row.get("domena_prijata_cena", 0) or 0)
            r["domena"]["prijata"]["perioda"] = str(row.get("domena_prijata_perioda", "ročně") or "ročně")
            r["domena"]["prijata"]["datumSplatnosti"] = to_iso_date(row.get("domena_prijata_splatnost"))
            d_pr_paid = bool(row.get("domena_prijata_zaplaceno", False))
            set_paid_status(r, "domena", "prijata", d_pr_paid)
            r["domena"]["vydana"]["cena"] = int(row.get("domena_vydana_cena", 0) or 0)
            r["domena"]["vydana"]["perioda"] = str(row.get("domena_vydana_perioda", "ročně") or "ročně")
            r["domena"]["vydana"]["sablona"] = str(row.get("domena_vydana_sablona", "") or "").strip()
            d_sent = bool(row.get("domena_vydana_odeslano", False))
            r["domena"]["vydana"]["odeslanoDatum"] = today_str() if d_sent else None
            d_paid = bool(row.get("domena_vydana_zaplaceno", False))
            set_paid_status(r, "domena", "vydana", d_paid)
            append_audit_changes(r, before, r, actor="dashboard")

        save_records(records)
        st.success("Změny z Dashboardu uloženy.")
        st.rerun()


def render_database(records):
    st.subheader("Databáze webů")
    with st.expander("Nový záznam s kompletními údaji", expanded=False):
        with st.form("database_add_record_form"):
            base = create_empty_record()
            c1, c2 = st.columns(2)
            base["klient"] = c1.text_input("Klient", base["klient"])
            base["web"] = c2.text_input("Web / doména", base["web"])
            c3, c4 = st.columns(2)
            base["kategorie"] = c3.selectbox("Kategorie", options=["klientská", "interní"])
            base["kontakt"] = c4.text_input("Kontakt", base["kontakt"])
            c5, c6, c7 = st.columns(3)
            base["spravce"] = c5.text_input("Správce", base["spravce"])
            stitky_text = c6.text_input("Štítky", ", ".join(base["stitky"]))
            base["aktivni"] = c7.checkbox("Aktivní", value=base["aktivni"])
            base["stitky"] = [tag.strip() for tag in stitky_text.split(",") if tag.strip()]
            base["poznamka"] = st.text_input("Poznámka", base["poznamka"])

            for typ in ("hosting", "domena"):
                st.markdown(f"**{('Hosting' if typ == 'hosting' else 'Doména')}**")
                svc = base[typ]
                svc["spravujeme"] = st.checkbox(
                    f"Spravujeme {typ}",
                    value=svc["spravujeme"],
                    key=f"new_{typ}_spravujeme",
                )
                svc["vydana"]["fakturujeme"] = st.checkbox(
                    f"Fakturujeme klientovi ({typ})",
                    value=svc["vydana"]["fakturujeme"],
                    key=f"new_{typ}_fakturujeme",
                )
                if svc["spravujeme"] or svc["vydana"]["fakturujeme"]:
                    a1, a2 = st.columns(2)
                    svc["poskytovatel"] = a1.text_input(
                        f"Poskytovatel ({typ})",
                        svc["poskytovatel"],
                        key=f"new_{typ}_provider",
                    )
                    svc["kontaktSpravy"] = a2.text_input(
                        f"Kontakt správy ({typ})",
                        svc["kontaktSpravy"],
                        key=f"new_{typ}_kontakt",
                    )
                    b1, b2, b3 = st.columns(3)
                    svc["prijata"]["cena"] = int(
                        b1.number_input(
                            f"Přijatá cena ({typ})",
                            min_value=0,
                            value=int(svc["prijata"]["cena"]),
                            key=f"new_{typ}_prijata_cena",
                        )
                    )
                    svc["vydana"]["cena"] = int(
                        b2.number_input(
                            f"Vydaná cena ({typ})",
                            min_value=0,
                            value=int(svc["vydana"]["cena"]),
                            key=f"new_{typ}_vydana_cena",
                        )
                    )
                    svc["prijata"]["perioda"] = b3.selectbox(
                        f"Perioda ({typ})",
                        options=["měsíčně", "čtvrtletně", "ročně"],
                        key=f"new_{typ}_perioda",
                    )
                    c1, c2 = st.columns(2)
                    svc["prijata"]["datumSplatnosti"] = c1.date_input(
                        f"Splatnost přijaté ({typ})",
                        value=parse_date(svc["prijata"]["datumSplatnosti"]) or date.today(),
                        key=f"new_{typ}_splatnost",
                    ).isoformat()
                    svc["expiraceDatum"] = c2.date_input(
                        f"Expirace služby ({typ})",
                        value=parse_date(svc["expiraceDatum"]) or date.today(),
                        key=f"new_{typ}_expirace",
                    ).isoformat()
                    if typ == "hosting":
                        svc["sslExpiraceDatum"] = st.date_input(
                            "SSL expirace (hosting)",
                            value=parse_date(svc["sslExpiraceDatum"]) or date.today(),
                            key="new_hosting_ssl_expirace",
                        ).isoformat()
                    svc["vydana"]["sablona"] = st.text_input(
                        f"Šablona / odkaz faktury ({typ})",
                        svc["vydana"]["sablona"],
                        key=f"new_{typ}_sablona",
                    )
                    svc["pristupyPoznamka"] = st.text_input(
                        f"Přístupy / poznámka ({typ})",
                        svc["pristupyPoznamka"],
                        key=f"new_{typ}_poznamka",
                    )

            submitted = st.form_submit_button("Uložit nový záznam", type="primary")

        if submitted:
            success, message = save_new_record(records, base)
            if success:
                st.success(message)
                st.rerun()
            st.error(message)

    query = st.text_input("Hledat web nebo klienta", "")
    category_filter = st.selectbox("Kategorie", options=["vše", "klientská", "interní"])
    q = query.lower().strip()
    filtered = records
    if category_filter != "vše":
        filtered = [r for r in filtered if r.get("kategorie", "klientská") == category_filter]
    if q:
        filtered = [
            r
            for r in filtered
            if q in r["web"].lower() or q in r["klient"].lower() or q in ", ".join(r.get("stitky", [])).lower()
        ]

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
                "Kategorie": r.get("kategorie", "klientská"),
                "Správce": r.get("spravce", "") or "-",
                "Štítky": ", ".join(r.get("stitky", [])) or "-",
                "Aktivní": "Ano" if r["aktivni"] else "Ne",
                "Hosting": "Ano" if r["hosting"]["spravujeme"] else "Ne",
                "Hosting poskytovatel": r["hosting"]["poskytovatel"] or "-",
                "Hosting příští splatnost": fmt(calculate_next_due(r["hosting"])),
                "Hosting SSL": fmt(r["hosting"].get("sslExpiraceDatum")),
                "Hosting přijatá": "✓" if r["hosting"]["prijata"]["zaplaceno"] else "✗",
                "Hosting odeslána": "✓" if r["hosting"]["vydana"]["odeslanoDatum"] else "✗",
                "Hosting uhrazena": "✓" if r["hosting"]["vydana"]["zaplaceno"] else "✗",
                "Doména": "Ano" if r["domena"]["spravujeme"] else "Ne",
                "Doména poskytovatel": r["domena"]["poskytovatel"] or "-",
                "Doména expirace": fmt(r["domena"].get("expiraceDatum")),
                "Doména příští splatnost": fmt(calculate_next_due(r["domena"])),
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
                    "Kategorie": r.get("kategorie", "klientská"),
                    "Typ": "Hosting" if typ == "hosting" else "Doména",
                    "Poskytovatel": svc["poskytovatel"] or "-",
                    "Cena": svc["prijata"]["cena"],
                    "Splatnost": fmt(svc["prijata"]["datumSplatnosti"]),
                    "Příští splatnost": fmt(calculate_next_due(svc)),
                    "Stav": "Zaplaceno" if svc["prijata"]["zaplaceno"] else "Nezaplaceno",
                }
            )
            if svc["vydana"]["fakturujeme"]:
                vydane.append(
                    {
                        "Web": r["web"],
                        "Kategorie": r.get("kategorie", "klientská"),
                        "Typ": "Hosting" if typ == "hosting" else "Doména",
                        "Cena": svc["vydana"]["cena"],
                        "Šablona": svc["vydana"]["sablona"] or "-",
                        "Příští fakturace": fmt(calculate_next_due(svc)),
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
                "Kategorie": e.get("kategorie", "klientská"),
                "Typ": e["typ"],
                "Směr": e["smer"],
                "Do splatnosti": urgency_label(e["days"]),
                "Stav": "Zaplaceno" if e["zaplaceno"] else "Nezaplaceno",
            }
        )

    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def render_alerts(upcoming, expiry_alerts):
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

    critical_expiry = [item for item in expiry_alerts if item["Priorita"] <= 60]
    if critical_expiry:
        st.markdown("#### EXPIRACE A SSL")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Web": item["Web"],
                        "Klient": item["Klient"],
                        "Kategorie": item["Kategorie"],
                        "Typ": item["Typ"],
                        "Událost": item["Událost"],
                        "Datum": item["Datum"],
                        "Do termínu": item["Do termínu"],
                    }
                    for item in critical_expiry
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )


def render_payment_history(records):
    st.subheader("Historie plateb")
    history = build_payment_history(records)
    if not history:
        st.info("Historie plateb je zatím prázdná.")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Záznamů", len(history))
    c2.metric("Přijaté", sum(1 for item in history if item["Směr"] == "Přijatá"))
    c3.metric("Vydané", sum(1 for item in history if item["Směr"] == "Vydaná"))

    history_df = pd.DataFrame(history)
    st.dataframe(
        history_df.drop(columns=["DatumSort"]),
        use_container_width=True,
        hide_index=True,
    )


def render_audit_log(records):
    st.subheader("Audit log změn")
    rows = build_audit_rows(records)
    if not rows:
        st.info("Audit log je zatím prázdný.")
        return
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render_editor(records):
    st.sidebar.markdown("### Editace záznamu")
    options = ["Nový záznam"] + [f"{r['web']} ({r['id']})" for r in records]
    choice = st.sidebar.selectbox("Vyber záznam", options=options)

    if choice == "Nový záznam":
        base = {
            "id": str(int(datetime.now().timestamp())),
            "klient": "",
            "kategorie": "klientská",
            "web": "",
            "kontakt": "",
            "spravce": "",
            "stitky": [],
            "auditLog": [],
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
        base["kategorie"] = st.selectbox(
            "Kategorie",
            options=["klientská", "interní"],
            index=["klientská", "interní"].index(base.get("kategorie", "klientská")),
        )
        if selected_client == "Nový klient":
            base["klient"] = st.text_input("Název nového klienta", base["klient"])
        else:
            base["klient"] = selected_client
        base["web"] = st.text_input("Web", base["web"])
        base["kontakt"] = st.text_input("Kontakt", base["kontakt"])
        base["spravce"] = st.text_input("Správce", base.get("spravce", ""))
        tags_text = st.text_input("Štítky (čárkou)", ", ".join(base.get("stitky", [])))
        base["stitky"] = [tag.strip() for tag in tags_text.split(",") if tag.strip()]
        base["aktivni"] = st.checkbox("Aktivní", base["aktivni"])
        base["poznamka"] = st.text_input("Poznámka", base["poznamka"])

        for typ in ("hosting", "domena"):
            st.markdown(f"**{('Hosting' if typ == 'hosting' else 'Doména')}**")
            svc = base[typ]
            svc["spravujeme"] = st.checkbox(f"Spravujeme {typ}", svc["spravujeme"], key=f"spr_{typ}_{base['id']}")
            if svc["spravujeme"]:
                svc["poskytovatel"] = st.text_input(f"Poskytovatel ({typ})", svc["poskytovatel"], key=f"pos_{typ}_{base['id']}")
                svc["kontaktSpravy"] = st.text_input(
                    f"Kontakt správy ({typ})", svc.get("kontaktSpravy", ""), key=f"ks_{typ}_{base['id']}"
                )
                svc["pristupyPoznamka"] = st.text_input(
                    f"Přístupy / poznámka ({typ})", svc.get("pristupyPoznamka", ""), key=f"pp_{typ}_{base['id']}"
                )
                svc["expiraceDatum"] = st.date_input(
                    f"Expirace služby ({typ})",
                    value=parse_date(svc.get("expiraceDatum")) or date.today(),
                    key=f"ex_{typ}_{base['id']}",
                ).isoformat()
                if typ == "hosting":
                    svc["sslExpiraceDatum"] = st.date_input(
                        f"SSL expirace ({typ})",
                        value=parse_date(svc.get("sslExpiraceDatum")) or date.today(),
                        key=f"ssl_{typ}_{base['id']}",
                    ).isoformat()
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
        before = copy.deepcopy(records[edit_idx]) if edit_idx is not None else None
        if edit_idx is None:
            records.append(base)
        else:
            records[edit_idx] = base
        if before is not None:
            append_audit_changes(records[edit_idx], before, records[edit_idx], actor="editor")
        else:
            records[-1]["auditLog"].append(
                {
                    "cas": datetime.now().isoformat(timespec="seconds"),
                    "pole": "record",
                    "puvodni": "",
                    "nova": "vytvořen",
                    "uzivatel": "editor",
                }
            )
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
    expiry_alerts = build_expiry_alerts(records)

    render_editor(records)

    t1, t2, t3, t4, t5, t6, t7 = st.tabs(
        ["Dashboard", "Databáze", "Faktury", "Kalendář", "Upozornění", "Historie plateb", "Audit log"]
    )
    with t1:
        render_dashboard(records, alerts, expiry_alerts)
    with t2:
        render_database(records)
    with t3:
        render_faktury(records)
    with t4:
        render_kalendar(upcoming)
    with t5:
        render_alerts(upcoming, expiry_alerts)
    with t6:
        render_payment_history(records)
    with t7:
        render_audit_log(records)


if __name__ == "__main__":
    main()
