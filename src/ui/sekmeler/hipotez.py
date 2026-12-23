import pandas as pd

from src.analysis import hipotezler as H
from src.ui import analiz_veri, charts, compat, styles


def goster(st) -> None:
    styles.bolum(st, "ARAŞTIRMA SORUSU VE HİPOTEZLER", "Her hipotez ölçülebilir bir tahmin ve onu çürütecek bir ölçüt içerir")
    st.markdown(styles.kutu_html("Ana soru:", H.ANA_SORU, styles.CAM), unsafe_allow_html=True)
    with st.expander("Arka plan", expanded=False):
        for a in H.ARKA_PLAN:
            st.markdown(f"- {a}")
    k = H.kanit_oku()
    if k is None:
        analiz_veri.eksik_mesaj(st)
        k = {}
    ozet = pd.DataFrame([{"No": h["id"], "Hipotez": h["baslik"], "Tür": h["tur"], "Durum": h["durum"]} for h in H.HIPOTEZLER])
    compat.tablo(st, ozet)
    for h in H.HIPOTEZLER:
        with st.expander(f"{h['id']}: {h['baslik']}  ({h['tur']})", expanded=h["id"] == "H1"):
            st.markdown(f"**Gözlem ve fiziksel gerekçe.** {h['gozlem']}")
            c1, c2 = st.columns(2)
            c1.markdown(f"**Sıfır hipotezi (H0).** {h['h0']}")
            c2.markdown(f"**Alternatif hipotez (H1).** {h['h1']}")
            st.markdown(f"**Ölçülebilir tahmin.** {h['tahmin']}")
            st.markdown(f"**Çürütme ölçütü.** {h['curutme']}")
            st.markdown(f"**Yöntem.** {h['yontem']}")
            st.markdown(f"**Karıştırıcı etkenler.** {h['karistirici']}")
            st.markdown(styles.kutu_html("Mevcut kanıt:", H.kanit_metni(h["id"], k), styles.YESIL), unsafe_allow_html=True)
            st.caption(f"Durum: {h['durum']}")
            _grafik(st, h["id"], k)


def _grafik(st, h_id: str, k: dict) -> None:
    if h_id == "H1" and "h1_guc" in k:
        compat.plotly(st, charts.guc_isi_haritasi(pd.DataFrame(k["h1_guc"])), key="h1_guc")
    elif h_id == "H3" and "h3" in k:
        compat.plotly(st, charts.kalkan_fizik_grafigi(k["h3"]), key="h3_kalkan")
    elif h_id == "H6" and "h6" in k:
        compat.plotly(st, charts.isinim_payi_grafigi(k["h6"]), key="h6_soc")
