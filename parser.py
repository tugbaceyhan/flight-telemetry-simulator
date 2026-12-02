import csv
from pathlib import Path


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

    valid_records = []
    corrupt_rows = []

    with open(file_path, mode="r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        # Sütun başlıkları eksik mi kontrol edelim
        if not reader.fieldnames or not all(col in reader.fieldnames for col in required_fields):
            print("Hata: CSV başlıkları beklenen formatta değil.")
            return

        for line_num, row in enumerate(reader, start=2):  # 1. satır başlık olduğu için 2'den başlar
            try:
                # Herhangi bir beklenen alan None veya boşsa bozuk satır sayalım
                if any(row.get(col) is None or str(row.get(col)).strip() == "" for col in required_fields):
                    raise ValueError("Eksik sütun değeri")

                record = {
                    "timestamp": row["timestamp"].strip(),
                    "elapsed_s": float(row["elapsed_s"]),
                    "altitude_m": float(row["altitude_m"]),
                    "velocity_mps": float(row["velocity_mps"]),
                    "temperature_c": float(row["temperature_c"]),
                    "battery_v": float(row["battery_v"]),
                }
                valid_records.append(record)

            except (ValueError, TypeError) as err:
                corrupt_rows.append((line_num, row, str(err)))

    print(f"Geçerli kayıt sayısı : {len(valid_records)}")
    print(f"Bozuk / atlanan satır: {len(corrupt_rows)}")

    if corrupt_rows:
        print("\nAtlanan bozuk satırlar:")
        for line_num, raw_row, reason in corrupt_rows:
            print(f"  - Satır {line_num}: {raw_row} -> Sebep: {reason}")

    if valid_records:
        max_alt_record = max(valid_records, key=lambda r: r["altitude_m"])
        avg_velocity = sum(r["velocity_mps"] for r in valid_records) / len(valid_records)
        min_battery = min(r["battery_v"] for r in valid_records)
        duration_s = valid_records[-1]["elapsed_s"] - valid_records[0]["elapsed_s"]

        print("\n--- Uçuş Özeti ---")
        print(f"Toplam süre       : {duration_s:.1f} sn")
        print(f"Maksimum irtifa   : {max_alt_record['altitude_m']:.2f} m (t = {max_alt_record['elapsed_s']:.1f} sn)")
        print(f"Ortalama hız      : {avg_velocity:.2f} m/s")
        print(f"En düşük batarya   : {min_battery:.2f} V")


if __name__ == "__main__":
    parse_telemetry()