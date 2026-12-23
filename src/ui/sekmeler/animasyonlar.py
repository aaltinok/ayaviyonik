from src.ui import animasyon, compat, styles


def goster(st, sonuc, veri) -> None:
    styles.bolum(st, "ANİMASYONLAR", "Oynat düğmesine basın veya kaydırıcıyla kare kare ilerleyin")

    st.markdown("#### Ay günü: dönüş, gündüz-gece ve yüzey sıcaklığı")
    st.caption("Ay kuzey kutbundan görülüyor. Araç ekvatorda; Ay döndükçe yerel saat ve yüzey sıcaklığı değişir. "
               "Sağdaki mor bantlar gece saatleridir.")
    compat.plotly(st, animasyon.ay_gunu(veri["termal"]), key="anim_ay")

    st.markdown("#### Proton yağmuru ve kalkan")
    st.caption("Güneş patlaması protonları alüminyum kalkana çarpıyor. Menzili kalınlıktan kısa olanlar kalkanda durur. "
               "Renk proton enerjisidir. Sağda hesaplanan doz çarpanı (Bethe-Bloch/CSDA, alt sınır).")
    a, b = st.columns(2)
    kalinlik = a.slider("Kalkan kalınlığı [g/cm2 Al]", 0.0, 30.0, 5.0, 0.5, key="anim_kalinlik")
    gamma = b.slider("Tayf indisi gamma (büyük = yumuşak tayf)", 2.0, 4.5, 3.0, 0.1, key="anim_gamma")
    compat.plotly(st, animasyon.proton_yagmuru(kalinlik, gamma), key="anim_proton")

    st.markdown("#### Görev oynatıcı")
    st.caption(f"Kenar çubuğunda seçili senaryo ({sonuc.senaryo_id}: {sonuc.senaryo['ad']}) adım adım çiziliyor; üstte anlık alarm görünür.")
    compat.plotly(st, animasyon.gorev_oynatici(sonuc.df), key="anim_gorev")
