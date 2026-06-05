# 🏭 Şişecam (SISE) Finansal & Makroekonomik Analiz Dashboard'u

Bu proje, **Yönetim Bilişim Sistemleri (YBS)** dersi kapsamında Şişecam (SISE) hissesinin finansal performansını ve Türkiye'nin makroekonomik göstergelerini analiz etmek amacıyla geliştirilmiş etkileşimli bir kontrol panelidir (dashboard).

Uygulama, tamamen **harici bir API Key (EVDS vb.) gerektirmeden**, en kararlı kütüphaneler olan **Streamlit** (arayüz) ve **yfinance** (canlı veri) kullanılarak Python ile yazılmıştır.

---

## 📊 Dashboard İçeriği (15 Temel Gösterge)

Proje, hocamız/jüri tarafından talep edilen aşağıdaki **15 göstergeyi** eksiksiz ve hatasız olarak içerir:

### 1. Makroekonomik ve Piyasa Göstergeleri
1. **Piyasa Faiz Oranı (2Y):** 2 yıllık ikincil piyasa gösterge tahvil faiz oranı (KPI Kartı & Grafik).
2. **Uzun Vadeli Tahvil Faiz Oranı (10Y):** 10 yıllık devlet tahvili faiz oranı (KPI Kartı & Grafik).
3. **Getiri Eğrisi (Yield Curve):** Vadelere göre faiz oranlarını gösteren etkileşimli çizgi grafik.
4. **Türkiye Enflasyonu (TÜFE):** TÜİK verilerine dayalı yıllık ve aylık enflasyon trendleri.
5. **Döviz Kurları (USD/TRY & EUR/TRY):** Canlı döviz kuru trendleri (yfinance).
6. **Altın Fiyatları (ons/USD):** Canlı ons altın fiyatı ve grafik analizi (yfinance).
7. **TCMB Politika Faizi:** Karar tarihlerine göre kronolojik politika faizi gelişimi (Bar Grafik).
8. **Türkiye GSYH Büyüme Oranları:** Yıllık ve çeyreklik bazda Türkiye büyüme oranları (YoY %).

### 2. Seçilen Hisse (SISE) Göstergeleri
9. **Anlık Hisse Fiyatı:** SISE hissesinin canlı Borsa İstanbul fiyatı (KPI Kartı).
10. **SISE + BIST 100 Karşılaştırması:** Aynı grafik üzerinde çift eksenli (Dual-Axis) fiyat analizi.
11. **Hisse Betası ($\beta$):** SISE'nin piyasa hassasiyetini gösteren beta katsayısı (KPI Kartı).
12. **Hareketli Ortalama (MA):** Fiyat grafiği üzerine binen ve periyodu ayarlanabilir hareketli ortalama eğrisi.
13. **Çeyreklik Net Kar ve Karlılık Değişimi:** KAP verilerine dayalı çeyreklik kar seviyeleri ve çeyreklik bazda (%) kar değişimi.
14. **Piyasa Değeri / Defter Değeri (PD/DD):** Tarihsel çarpan seviyeleri ve güncel değer karşılaştırması.

### 3. Sektörel Gösterge
15. **Türkiye Cam ve Cam Eşya Üretim Endeksi (TÜİK):** Şişecam'ın içinde bulunduğu sektöre ait fiziksel üretim hacmi trendi (2021=100 bazlı).

---

## 🛠️ Kurulum ve Çalıştırma Rehberi

Uygulamayı kendi bilgisayarınızda çalıştırmak için aşağıdaki adımları takip edebilirsiniz:

### 1. Python Yükleyin
Bilgisayarınızda Python yüklü olmalıdır. Yüklü değilse [python.org](https://www.python.org/downloads/) adresinden en güncel sürümü indirebilirsiniz. (Kurulum esnasında **"Add Python to PATH"** seçeneğini işaretlediğinizden emin olun.)

### 2. Proje Klasörünü Açın
Terminal (macOS/Linux) veya Komut İstemi'ni (CMD - Windows) açıp proje dosyalarının bulunduğu klasöre gidin.
> **İpucu (Windows):** Dosyaların olduğu klasörün adres çubuğuna `cmd` yazıp Enter'a basarak terminali doğrudan o konumda açabilirsiniz.

### 3. Gerekli Kütüphaneleri Yükleyin
Terminale aşağıdaki komutu yazarak gerekli tüm Python paketlerini otomatik olarak yükleyin:
```bash
pip install -r requirements.txt
```

### 4. Dashboard'u Çalıştırın
Kurulum tamamlandıktan sonra uygulamayı başlatmak için şu komutu çalıştırın:
```bash
streamlit run app.py
```
Komut çalıştıktan sonra web tarayıcınızda otomatik olarak `http://localhost:8501` adresi açılacaktır.

---

## 🖥️ Kullanılan Teknolojiler

*   **Python 3**
*   **Streamlit** (Web Arayüzü)
*   **yfinance** (Yahoo Finance Canlı Veri API'si)
*   **Plotly** (Etkileşimli ve Modern Grafik Teknolojisi)
*   **Pandas & NumPy** (Veri İşleme ve Analiz)

---

## 📚 Veri Kaynakları ve Notlar
*   **Canlı Veriler:** Yahoo Finance API (`yfinance`) üzerinden anlık olarak çekilmektedir.
*   **Dönemsel/Statik Veriler:** TÜİK (Türkiye İstatistik Kurumu), TCMB (Türkiye Cumhuriyet Merkez Bankası) ve KAP (Kamuyu Aydınlatma Platformu) resmi açıklamalarından derlenmiştir.
