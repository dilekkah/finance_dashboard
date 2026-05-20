
# Şişecam Dashboard (Streamlit)

Proje Konusu: Şişecam (SISE) Finansal ve Makroekonomik Analiz Paneli

Hazırlayan: Grup 4
- Dilara Toraman : 0515220013
- Dilek Kahrıman : 0515230046
- Sema Gökay : 0515220010

Bölüm: Yönetim Bilişim Sistemleri (YBS)

--

VERİ KAYNAKLARI (Hafta 2)

Veri kaynaklarının belirlenmesinde API desteği, düzenli güncellenme sıklığı ve Excel/Power BI entegrasyon kolaylığı ön planda tutuldu. Aşağıdaki kaynaklar tercih edildi:

| Veri Türü | Veri Kaynağı | Kullanım Amacı |
|---|---|---|
| Politika faiz oranı | TCMB | Para politikası analizi |
| Gösterge tahvil faiz oranı | TCMB EVDS | Piyasa faiz analizi |
| Uzun vadeli tahvil faiz oranı | TCMB EVDS | Uzun vadeli risk analizi |
| Enflasyon verileri | TÜİK | Makroekonomik değerlendirme |
| Döviz kuru | TCMB EVDS / Yahoo Finance | Kur hareketlerinin analizi |
| Altın fiyatları | Investing / Yahoo Finance | Alternatif yatırım araçları analizi |
| GSYH büyüme oranı | TÜİK | Ekonomik büyüme ölçümü |
| Hisse fiyat verileri | Yahoo Finance (yfinance) | Beta ve getiri hesaplamaları |
| Finansal tablolar | KAP / yfinance | Şirket performans analizi |

Structure:
- `data_fetch.py`: veri çekme yardımcıları ve metrik hesapları
- `sisecam_data_collector.py`: Şişecam için fiyat, teknik gösterge, makro veri ve master CSV üretimi
- `app.py`: Streamlit dashboard
- `requirements.txt`: Python bağımlılıkları

Notlar:
- Ortam değişkenleri `.env` dosyasından otomatik yüklenir. `TICKER`, `YFINANCE_API_KEY`, `YAHOO_FINANCE_API_KEY` ve `EVDS_API_KEY` değişkenleri için `.env.example` dosyasını referans alabilirsiniz.
- `yfinance` paketinin standart `yf.Ticker()` kullanımı API key gerektirmez. `YFINANCE_API_KEY` / `YAHOO_FINANCE_API_KEY` alanları, Yahoo Finance için ayrıca kullandığınız ücretli/harici bir sağlayıcı varsa hazır tutulur.
- TCMB EVDS ve TÜİK gibi resmi veri servisleri için API anahtarı gerekebilir. `data_fetch.py` içinde EVDS için `EVDS_API_KEY` adlı bir ortam değişkeni beklenebilir. Anahtarınız yoksa yedek (yfinance veya CSV) kullanılır.
- KAP verileri için scraping veya KAP'ın sunduğu servislerin kullanımı gerekebilir; yfinance ile bulunmayan finansallar için KAP'dan alınan raporlar en güvenilir kaynaktır.

Hızlı çalıştırma:

```bash
python -m pip install -r requirements.txt
python sisecam_data_collector.py
streamlit run app.py
```

`sisecam_data_collector.py` çalıştırıldığında `data/master_data.csv` oluşur. Streamlit uygulaması `SISE.IS` ve günlük interval seçiliyken bu dosyayı otomatik kullanır; dosya yoksa canlı `yfinance` verisine döner.
