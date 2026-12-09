import csv
import math
import random
from datetime import datetime, timedelta


def generate_telemetry(filename: str = "telemetry_log.csv", steps: int = 100) -> None:
    start_time = datetime(2026, 11, 25, 10, 0, 0)
    fieldnames = [
        "timestamp",
        "elapsed_s",
        "altitude_m",
        "velocity_mps",
        "temperature_c",
        "battery_v",
    ]

    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for i in range(steps):
            elapsed = i * 0.5
            current_time = start_time + timedelta(seconds=elapsed)

            phase = i / max(steps - 1, 1)
            altitude = max(0.0, 500.0 * math.sin(math.pi * phase) + random.uniform(-1.5, 1.5))
            velocity = max(0.0, 45.0 * math.cos(math.pi * (phase - 0.25)) + random.uniform(-2.0, 2.0))
            temperature = 22.0 - (altitude * 0.0065) + random.uniform(-0.3, 0.3)
            battery = max(10.5, 16.8 - (phase * 1.4) + random.uniform(-0.05, 0.05))

            # --- 3. HAFTA TEST ENJEKSİYONLARI ---
            # 1) Sensör sıçraması (Barometre glitch: aniden +250m yukarı fırlama)
            if i == 20:
                altitude += 250.0

            # 2) Ayrıştırıcıyı test etmek için formatı bozuk veri satırı
            if i == 37:
                file.write("2026-11-25T10:00:18.500000,18.5,CORRUPT_DATA\n")
                continue

            # 3) Ani güç hattı voltaj çöküşü (Delta voltaj anomalisi)
            if i == 55:
                battery = 11.2

            # 4) Fiziksel sınır dışı aşırı sıcaklık (Statik limit anomalisi)
            if i == 75:
                temperature = 145.0

            writer.writerow({
                "timestamp": current_time.isoformat(),
                "elapsed_s": f"{elapsed:.1f}",
                "altitude_m": f"{altitude:.2f}",
                "velocity_mps": f"{velocity:.2f}",
                "temperature_c": f"{temperature:.2f}",
                "battery_v": f"{battery:.2f}",
            })


if __name__ == "__main__":
    generate_telemetry()
    print("telemetry_log.csv başarıyla oluşturuldu.")