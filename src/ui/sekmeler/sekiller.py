from pathlib import Path

from src.ui import styles

DIZIN = Path(__file__).resolve().parents[3] / "docs" / "sekiller"

ACIKLAMA = {
    "s01": "T6: 354 saatlik Ay gecesinde ısıtıcı ve batarya",
    "s02": "T7: yetersiz batarya, ısıtıcı kilidi ve donma",
    "s03": "R5: Ağustos 1972 ölçeğinde büyük güneş patlaması",
    "s04": "Hassasiyet analizi (tornado)",
    "s05": "Monte Carlo dağılımları",
    "s06": "Kalkan arkası doz çarpanı ve literatür",
    "s07": "Termos soğuma eğrisi (sentetik örnek)",
    "s08": "FDIR: tespit gecikmesi",
    "s09": "Yüzey sıcaklığı: model ve yayınlanmış değerler",
    "s10": "Işınım payının enerji bütçesine etkisi",
    "s11": "Termos deneyi tasarımı: güç analizi",
}


def goster(st) -> None:
    styles.bolum(st, "RAPOR ŞEKİLLERİ", "Rapor ve sunum için yüksek çözünürlüklü şekiller (python run_analysis.py ile üretilir)")
    dosyalar = sorted(DIZIN.glob("s*.png")) if DIZIN.exists() else []
    if not dosyalar:
        st.info("Şekiller henüz üretilmedi. Terminalde `python run_analysis.py` çalıştırın (matplotlib gerekir).")
        return
    st.caption("Şekillerin köşesindeki damga, girdinin sentetik veya model çıktısı olduğunu belirtir; gerçek veriyle yeniden üretildiğinde "
               "damgayı kaldırmak için `src/analysis/sekiller.py` içindeki sentetik bayrağını kapatın.")
    for yol in dosyalar:
        st.markdown(f"**{ACIKLAMA.get(yol.name[:3], yol.stem)}**")
        st.image(str(yol))
        st.download_button("PNG indir", yol.read_bytes(), yol.name, "image/png", key=f"indir_{yol.stem}")
