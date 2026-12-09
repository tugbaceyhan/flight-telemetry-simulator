# Flight Telemetry Simulator & Parser

Uçuş telemetri verilerini fiziksel kısıtlamalara uygun olarak simüle eden, ayrıştıran (parse), dinamik anomali tespiti yapan ve kara kutu (black-box) raporları üreten Python projesi.

## Proje Mimarisi

- `simulator.py`: Uluslararası Standart Atmosfer (ISA) modeline dayalı uçuş verisi üretir ve test amaçlı sensör/format anomalileri enjekte eder.
- `validator.py`: Telemetri paketlerini statik fiziksel sınırlar (irtifa, hız, sıcaklık, voltaj) ve ardışık paketler arası değişim hızları (delta kontrolleri) açısından doğrular.
- `parser.py`: Ham CSV verilerini işler, bozuk satırları ayıklar, uçuş fazlarını (tırmanış/seyir/alçalış) analiz eder ve kara kutu çıktılarını (`anomalies_report.csv`, `flight_summary.json`) oluşturur.

## Kurulum ve Kullanım

1. Simülasyon verisini üretin:
   ```bash
   python3 simulator.py