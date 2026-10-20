import math
import random
import string
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from collections import deque

# Odaların kirlilik durumları
TEMIZ = "Temiz"
KIRLI = "Kirli"

# Robotun yapabileceği eylemler
TEMIZLE = "Temizle"
SAG = "Sağa git"
SOL = "Sola git"
YUKARI = "Yukarı git"
ASAGI = "Aşağı git"

# Yön matrisi (satir, sutun kayma miktarlari)
HAREKETLER = {SAG: (0, 1), SOL: (0, -1), YUKARI: (-1, 0), ASAGI: (1, 0)}

MIN_ODA = 2
MAKS_ODA = 25


# Seçilen oda sayısına göre en uygun matris boyutunu hesaplıyor
def duzen_hesapla(oda_sayisi):
    if oda_sayisi == 2:
        return 1, 2
    en_iyi = None
    for r in range(2, math.isqrt(oda_sayisi) + 1):
        if oda_sayisi % r == 0:
            en_iyi = (r, oda_sayisi // r)
    if en_iyi:
        return en_iyi
    sutun = math.ceil(math.sqrt(oda_sayisi))
    return math.ceil(oda_sayisi / sutun), sutun


# PDF Madde 5: Çok odalı ortam ve sınır kontrolleri
class Yerlesim:
    def __init__(self, oda_sayisi):
        self.oda_sayisi = oda_sayisi
        self.satir, self.sutun = duzen_hesapla(oda_sayisi)
        self._konumlar = [divmod(i, self.sutun) for i in range(oda_sayisi)]
        self._kume = set(self._konumlar)

    def tum_konumlar(self):
        return list(self._konumlar)

    # Odaları A, B, C diye isimlendiriyor
    def ad(self, konum):
        r, c = konum
        idx = r * self.sutun + c
        if idx < len(string.ascii_uppercase):
            return string.ascii_uppercase[idx]
        return "Oda_%d" % (idx + 1)

    # Oda harfinden matris koordinatını buluyor
    def konum(self, ad):
        if ad in string.ascii_uppercase:
            idx = string.ascii_uppercase.index(ad)
        elif ad.startswith("Oda_"):
            idx = int(ad.split("_")[1]) - 1
        else:
            idx = 0
        return divmod(idx, self.sutun)

    # Robot dışarı çıkmasın diye sınır kontrolü
    def icinde_mi(self, konum):
        return konum in self._kume

    # Robotun o an gidebileceği komşu odaları döndürüyor
    def gecerli_hareketler(self, konum):
        sonuc = []
        for eylem, (dr, dc) in HAREKETLER.items():
            yeni = (konum[0] + dr, konum[1] + dc)
            if yeni in self._kume:
                sonuc.append((eylem, yeni))
        return sonuc


# PDF Madde 1 ve 2: Ortam durumu ve kirlenme mekanizması
class Ortam:
    def __init__(self, yerlesim, rng):
        self.yer = yerlesim
        self.rng = rng
        # Odaları baştan rastgele temiz veya kirli atıyoruz
        self.durum = {k: rng.choice([TEMIZ, KIRLI]) for k in yerlesim.tum_konumlar()}
        self.konum = rng.choice(yerlesim.tum_konumlar())

    # Ajanın o an gördüğü oda ve durum (algı)
    def algi(self):
        return (self.yer.ad(self.konum), self.durum[self.konum])

    # Ajanın seçtiği eylemi haritada uyguluyoruz
    def uygula(self, eylem):
        if eylem == TEMIZLE:
            kirliydi = self.durum[self.konum] == KIRLI
            self.durum[self.konum] = TEMIZ
            return kirliydi
        if eylem in HAREKETLER:
            dr, dc = HAREKETLER[eylem]
            yeni = (self.konum[0] + dr, self.konum[1] + dc)
            if self.yer.icinde_mi(yeni):
                self.konum = yeni
        return False

    # PDF Madde 2: Zamanlayıcı çalışınca temiz odayı kirleten kısım
    def rastgele_kirlet(self):
        temizler = [k for k, d in self.durum.items() if d == TEMIZ]
        if not temizler:
            return None
        k = self.rng.choice(temizler)
        self.durum[k] = KIRLI
        return self.yer.ad(k)


# PDF Madde 1'deki sabit kural tablosu
KURAL_TABLOSU = [
    (("A", KIRLI), TEMIZLE),
    (("A", TEMIZ), SAG),
    (("B", KIRLI), TEMIZLE),
    (("B", TEMIZ), SOL),
]


# PDF Madde 1: Basit Refleks Ajan (Hiç hafızası yok, anlık bakıyor)
class BasitRefleksAjan:
    tur = "Basit Refleks"

    def __init__(self, yerlesim, rng):
        self.yer = yerlesim
        self.rng = rng
        self.gerekce = ""

    def karar_ver(self, algi):
        oda, durum = algi
        # 2 odalı şartı varsa doğrudan pdf kural tablosunu çalıştırıyor
        if self.yer.oda_sayisi == 2 and oda in ["A", "B"]:
            eylem = dict(KURAL_TABLOSU)[(oda, durum)]
            self.gerekce = "Kural Tablosu: (%s, %s) -> %s" % (oda, durum, eylem)
            return eylem

        # Çok odalı sistemde anlık algıya göre hareket
        if durum == KIRLI:
            self.gerekce = "Anlık Algı: Oda Kirli -> Temizle"
            return TEMIZLE

        k = self.yer.konum(oda)
        eylem, _ = self.rng.choice(self.yer.gecerli_hareketler(k))
        self.gerekce = "Anlık Algı: Oda Temiz -> Rastgele Yön: %s" % eylem
        return eylem


# PDF Madde 5 (Ek Puan): Model Tabanlı Ajan (Hafızası var)
class ModelTabanliAjan:
    tur = "Model Tabanlı"

    def __init__(self, yerlesim, rng, bayatlama=3):
        self.yer = yerlesim
        self.rng = rng
        self.bayatlama = bayatlama
        self.model = {k: None for k in yerlesim.tum_konumlar()}  # Ajanın iç hafızası
        self.adim = 0
        self.gerekce = ""

    def _modeli_guncelle(self, algi):
        self.adim += 1
        oda, durum = algi
        k = self.yer.konum(oda)
        self.model[k] = (durum, self.adim)
        return k, durum

    # Odanın hafızada ne kadar süredir güncellenmediğini hesaplıyor
    def bayatlik(self, k):
        bilgi = self.model[k]
        return float("inf") if bilgi is None else self.adim - bilgi[1]

    def karar_ver(self, algi):
        k, durum = self._modeli_guncelle(algi)
        oda_adi = self.yer.ad(k)

        if durum == KIRLI:
            self.model[k] = (TEMIZ, self.adim)
            self.gerekce = "İç Model Güncellendi: %s Kirli -> Temizle" % oda_adi
            return TEMIZLE

        # En uzun süredir gitmediği (en bayat) komşuyu seçiyor
        secenekler = self.yer.gecerli_hareketler(k)
        en_bayat = max(self.bayatlik(y) for _, y in secenekler)
        adaylar = [(e, y) for e, y in secenekler if self.bayatlik(y) == en_bayat]
        eylem, secilen_k = self.rng.choice(adaylar)
        self.gerekce = "İç Model: En uzun süredir ziyaret edilmeyen komşu %s seçildi -> %s" % (
            self.yer.ad(secilen_k), eylem)
        return eylem


# PDF Madde 5 (Ek Puan): Amaç Tabanlı Ajan (Hedef seçip BFS ile rota çiziyor)
class AmacTabanliAjan(ModelTabanliAjan):
    tur = "Amaç Tabanlı"

    def __init__(self, yerlesim, rng, bayatlama=3):
        super().__init__(yerlesim, rng, bayatlama)
        self.hedef = None
        self.rota = []
        self.gerekce = ""

    # En kısa yolu bulmak için kullandığım BFS arama algoritması
    def _bfs(self, baslangic, hedef):
        if baslangic == hedef:
            return []
        kuyruk = deque([(baslangic, [])])
        ziyaret = {baslangic}
        while kuyruk:
            pos, yol = kuyruk.popleft()
            for eylem, yeni in self.yer.gecerli_hareketler(pos):
                if yeni == hedef:
                    return yol + [eylem]
                if yeni not in ziyaret:
                    ziyaret.add(yeni)
                    kuyruk.append((yeni, yol + [eylem]))
        return []

    def karar_ver(self, algi):
        k, durum = self._modeli_guncelle(algi)
        oda_adi = self.yer.ad(k)

        if self.hedef == k:
            self.hedef = None

        if durum == KIRLI:
            self.model[k] = (TEMIZ, self.adim)
            self.rota = []
            self.gerekce = "Bulunulan Oda %s Kirli -> Temizle" % oda_adi
            return TEMIZLE

        # Bilinmeyen veya en uzun süredir gidilmeyen odayı hedef seçiyor
        if self.hedef is None:
            bilinmeyenler = [x for x in self.model if self.model[x] is None]
            if bilinmeyenler:
                self.hedef = self.rng.choice(bilinmeyenler)
            else:
                digerleri = [x for x in self.model if x != k]
                if digerleri:
                    self.hedef = max(digerleri, key=lambda h: self.bayatlik(h))
                else:
                    self.hedef = k

        # BFS ile rotayı güncelliyor
        self.rota = self._bfs(k, self.hedef)
        if self.rota:
            eylem = self.rota[0]
            self.gerekce = "AMAÇ: %s Odasına Gitmek (BFS: %s) -> Eylem: %s" % (
                self.yer.ad(self.hedef), " -> ".join(self.rota), eylem)
            return eylem
        else:
            secenekler = self.yer.gecerli_hareketler(k)
            eylem, _ = self.rng.choice(secenekler)
            self.gerekce = "Gezinti: %s" % eylem
            return eylem


# PDF Madde 4: Tkinter Grafik Arayüzü ve Madde 3 Log Ekranı
class Arayuz:
    def __init__(self, root):
        self.root = root
        self.root.title("Yapay Zekâ Projesi 1 - Robot Süpürge Simülasyonu")
        self.root.geometry("1240x680")

        self.calisiyor = False
        self.duraklatildi = False
        self.adim = 0
        self.temizlenen = 0
        self.kirlenen = 0

        self.timer_ajan = None
        self.timer_kir = None
        
        self.ajan_turu = tk.StringVar(value=BasitRefleksAjan.tur)
        self.oda_secim_var = tk.StringVar(value="2 Oda (A - B)")
        self.hiz_ms = tk.IntVar(value=800)
        self.kir_ms = tk.IntVar(value=4000)

        self._arayuz_kur()
        self.rng = random.Random()
        self.sifirla_ortam()
        
        self.root.update_idletasks()
        self.ekran_guncelle()

    def oda_sayisini_al(self):
        txt = self.oda_secim_var.get()
        try:
            val = int(txt.split()[0])
            return max(MIN_ODA, min(MAKS_ODA, val))
        except Exception:
            return 2

    def sifirla_ortam(self):
        n = self.oda_sayisini_al()
        self.yerlesim = Yerlesim(n)
        self.ortam = Ortam(self.yerlesim, self.rng)
        
        tur = self.ajan_turu.get()
        if tur == BasitRefleksAjan.tur:
            self.ajan = BasitRefleksAjan(self.yerlesim, self.rng)
        elif tur == ModelTabanliAjan.tur:
            self.ajan = ModelTabanliAjan(self.yerlesim, self.rng)
        else:
            self.ajan = AmacTabanliAjan(self.yerlesim, self.rng)

    def ayarlari_guncelle(self, *args):
        if not self.calisiyor:
            self.sifirla_ortam()
            self.ekran_guncelle()

    def _arayuz_kur(self):
        # Sol kontrol paneli
        sol_frame = tk.LabelFrame(self.root, text=" Kontrol Paneli ", padx=10, pady=10)
        sol_frame.pack(side="left", fill="y", padx=10, pady=10)

        tk.Label(sol_frame, text="Ajan Türü Seçimi:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 2))
        self.radio_btns = []
        for tur in [BasitRefleksAjan.tur, ModelTabanliAjan.tur, AmacTabanliAjan.tur]:
            rb = tk.Radiobutton(sol_frame, text=tur, variable=self.ajan_turu, value=tur, command=self.ayarlari_guncelle)
            rb.pack(anchor="w")
            self.radio_btns.append(rb)

        tk.Label(sol_frame, text="\nOda Sayısı Seçimi:", font=("Arial", 10, "bold")).pack(anchor="w")
        secenekler = ["2 Oda (A - B)", "3 Oda", "4 Oda", "5 Oda", "6 Oda", "8 Oda", "9 Oda", "10 Oda (2x5)", "12 Oda", "15 Oda", "16 Oda", "20 Oda", "25 Oda"]
        self.combo_oda = ttk.Combobox(sol_frame, values=secenekler, textvariable=self.oda_secim_var, state="readonly", width=18)
        self.combo_oda.pack(anchor="w", pady=2)
        self.combo_oda.bind("<<ComboboxSelected>>", self.ayarlari_guncelle)

        # Hız kaydırakları (scale)
        tk.Label(sol_frame, text="\nAjan Adım Hızı (ms):", font=("Arial", 9)).pack(anchor="w")
        tk.Scale(sol_frame, from_=200, to=2000, variable=self.hiz_ms, orient="horizontal", resolution=100).pack(fill="x")

        tk.Label(sol_frame, text="Kirlenme Aralığı (ms):", font=("Arial", 9)).pack(anchor="w")
        tk.Scale(sol_frame, from_=1000, to=10000, variable=self.kir_ms, orient="horizontal", resolution=500).pack(fill="x")

        # Butonlar
        tk.Label(sol_frame, text="\nSimülasyon Kontrolü:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 2))
        self.btn_baslat = tk.Button(sol_frame, text="▶ Başlat", bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), command=self.baslat)
        self.btn_baslat.pack(fill="x", pady=2)

        self.btn_duraklat = tk.Button(sol_frame, text="❚❚ Duraklat", bg="#FF9800", fg="white", state="disabled", command=self.duraklat)
        self.btn_duraklat.pack(fill="x", pady=2)

        self.btn_durdur = tk.Button(sol_frame, text="■ Durdur", bg="#f44336", fg="white", state="disabled", command=self.durdur)
        self.btn_durdur.pack(fill="x", pady=2)

        # Orta harita paneli
        orta_frame = tk.Frame(self.root)
        orta_frame.pack(side="left", fill="both", expand=True, padx=5, pady=10)

        self.lbl_istatistik = tk.Label(orta_frame, text="Simülasyon Hazır", font=("Arial", 11, "bold"))
        self.lbl_istatistik.pack(pady=2)

        self.lbl_karar = tk.Label(orta_frame, text="Algı ve Karar Durumu: Hazır", font=("Arial", 9, "bold"), fg="#1E88E5")
        self.lbl_karar.pack(pady=(0, 5))

        self.canvas = tk.Canvas(orta_frame, bg="white", relief="sunken", bd=2)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.ekran_guncelle())

        # Sağ panel - PDF Madde 3 Log Ekranı
        sag_frame = tk.LabelFrame(self.root, text=" Algı ve Eylem Günlüğü (Log) ", padx=8, pady=8)
        sag_frame.pack(side="right", fill="both", padx=10, pady=10)

        log_kutu_frame = tk.Frame(sag_frame)
        log_kutu_frame.pack(fill="both", expand=True)

        self.txt_log = tk.Text(log_kutu_frame, width=54, font=("Consolas", 9), wrap="none")
        v_scroll = tk.Scrollbar(log_kutu_frame, orient="vertical", command=self.txt_log.yview)
        h_scroll = tk.Scrollbar(log_kutu_frame, orient="horizontal", command=self.txt_log.xview)
        
        self.txt_log.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.txt_log.pack(side="left", fill="both", expand=True)

        btn_kaydet = tk.Button(sag_frame, text="Günlüğü Kaydet (.txt)", command=self.log_kaydet)
        btn_kaydet.pack(side="bottom", fill="x", pady=(5, 0))

    def zamanlayicilari_temizle(self):
        if self.timer_ajan:
            self.root.after_cancel(self.timer_ajan)
            self.timer_ajan = None
        if self.timer_kir:
            self.root.after_cancel(self.timer_kir)
            self.timer_kir = None

    def kontrolleri_kilitle(self, kilitli):
        durum = "disabled" if kilitli else "readonly"
        self.combo_oda.config(state=durum)
        rb_durum = "disabled" if kilitli else "normal"
        for rb in self.radio_btns:
            rb.config(state=rb_durum)

    def baslat(self):
        self.zamanlayicilari_temizle()
        self.sifirla_ortam()
        self.kontrolleri_kilitle(True)

        self.calisiyor = True
        self.duraklatildi = False
        self.adim = 0
        self.temizlenen = 0
        self.kirlenen = 0

        self.btn_baslat.config(state="disabled")
        self.btn_duraklat.config(state="normal", text="❚❚ Duraklat")
        self.btn_durdur.config(state="normal")

        self.txt_log.delete("1.0", tk.END)
        self.log_yaz("=== Simülasyon Başlatıldı (%s - %d Oda) ===" % (self.ajan.tur, self.yerlesim.oda_sayisi))

        self.ekran_guncelle()
        self.dongu_ajan()
        self.dongu_kirlenme()

    def dongu_ajan(self):
        if not self.calisiyor or self.duraklatildi:
            return

        algi = self.ortam.algi()
        eylem = self.ajan.karar_ver(algi)
        onceki_konum = self.ortam.konum
        temizlendi = self.ortam.uygula(eylem)

        self.adim += 1
        if temizlendi:
            self.temizlenen += 1

        yeni_oda = self.yerlesim.ad(self.ortam.konum) if self.ortam.konum != onceki_konum else ""
        eylem_str = eylem + (" (%s odasına geç)" % yeni_oda if yeni_oda else "")
        
        self.lbl_karar.config(text="Son Algı: Oda %s [%s]  -->  Karar: %s\nGerekçe: %s" % 
                              (algi[0], algi[1], eylem_str, getattr(self.ajan, 'gerekce', '')))
        
        # PDF Madde 3 örnek formatına uygun log
        self.log_yaz("Adım %d | Oda: %s | Algı: %s | Eylem: %s" % 
                     (self.adim, algi[0], algi[1], eylem_str))

        self.ekran_guncelle()
        self.timer_ajan = self.root.after(self.hiz_ms.get(), self.dongu_ajan)

    # PDF Madde 2 kirlenme zamanlayıcısı
    def dongu_kirlenme(self):
        if not self.calisiyor or self.duraklatildi:
            return

        kirletilen_oda = self.ortam.rastgele_kirlet()
        if kirletilen_oda:
            self.kirlenen += 1
            self.log_yaz("[Timer] %s odası yeniden kirlendi!" % kirletilen_oda)
            self.ekran_guncelle()

        self.timer_kir = self.root.after(self.kir_ms.get(), self.dongu_kirlenme)

    def duraklat(self):
        if not self.calisiyor:
            return
        self.duraklatildi = not self.duraklatildi
        if self.duraklatildi:
            self.zamanlayicilari_temizle()
            self.btn_duraklat.config(text="▶ Devam Et")
            self.log_yaz("--- Simülasyon Duraklatıldı ---")
        else:
            self.btn_duraklat.config(text="❚❚ Duraklat")
            self.log_yaz("--- Devam Ediliyor ---")
            self.dongu_ajan()
            self.dongu_kirlenme()

    def durdur(self):
        self.calisiyor = False
        self.zamanlayicilari_temizle()
        self.kontrolleri_kilitle(False)

        self.btn_baslat.config(state="normal")
        self.btn_duraklat.config(state="disabled", text="❚❚ Duraklat")
        self.btn_durdur.config(state="disabled")
        self.log_yaz("=== Simülasyon Durduruldu ===")

    # Ekranı tazeleyen ana çizim metodu
    def ekran_guncelle(self):
        self.canvas.delete("all")
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()

        if W < 50 or H < 50 or not self.ortam or not self.yerlesim:
            return

        self.lbl_istatistik.config(text="Aktif Ajan: %s  |  Toplam Oda: %d  |  Adım: %d  |  Temizlenen: %d  |  Kirlenen: %d" % 
                                   (self.ajan.tur, self.yerlesim.oda_sayisi, self.adim, self.temizlenen, self.kirlenen))

        satir, sutun = self.yerlesim.satir, self.yerlesim.sutun
        kutu_w = W / sutun
        kutu_h = H / satir

        hedef_konum = getattr(self.ajan, "hedef", None)

        for (r, c) in self.yerlesim.tum_konumlar():
            x1, y1 = c * kutu_w, r * kutu_h
            x2, y2 = x1 + kutu_w, y1 + kutu_h

            durum = self.ortam.durum[(r, c)]
            renk = "#FFCDD2" if durum == KIRLI else "#C8E6C9"
            
            kenar_renk = "black"
            kenar_kalinlik = 2
            is_hedef = False
            if hedef_konum and (r, c) == hedef_konum:
                kenar_renk = "#FFD700"
                kenar_kalinlik = 5
                is_hedef = True

            self.canvas.create_rectangle(x1 + 5, y1 + 5, x2 - 5, y2 - 5, fill=renk, outline=kenar_renk, width=kenar_kalinlik)

            oda_adi = self.yerlesim.ad((r, c))
            self.canvas.create_text(x1 + 25, y1 + 22, text=oda_adi, font=("Arial", 11, "bold"))
            
            if is_hedef:
                self.canvas.create_text(x2 - 40, y1 + 22, text="⭐ HEDEF", font=("Arial", 9, "bold"), fill="#D81B60")

            self.canvas.create_text(x1 + kutu_w / 2, y1 + kutu_h / 2 - 10, text=durum, font=("Arial", 10, "bold"))

            # Hafıza durumunun ekran çizimi
            if hasattr(self.ajan, "model") and (r, c) in self.ajan.model:
                m_bilgi = self.ajan.model[(r, c)]
                if m_bilgi:
                    gecen_adim = self.ajan.adim - m_bilgi[1]
                    if gecen_adim == 0:
                        m_metin = "Hafıza: %s (Şimdi)" % m_bilgi[0]
                    else:
                        m_metin = "Hafıza: %s (%d adım önce)" % (m_bilgi[0], gecen_adim)
                else:
                    m_metin = "Hafıza: Bilinmiyor"
                self.canvas.create_text(x1 + kutu_w / 2, y1 + kutu_h / 2 + 10, text=m_metin, font=("Arial", 8), fill="#424242")

            # Mavi dairesel robot çizimi
            if (r, c) == self.ortam.konum:
                rx, ry = x1 + kutu_w / 2, y1 + kutu_h / 2 + 28
                self.canvas.create_oval(rx - 13, ry - 13, rx + 13, ry + 13, fill="#1976D2", outline="black")
                self.canvas.create_text(rx, ry, text="ROBOT", fill="white", font=("Arial", 7, "bold"))

    def log_yaz(self, metin):
        self.txt_log.insert(tk.END, metin + "\n")
        self.txt_log.see(tk.END)

    def log_kaydet(self):
        yol = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Metin Dosyası", "*.txt")])
        if yol:
            with open(yol, "w", encoding="utf-8") as f:
                f.write(self.txt_log.get("1.0", tk.END))
            messagebox.showinfo("Başarılı", "Günlük (.txt) başarıyla kaydedildi.")


# Konsoldan hızlı test etmek için eklendi
def testleri_calistir():
    rng = random.Random(42)
    yer = Yerlesim(2)
    ajan = BasitRefleksAjan(yer, rng)
    for algi, beklenen in KURAL_TABLOSU:
        assert ajan.karar_ver(algi) == beklenen
    print("Test Başarılı: Tüm kurallar doğru çalışıyor.")


if __name__ == "__main__":
    if "--test" in sys.argv:
        testleri_calistir()
    else:
        root = tk.Tk()
        app = Arayuz(root)
        root.mainloop()