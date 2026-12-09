import csv
import json
from pathlib import Path

from validator import format_reasons, validate_record


def analyze_flight_phases(valid_records: list[dict[str, float | str]]) -> dict[str, int | float]:
    """Geçerli telemetri kayıtlarından uçuş fazlarını ve dikey hız istatistiklerini çıkarır."""
    climb_count = 0
    cruise_count = 0
    descent_count = 0
    vertical_speeds: list[float] = []

    for i in range(1, len(valid_records)):
        prev = valid_records[i - 1]
        curr = valid_records[i]

        dt = float(curr["elapsed_s"]) - float(prev["elapsed_s"])
        d_alt = float(curr["altitude_m"]) - float(prev["altitude_m"])

        if dt > 0:
            v_speed = d_alt / dt
            vertical_speeds.append(v_speed)

            if v_speed > 0.5:
                climb_count += 1
            elif v_speed < -0.5:
                descent_count += 1
            else:
                cruise_count += 1

    return {
        "climb_samples": climb_count,
        "cruise_samples": cruise_count,
        "descent_samples": descent_count,
        "max_climb_rate_mps": round(max(vertical_speeds), 2) if vertical_speeds else 0.0,
        "max_descent_rate_mps": round(min(vertical_speeds), 2) if vertical_speeds else 0.0,
    }


def export_blackbox_reports(
    valid_records: list[dict[str, float | str]],
    anomaly_rows: list[tuple[int, dict[str, float | str], str]],
    corrupt_rows_count: int,
    phase_stats: dict[str, int | float],
) -> None:
    """Anomalileri ayrı bir CSV dosyasına, genel uçuş özetini ise JSON kara kutu dosyasına yazar."""
    # 1. Anomalileri CSV olarak dışa aktar (Kara Kutu Hata Kaydı)
    anomaly_file = Path("anomalies_report.csv")
    with anomaly_file.open(mode="w", encoding="utf-8", newline="") as f:
        fieldnames = [
            "row_number",
            "timestamp",
            "elapsed_s",
            "altitude_m",
            "velocity_mps",
            "temperature_c",
            "battery_v",
            "anomaly_reason",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row_num, record, reason in anomaly_rows:
            writer.writerow(
                {
                    "row_number": row_num,
                    "timestamp": record.get("timestamp", ""),
                    "elapsed_s": record.get("elapsed_s", ""),
                    "altitude_m": record.get("altitude_m", ""),
                    "velocity_mps": record.get("velocity_mps", ""),
                    "temperature_c": record.get("temperature_c", ""),
                    "battery_v": record.get("battery_v", ""),
                    "anomaly_reason": reason,
                }
            )

    # 2. Genel Uçuş Özetini JSON olarak kaydet
    summary_data = {
        "total_valid_records": len(valid_records),
        "total_anomalies": len(anomaly_rows),
        "total_corrupt_rows": corrupt_rows_count,
        "flight_phases": phase_stats,
        "telemetry_extremes": {
            "max_altitude_m": round(max((float(r["altitude_m"]) for r in valid_records), default=0.0), 2),
            "avg_velocity_mps": round(
                sum(float(r["velocity_mps"]) for r in valid_records) / len(valid_records), 2
            )
            if valid_records
            else 0.0,
            "min_battery_v": round(min((float(r["battery_v"]) for r in valid_records), default=0.0), 2),
            "max_temperature_c": round(max((float(r["temperature_c"]) for r in valid_records), default=0.0), 2),
        },
    }

    summary_file = Path("flight_summary.json")
    with summary_file.open(mode="w", encoding="utf-8") as jf:
        json.dump(summary_data, jf, indent=4, ensure_ascii=False)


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

    print("\n=== TELEMETRİ ANALİZ RAPORU (HAFTA 3) ===")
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

    phase_stats = analyze_flight_phases(valid_records)

    if valid_records:
        max_altitude = max(float(r["altitude_m"]) for r in valid_records)
        avg_velocity = sum(float(r["velocity_mps"]) for r in valid_records) / len(valid_records)
        min_battery = min(float(r["battery_v"]) for r in valid_records)

        print("\n--- Geçerli Veri Özeti ---")
        print(f"Maksimum İrtifa      : {max_altitude:.2f} m")
        print(f"Ortalama Hız         : {avg_velocity:.2f} m/s")
        print(f"Minimum Batarya      : {min_battery:.2f} V")
        print(f"Maks. Tırmanış Hızı  : {phase_stats['max_climb_rate_mps']} m/s")
        print(f"Maks. Alçalış Hızı   : {phase_stats['max_descent_rate_mps']} m/s")
        print(
            f"Faz Dağılımı (Örnek) : Tırmanış={phase_stats['climb_samples']}, "
            f"Seyir={phase_stats['cruise_samples']}, Alçalış={phase_stats['descent_samples']}"
        )
    else:
        print("\nUyarı: Özet hesaplamak için geçerli kayıt bulunamadı.")

    # 3. Hafta: Kara Kutu Raporlarını Dışa Aktar
    export_blackbox_reports(valid_records, anomaly_rows, len(corrupt_rows), phase_stats)
    print("\n[BİLGİ] Kara kutu çıktıları oluşturuldu: 'anomalies_report.csv' ve 'flight_summary.json'")


if __name__ == "__main__":
    parse_telemetry()