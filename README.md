# Hosting & Domény Dashboard

Streamlit aplikace pro správu webů, domén a hostingů s přehledem faktur (přijaté/vydané), upozorněními a kalendářem plateb.

## Co aplikace umí

- Evidovat weby, domény a hostingy.
- Seskupovat více webů pod jednoho klienta.
- Zobrazit dashboard, databázi, faktury, kalendář a upozornění.
- Rychle upravovat data přímo v dashboardu (`data_editor`).
- Ukládat data do `hosting_domeny_data.json`.
- Načíst/synchronizovat data ze zdrojových CSV:
  - `Převod webů na nové servery 2025 - List 2.csv`
  - `ShopUp - databáze hostingů a domén - domény.csv`
- Při synchronizaci ze CSV zachovat ručně upravené hodnoty (ceny, stavy, odkazy, poznámky).

## Spuštění

```bash
cd /Users/andreahudikova/Downloads/app.py
streamlit run hosting_domeny_app.py
```

## Datové soubory

- Aplikační data: `hosting_domeny_data.json`
- Zdroj importu:
  - `/Users/andreahudikova/Downloads/Převod webů na nové servery 2025 - List 2.csv`
  - `/Users/andreahudikova/Downloads/ShopUp - databáze hostingů a domén - domény.csv`

## Poznámky

- Klient (`klient`) se bere pouze z pole `Firma` v doménovém CSV.
- Pokud `Firma` chybí, zůstává pole klient prázdné.
- Sloupec `Šablona` v přehledu vydaných faktur je klikací odkaz na Caflou fakturu.
