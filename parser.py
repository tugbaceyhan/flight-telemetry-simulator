import csv
from pathlib import Path

from validator import format_reasons, validate_record


def parse_telemetry(filename: str = "telemetry_log.csv") -> None:
    file_path = Path(filename)
    if not file_path.exists():
        print(f"Hata: '{filename}' bulunamadı. Önce simulator.py dosyasını çalıştır.")
        return

    required_fields = [
        "timestamp",
        "elapsed_s",
        "altitude_m",
        "velocity_mps",
        "temperature_c",
        "battery_v",
    ]

    numeric_fields = [
        "elapsed_s",
        "altitude_m",
        "velocity_mps",
        "temperature_c",
        "battery_v",
    ]

    valid_records: list[dict[str, float | str]] = []
    corrupt_rows: list[tuple[int, dict[str, str | None], str]] = []
    anomaly_rows: list[tuple[int, dict[str, float | str], str]] = []
    prev_valid_record: dict[str, float] | None = None

    with file_path.open(mode="r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)

        if reader.fieldnames is None:
            print("Hata: CSV dosyası boş veya başlık satırı eksik.")
            return

        missing_headers = [col for col in required_fields if col not in reader.fieldnames]
        if missing_headers:
            print(f"Hata: Eksik sütunlar var -> {missing_headers}")
            return

        for row_number, row in enumerate(reader, start=2):
            try:
                numeric_record: dict[str, float] = {}
                for field in numeric_fields:
                    raw_val = row.get(field)
                    if raw_val is None or raw_val.strip() == "":
                        raise ValueError(f"boş alan: {field}")
                    numeric_record[field] = float(raw_val)

                is_valid, reasons = validate_record(numeric_record, prev_valid_record)

                if is_valid:
                    full_record: dict[str, float | str] = {
                        "timestamp": str(row.get("timestamp", "")),
                        **numeric_record,
                    }
                    valid_records.append(full_record)
                    prev_valid_record = numeric_record
                else:
                    anomaly_record: dict[str, float | str] = {
                        "timestamp": str(row.get("timestamp", "")),
                        **numeric_record,
                    }
                    anomaly_rows.append((row_number, anomaly_record, format_reasons(reasons)))

            except (ValueError, TypeError) as exc:
                corrupt_rows.append((row_number, row, str(exc)))

    print("\n=== TELEMETRİ ANALİZ RAPORU (HAFTA 2) ===")
    print(f"Geçerli kayıt sayısı : {len(valid_records)}")
    print(f"Anomali kayıt sayısı : {len(anomaly_rows)}")
    print(f"Bozuk satır sayısı   : {len(corrupt_rows)}")

    if anomaly_rows:
        print("\n--- Yakalanan Anomaliler (Fiziksel / Zaman) ---")
        for row_num, _, reason_text in anomaly_rows:
            print(f"Satır {row_num}: {reason_text}")

    if corrupt_rows:
        print("\n--- Yakalanan Bozuk Satırlar (Tip / Format) ---")
        for row_num, _, err_msg in corrupt_rows:
            print(f"Satır {row_num}: {err_msg}")

    if valid_records:
        max_altitude = max(float(r["altitude_m"]) for r in valid_records)
        avg_velocity = sum(float(r["velocity_mps"]) for r in valid_records) / len(valid_records)
        min_battery = min(float(r["battery_v"]) for r in valid_records)

        print("\n--- Geçerli Veri Özeti ---")
        print(f"Maksimum İrtifa : {max_altitude:.2f} m")
        print(f"Ortalama Hız    : {avg_velocity:.2f} m/s")
        print(f"Minimum Batarya : {min_battery:.2f} V")
    else:
        print("\nUyarı: Özet hesaplamak için geçerli kayıt bulunamadı.")


if __name__ == "__main__":
    parse_telemetry()