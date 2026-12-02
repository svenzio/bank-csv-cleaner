"""
bank-csv-cleaner
Script Python d'automatisation qui nettoie un relevé d'opérations CSV,
supprime les doublons, signale les anomalies, catégorise les dépenses
et génère un rapport de synthèse (CSV + JSON).
"""

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

CATEGORY_RULES = {
    "Alimentation": ["carrefour", "auchan", "lidl", "boulangerie", "leclerc", "restaurant"],
    "Transport": ["sncf", "ilevia", "metro", "uber", "essence", "ratp"],
    "Abonnements": ["spotify", "netflix", "orange", "free", "sfr", "bouygues"],
    "Revenus": ["virement", "salaire", "bourse", "remboursement"],
}


def normalize_date(raw_date: str) -> str:
    """Convertit une date JJ/MM/AAAA ou AAAA-MM-JJ vers le format ISO AAAA-MM-JJ."""
    value = raw_date.strip()
    if not value:
        raise ValueError("date manquante")
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"format de date invalide : {value}")


def normalize_amount(raw_amount: str) -> float:
    """Nettoie un montant texte ('-42,80' ou '-42.80') en float."""
    cleaned = raw_amount.strip().replace(" ", "").replace("€", "").replace(",", ".")
    try:
        return round(float(cleaned), 2)
    except ValueError as exc:
        raise ValueError(f"montant invalide : {raw_amount.strip()}") from exc


def categorize(label: str, amount: float) -> str:
    """Assigne automatiquement une catégorie selon le libellé et le sens de l'opération."""
    lowered = label.lower()
    for category, keywords in CATEGORY_RULES.items():
        if any(kw in lowered for kw in keywords):
            return category
    return "Revenus" if amount > 0 else "Autre"


def process_csv(input_path: Path, alert_threshold: float = 500.0) -> dict:
    """Lit, nettoie et contrôle un fichier CSV d'opérations bancaires."""
    cleaned_rows: list[dict] = []
    anomalies: list[dict] = []
    seen_keys: set[tuple[str, str, float]] = set()
    totals_by_category: dict[str, float] = defaultdict(float)

    with input_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for line_num, row in enumerate(reader, start=2):
            label = " ".join((row.get("libelle") or "").split()).upper()
            try:
                iso_date = normalize_date(row.get("date") or "")
                amount = normalize_amount(row.get("montant") or "")
            except ValueError as err:
                anomalies.append({"ligne": line_num, "motif": str(err), "brut": dict(row)})
                continue

            if not label:
                anomalies.append({"ligne": line_num, "motif": "libellé vide", "brut": dict(row)})
                continue

            dedup_key = (iso_date, label, amount)
            if dedup_key in seen_keys:
                anomalies.append(
                    {"ligne": line_num, "motif": "doublon détecté", "operation": dedup_key}
                )
                continue
            seen_keys.add(dedup_key)

            category = categorize(label, amount)
            if amount < 0 and abs(amount) >= alert_threshold:
                anomalies.append(
                    {
                        "ligne": line_num,
                        "motif": f"dépense élevée (>= {alert_threshold:.2f} EUR)",
                        "libelle": label,
                        "montant": amount,
                    }
                )

            cleaned_rows.append(
                {
                    "date": iso_date,
                    "libelle": label,
                    "categorie": category,
                    "montant": amount,
                }
            )
            totals_by_category[category] = round(totals_by_category[category] + amount, 2)

    total_credits = round(sum(r["montant"] for r in cleaned_rows if r["montant"] > 0), 2)
    total_debits = round(sum(r["montant"] for r in cleaned_rows if r["montant"] < 0), 2)
    net_balance = round(total_credits + total_debits, 2)

    return {
        "operations": cleaned_rows,
        "anomalies": anomalies,
        "synthese": {
            "nb_operations_valides": len(cleaned_rows),
            "nb_anomalies": len(anomalies),
            "total_credits": total_credits,
            "total_debits": total_debits,
            "solde_net": net_balance,
            "par_categorie": dict(sorted(totals_by_category.items())),
        },
    }


def write_outputs(result: dict, output_dir: Path) -> tuple[Path, Path]:
    """Enregistre le CSV nettoyé et le rapport JSON de synthèse."""
    output_dir.mkdir(parents=True, exist_ok=True)
    clean_csv = output_dir / "operations_propres.csv"
    report_json = output_dir / "rapport_synthese.json"

    with clean_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["date", "libelle", "categorie", "montant"], delimiter=";"
        )
        writer.writeheader()
        writer.writerows(result["operations"])

    report_payload = {
        "synthese": result["synthese"],
        "anomalies": result["anomalies"],
    }
    report_json.write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return clean_csv, report_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Nettoyage automatisé, contrôle et synthèse de relevés CSV."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/operations_brutes.csv"),
        help="Fichier CSV source à traiter",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Dossier de sortie pour le CSV nettoyé et le rapport JSON",
    )
    parser.add_argument(
        "--seuil",
        type=float,
        default=500.0,
        help="Seuil d'alerte pour les dépenses élevées en EUR (défaut : 500)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = process_csv(args.input, alert_threshold=args.seuil)
    clean_csv, report_json = write_outputs(result, args.output_dir)

    s = result["synthese"]
    print(f"[OK] {s['nb_operations_valides']} opérations valides | {s['nb_anomalies']} anomalie(s)")
    print(
        f"     Crédits : +{s['total_credits']:.2f} € | Débits : {s['total_debits']:.2f} € | Solde net : {s['solde_net']:.2f} €"
    )
    print(f"[Export] CSV nettoyé  : {clean_csv}")
    print(f"[Export] Rapport JSON : {report_json}")


if __name__ == "__main__":
    main()
