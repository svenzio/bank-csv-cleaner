"""Tests unitaires pour bank-csv-cleaner."""

import tempfile
import unittest
from pathlib import Path

from cleaner import categorize, normalize_amount, normalize_date, process_csv, write_outputs


class TestBankCsvCleaner(unittest.TestCase):
    def test_normalize_date_and_amount(self) -> None:
        self.assertEqual(normalize_date("02/11/2026"), "2026-11-02")
        self.assertEqual(normalize_amount(" -42,80 € "), -42.8)

    def test_categorize(self) -> None:
        self.assertEqual(categorize("CARREFOUR CITY", -25.0), "Alimentation")
        self.assertEqual(categorize("SNCF VOYAGEURS", -18.5), "Transport")
        self.assertEqual(categorize("INCONNU", 100.0), "Revenus")

    def test_process_csv_detects_duplicates_and_anomalies(self) -> None:
        sample = (
            "date;libelle;montant\n"
            "01/11/2026;CARREFOUR;-20,00\n"
            "01/11/2026;CARREFOUR;-20,00\n"
            ";SANS DATE;-10,00\n"
            "02/11/2026;GROS ACHAT;-600,00\n"
            "03/11/2026;VIREMENT;1000,00\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "in.csv"
            src.write_text(sample, encoding="utf-8")
            result = process_csv(src, alert_threshold=500.0)

            self.assertEqual(result["synthese"]["nb_operations_valides"], 3)
            self.assertEqual(result["synthese"]["nb_anomalies"], 3)
            self.assertEqual(result["synthese"]["solde_net"], 380.0)

            clean_csv, report_json = write_outputs(result, Path(tmpdir) / "out")
            self.assertTrue(clean_csv.exists())
            self.assertTrue(report_json.exists())


if __name__ == "__main__":
    unittest.main()
