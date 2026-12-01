import streamlit as st
import pandas as pd

st.set_page_config(page_title="Departman Butce & Finansman Modeli", layout="wide")
st.title("Departman Bazli Butceleme ve Finansman Ihtiyaci Simulasyonu")

# --- 1. UST VARSAYIMLAR ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    cari_ciro = st.number_input("Mevcut Yillik Ciro (TL)", min_value=100000.0, value=12000000.0, step=500000.0)
with c2:
    satis_artis_orani = st.slider("Hedef Satis Artisi (%)", min_value=-20, max_value=150, value=35, step=5)
with c3:
    mevcut_nakit = st.number_input("Mevcut Kasa / Banka Nakdi (TL)", min_value=0.0, value=850000.0, step=50000.0)
with c4:
    tahsilat_vadesi = st.number_input("Ortalama Tahsilat Vadesi (Gun)", min_value=0, max_value=180, value=60, step=5)

v1, v2, v3 = st.columns(3)
with v1:
    stok_gun = st.number_input("Ortalama Stok Tutma Suresi (Gun)", min_value=0, max_value=180, value=45, step=5)
with v2:
    tedarikci_vadesi = st.number_input("Ortalama Tedarikci Odeme Vadesi (Gun)", min_value=0, max_value=180, value=30, step=5)
with v3:
    hedef_net_kar_marji = st.slider("Hedeflenen Minimum Faaliyet Kari Marji (%)", min_value=0, max_value=40, value=12, step=1)

st.divider()

# --- 2. DEPARTMAN BAZLI CARI BUTCE VE ESNEKLIK ---
st.subheader("Departman Bazli Butce Planlama (Artis / Azalis Ayarlari)")

varsayilan_departmanlar = pd.DataFrame([
    {"Departman": "Uretim / Satilan Mal Maliyeti", "Cari Butce (TL)": 6000000.0, "Ciroya Baglilik (%)": 95.0, "Manuel Revize (%)": 0.0},
    {"Departman": "Satis ve Pazarlama", "Cari Butce (TL)": 1400000.0, "Ciroya Baglilik (%)": 80.0, "Manuel Revize (%)": 5.0},
    {"Departman": "Lojistik ve Depo", "Cari Butce (TL)": 750000.0, "Ciroya Baglilik (%)": 85.0, "Manuel Revize (%)": 0.0},
    {"Departman": "Yonetim ve Idari Isler", "Cari Butce (TL)": 900000.0, "Ciroya Baglilik (%)": 20.0, "Manuel Revize (%)": -5.0},
    {"Departman": "Finans, Muhasebe ve IT", "Cari Butce (TL)": 550000.0, "Ciroya Baglilik (%)": 25.0, "Manuel Revize (%)": 0.0},
])

edited_df = st.data_editor(
    varsayilan_departmanlar,
    use_container_width=True,
    hide_index=True,
    num_rows="dynamic",
)

# --- 3. HESAPLAMALAR ---
yeni_ciro = cari_ciro * (1.0 + satis_artis_orani / 100.0)
ciro_farki = yeni_ciro - cari_ciro

sonuc_satirlari = []
for _, row in edited_df.iterrows():
    cari_b = float(row["Cari Butce (TL)"])
    esneklik = float(row["Ciroya Baglilik (%)"]) / 100.0
    manuel = float(row["Manuel Revize (%)"]) / 100.0

    # Ciro artisina bagli otomatik artis + kullanicinin manuel tasarruf/ekleme karari
    otomatik_degisim_orani = (satis_artis_orani / 100.0) * esneklik
    toplam_degisim_orani = otomatik_degisim_orani + manuel
    yeni_b = max(0.0, cari_b * (1.0 + toplam_degisim_orani))
    fark_tl = yeni_b - cari_b

    sonuc_satirlari.append({
        "Departman": row["Departman"],
        "Cari Butce (TL)": round(cari_b, 2),
        "Yeni Butce (TL)": round(yeni_b, 2),
        "Degisim (TL)": round(fark_tl, 2),
        "Degisim (%)": round(toplam_degisim_orani * 100, 1),
        "Yeni Ciro Payi (%)": round((yeni_b / yeni_ciro * 100) if yeni_ciro > 0 else 0, 1),
    })

df_sonuc = pd.DataFrame(sonuc_satirlari)

toplam_cari_gider = df_sonuc["Cari Butce (TL)"].sum()
toplam_yeni_gider = df_sonuc["Yeni Butce (TL)"].sum()

cari_kar = cari_ciro - toplam_cari_gider
yeni_kar = yeni_ciro - toplam_yeni_gider
gerceklesen_marj = (yeni_kar / yeni_ciro * 100) if yeni_ciro > 0 else 0

# Hedef marji tutturmak icin gereken maksimum toplam gider
izin_verilen_max_gider = yeni_ciro * (1.0 - hedef_net_kar_marji / 100.0)
butce_fazlasi_veya_tasarruf_ihtiyaci = toplam_yeni_gider - izin_verilen_max_gider

# --- 4. ISLETME SERMAYESI VE FINANSMAN IHTIYACI ---
cari_alacak = (cari_ciro / 365.0) * tahsilat_vadesi
yeni_alacak = (yeni_ciro / 365.0) * tahsilat_vadesi

cari_stok = (toplam_cari_gider / 365.0) * stok_gun
yeni_stok = (toplam_yeni_gider / 365.0) * stok_gun

cari_borc = (toplam_cari_gider / 365.0) * tedarikci_vadesi
yeni_borc = (toplam_yeni_gider / 365.0) * tedarikci_vadesi

ek_isletme_sermayesi = (yeni_alacak - cari_alacak) + (yeni_stok - cari_stok) - (yeni_borc - cari_borc)
net_finansman_ihtiyaci = max(0.0, ek_isletme_sermayesi - mevcut_nakit - max(0.0, yeni_kar * 0.5))

# --- 5. OZET METRIKLER ---
m1, m2, m3, m4 = st.columns(4)
m1.metric("Yeni Hedef Ciro", f"{yeni_ciro:,.0f} TL", f"{satis_artis_orani:+}%")
m2.metric("Yeni Toplam Butce", f"{toplam_yeni_gider:,.0f} TL", f"{(toplam_yeni_gider - toplam_cari_gider):+,.0f} TL")
m3.metric("Tahmini Faaliyet Kari", f"{yeni_kar:,.0f} TL", f"Marj: %{gerceklesen_marj:.1f}")
m4.metric("Ek Finansman (Kredi) Ihtiyaci", f"{net_finansman_ihtiyaci:,.0f} TL")

if butce_fazlasi_veya_tasarruf_ihtiyaci > 0:
    st.warning(
        f"Hedeflenen %{hedef_net_kar_marji} kar marjina ulasmak icin departman butcelerinden toplam "
        f"{butce_fazlasi_veya_tasarruf_ihtiyaci:,.0f} TL daha tasarruf (azaltma) yapilmalidir."
    )
else:
    st.success(
        f"Mevcut departman butceleri hedef kar marjinin icinde kaliyor. "
        f"{abs(butce_fazlasi_veya_tasarruf_ihtiyaci):,.0f} TL ek butce alani mevcut."
    )

st.dataframe(df_sonuc, use_container_width=True, hide_index=True)
