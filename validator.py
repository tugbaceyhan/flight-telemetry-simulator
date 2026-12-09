from typing import Any

# Platform ve görev dinamiğine göre fiziksel sınırlar (alt, üst)
TELEMETRY_LIMITS: dict[str, tuple[float, float]] = {
    "elapsed_s": (0.0, 86400.0),      # 0 sn ile 24 saat arası
    "altitude_m": (0.0, 12000.0),      # Kalkış referansına göre 0 m ile 12 km arası
    "velocity_mps": (0.0, 343.0),      # 0 m/s ile yaklaşık ses hızı arası
    "temperature_c": (-60.0, 120.0),   # Ortam/parça çalışma aralığı
    "battery_v": (0.1, 25.2),          # Örnek: 6S pil aralığı (0.1V altı kopuk/ölü hat varsayımı)
}

# 3. Hafta: Ardışık iki paket arasındaki maksimum fiziksel değişim hızları (saniye başına)
DELTA_LIMITS: dict[str, float] = {
    "max_vertical_speed_mps": 60.0,    # Maksimum dikey hız değişimi (m/s)
    "max_acceleration_mps2": 40.0,     # Maksimum ivme değişimi (m/s^2)
    "max_voltage_drop_vps": 2.0,       # Saniyedeki maksimum voltaj düşüşü (V/s)
}


def validate_record(
    record: dict[str, float],
    prev_record: dict[str, float] | None = None,
) -> tuple[bool, list[str]]:
    """
    Sayıya çevrilmiş tek bir telemetri kaydını:
    1) Fiziksel alt/üst sınırlar (sanity check),
    2) Önceki kayda göre zaman akışı ve ani sensör sıçramaları (delta check)
    açısından kontrol eder.
    Dönüş: (gecerli_mi, sebep_listesi)
    """
    reasons: list[str] = []

    # 1. Fiziksel aralık kontrolü
    for field, (min_val, max_val) in TELEMETRY_LIMITS.items():
        if field not in record:
            reasons.append(f"missing_field:{field}")
            continue

        value = record[field]
        if value < min_val or value > max_val:
            reasons.append(
                f"{field}_out_of_range({value})_not_in_[{min_val},{max_val}]"
            )

    # 2. Zaman akışı ve dinamik değişim (delta) kontrolü (önceki kayıt varsa)
    if prev_record is not None:
        current_elapsed = record.get("elapsed_s")
        previous_elapsed = prev_record.get("elapsed_s")

        if current_elapsed is not None and previous_elapsed is not None:
            dt = current_elapsed - previous_elapsed

            if dt <= 0:
                reasons.append(
                    f"elapsed_time_invalid({previous_elapsed}->{current_elapsed})"
                )
            else:
                # 2a. İrtifa sıçrama kontrolü (Barometre / GPS glitch)
                d_alt = abs(record["altitude_m"] - prev_record["altitude_m"])
                vertical_speed = d_alt / dt
                if vertical_speed > DELTA_LIMITS["max_vertical_speed_mps"]:
                    reasons.append(
                        f"altitude_spike(vertical_speed={vertical_speed:.1f}m/s)"
                    )

                # 2b. Hız sıçrama kontrolü (Pitot tüpü / IMU glitch)
                d_vel = abs(record["velocity_mps"] - prev_record["velocity_mps"])
                accel = d_vel / dt
                if accel > DELTA_LIMITS["max_acceleration_mps2"]:
                    reasons.append(
                        f"velocity_spike(accel={accel:.1f}m/s2)"
                    )

                # 2c. Ani voltaj çöküşü (Güç hattı / ESC kısa devre anomalisi)
                voltage_drop = prev_record["battery_v"] - record["battery_v"]
                drop_rate = voltage_drop / dt
                if drop_rate > DELTA_LIMITS["max_voltage_drop_vps"]:
                    reasons.append(
                        f"sudden_voltage_drop({prev_record['battery_v']}V->{record['battery_v']}V)"
                    )

    is_valid = len(reasons) == 0
    return is_valid, reasons


def format_reasons(reasons: list[str]) -> str:
    """Hata/anormal sebep listesini tek satırda okunabilir metne çevirir."""
    return "; ".join(reasons) if reasons else "ok"