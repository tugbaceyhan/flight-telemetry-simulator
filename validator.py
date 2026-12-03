from typing import Any

# Platform ve görev dinamiğine göre fiziksel sınırlar (alt, üst)
TELEMETRY_LIMITS: dict[str, tuple[float, float]] = {
    "elapsed_s": (0.0, 86400.0),      # 0 sn ile 24 saat arası
    "altitude_m": (0.0, 12000.0),      # Kalkış referansına göre 0 m ile 12 km arası
    "velocity_mps": (0.0, 343.0),      # 0 m/s ile yaklaşık ses hızı arası
    "temperature_c": (-60.0, 120.0),   # Ortam/parça çalışma aralığı
    "battery_v": (0.1, 25.2),          # Örnek: 6S pil aralığı (0.1V altı kopuk/ölü hat varsayımı)
}


def validate_record(
    record: dict[str, float],
    prev_record: dict[str, float] | None = None,
) -> tuple[bool, list[str]]:
    """
    Sayıya çevrilmiş tek bir telemetri kaydını:
    1) Fiziksel alt/üst sınırlar (sanity check),
    2) Önceki kayda göre zamanın geriye gitmemesi (elapsed_s check)
    açısından kontrol eder.
    Dönüş: (gecerli_mi, sebep_listesi)
    """
    reasons: list[str] = []

    # 1. Fiziksel aralık kontrolü
    for field, (min_val, max_val) in TELEMETRY_LIMITS.items():#Sınır değerlerini tek bir yerde toplar. İleride aracın hız sınırı değişirse kodun içindeki onlarca if satırını aramak yerine buradaki tek sayıyı değiştirirsin.
        if field not in record:
            reasons.append(f"missing_field:{field}")
            continue

        value = record[field]
        if value < min_val or value > max_val:
            reasons.append(
                f"{field}_out_of_range({value})_not_in_[{min_val},{max_val}]"
            )

    # 2. Zaman akışı kontrolü (önceki kayıt varsa)
    if prev_record is not None:
        current_elapsed = record.get("elapsed_s")
        previous_elapsed = prev_record.get("elapsed_s")
        if current_elapsed is not None and previous_elapsed is not None:
            if current_elapsed < previous_elapsed:
                reasons.append(
                    f"elapsed_time_went_backwards({previous_elapsed}->{current_elapsed})"
                )

    is_valid = len(reasons) == 0
    return is_valid, reasons


def format_reasons(reasons: list[str]) -> str:
    """Hata/anormal sebep listesini tek satırda okunabilir metne çevirir."""
    return "; ".join(reasons) if reasons else "ok"