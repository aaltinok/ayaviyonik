"""Aviyonik renk standartları, CSS (görev kontrol teması) ve HTML bileşenleri."""
from __future__ import annotations

import html

YESIL = "#00FF00"
SARI = "#FFD700"
KIRMIZI = "#FF0000"
MAVI = "#00BFFF"
GRI = "#8B949E"
SEVIYE_RENK = {"YEŞİL": YESIL, "SARI": SARI, "KIRMIZI": KIRMIZI, "MAVİ": MAVI}

ARKA = "#070B12"
KART = "#0E1621"
KENAR = "#1C2B3A"
METIN = "#E6EDF3"
SOLUK = "#8B98A9"
CAM = "#00E5FF"
MOR = "#9D7BFF"
TURUNCU = "#FF9F43"
SINIF_RENK = {"ÖLÇÜM": "#2EE59D", "LİTERATÜR": "#4DA3FF", "KALİBRASYON": "#FFC857",
              "VARSAYIM": "#FF7A59", "SENTETİK": "#9D7BFF"}

_LEVEL_SINIF = {"YEŞİL": "yesil", "SARI": "sari", "KIRMIZI": "kirmizi", "MAVİ": "mavi"}

CSS = f"""
<style>
:root {{ --yesil:{YESIL}; --sari:{SARI}; --kirmizi:{KIRMIZI}; --mavi:{MAVI}; --cam:{CAM};
  --kart:{KART}; --kenar:{KENAR}; --soluk:{SOLUK}; --metin:{METIN}; }}
.stApp {{ background: radial-gradient(1200px 600px at 10% -10%, #0F2236 0%, transparent 60%),
  radial-gradient(900px 500px at 100% 0%, #1A1030 0%, transparent 55%), {ARKA}; }}
.block-container {{ padding-top: 1rem; max-width: 1500px; }}
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg,#0A121C,#080D14);
  border-right: 1px solid {KENAR}; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {KENAR}; }}
.stTabs [data-baseweb="tab"] {{ background: transparent; border-radius: 10px 10px 0 0; padding: 8px 14px;
  font-family: ui-monospace, Menlo, Consolas, monospace; letter-spacing:.03em; }}
.stTabs [aria-selected="true"] {{ background: rgba(0,229,255,.08); border-bottom: 2px solid {CAM}; }}

/* ---- hero ---- */
.avi-hero {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;
  padding:16px 22px; border-radius:16px; border:1px solid {KENAR}; margin-bottom:12px;
  background: linear-gradient(120deg, rgba(0,229,255,.10), rgba(157,123,255,.08) 60%, rgba(14,22,33,.6)); }}
.avi-hero h1 {{ margin:0; font-size:1.55rem; letter-spacing:.14em; font-family: ui-monospace, Menlo, Consolas, monospace;
  background: linear-gradient(90deg,#E6EDF3,{CAM}); -webkit-background-clip:text; background-clip:text; color:transparent; }}
.avi-hero .alt {{ color:{SOLUK}; font-size:.85rem; margin-top:2px; }}
.avi-saat {{ font-family: ui-monospace, Menlo, Consolas, monospace; font-size:1.7rem; font-weight:700; color:{CAM};
  text-shadow:0 0 14px rgba(0,229,255,.55); text-align:right; }}
.avi-saat small {{ display:block; font-size:.65rem; color:{SOLUK}; letter-spacing:.2em; text-shadow:none; }}

/* ---- KPI kartları ---- */
.avi-kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(165px,1fr)); gap:10px; margin:8px 0 12px; }}
.avi-kpi {{ border-radius:14px; padding:12px 14px; border:1px solid rgba(255,255,255,.07);
  border-left:4px solid var(--r); background: linear-gradient(150deg, rgba(20,32,46,.92), rgba(9,15,23,.92));
  box-shadow: 0 0 22px -10px var(--r); }}
.avi-kpi .e {{ font-size:.66rem; letter-spacing:.14em; color:{SOLUK}; text-transform:uppercase; }}
.avi-kpi .d {{ font-family: ui-monospace, Menlo, Consolas, monospace; font-size:1.55rem; font-weight:700; color:var(--r);
  line-height:1.25; }}
.avi-kpi .d span {{ font-size:.8rem; color:{SOLUK}; font-weight:400; margin-left:4px; }}
.avi-kpi .a {{ font-size:.72rem; color:{SOLUK}; margin-top:2px; }}

/* ---- alt sistem LED şeridi ---- */
.avi-led-serit {{ display:flex; gap:8px; flex-wrap:wrap; margin:4px 0 10px; }}
.avi-led-oge {{ display:flex; align-items:center; gap:7px; padding:5px 11px; border-radius:999px;
  border:1px solid {KENAR}; background:rgba(14,22,33,.7); font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size:.74rem; letter-spacing:.08em; color:{METIN}; }}
.avi-led {{ width:10px; height:10px; border-radius:50%; background:var(--r); box-shadow:0 0 9px 2px var(--r); }}

/* ---- alarm banner ---- */
.avi-banner {{ padding:14px 20px; border-radius:12px; font-family: ui-monospace, Menlo, Consolas, monospace;
  font-weight:700; font-size:1.2rem; letter-spacing:.5px; margin-bottom:8px; border:2px solid; }}
.avi-yesil {{ background:linear-gradient(90deg,#00330a,#021a07); color:{YESIL}; border-color:{YESIL}; }}
.avi-sari  {{ background:linear-gradient(90deg,#332b00,#1a1500); color:{SARI};  border-color:{SARI}; }}
.avi-kirmizi {{ background:linear-gradient(90deg,#4a0000,#1d0000); color:#FF6B6B; border-color:{KIRMIZI};
  animation: avi-nabiz 1.6s ease-in-out infinite; }}
.avi-mavi  {{ background:linear-gradient(90deg,#00263a,#00131d); color:{MAVI};  border-color:{MAVI}; }}
.avi-yanip {{ animation: avi-blink 1s steps(2, start) infinite; }}
@keyframes avi-blink {{ to {{ visibility: hidden; }} }}
@keyframes avi-nabiz {{ 0%,100% {{ box-shadow:0 0 0 0 rgba(255,0,0,.0); }} 50% {{ box-shadow:0 0 26px 4px rgba(255,0,0,.55); }} }}
.avi-kod {{ opacity:.85; font-size:.85rem; font-weight:400; display:block; margin-top:2px; }}
.avi-rozet {{ display:inline-block; padding:2px 8px; border-radius:10px; font-size:.75rem;
  font-family: ui-monospace, Menlo, Consolas, monospace; border:1px solid; margin:0 4px 4px 0; }}
.avi-panel-baslik {{ font-family: ui-monospace, Menlo, Consolas, monospace; letter-spacing:.14em; color:{SOLUK};
  border-bottom:1px solid {KENAR}; padding-bottom:4px; margin:6px 0 8px; font-size:.82rem; }}

/* ---- bilgi kutuları ---- */
.avi-kutu {{ border-radius:12px; padding:12px 16px; margin:8px 0; border:1px solid {KENAR}; border-left:4px solid var(--r);
  background:rgba(14,22,33,.75); font-size:.92rem; }}
.avi-kutu b {{ color:var(--r); }}
.avi-bolum {{ margin:14px 0 4px; font-family: ui-monospace, Menlo, Consolas, monospace; letter-spacing:.1em; color:{CAM};
  font-size:1.0rem; }}
.avi-bolum small {{ display:block; color:{SOLUK}; letter-spacing:0; font-family:inherit; font-size:.8rem; }}
.avi-durum {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:10px; }}
</style>
"""


def css_enjekte_et(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def banner_html(baslik: str, seviye: str, kod: str = "", yanip_sonme: bool = False) -> str:
    sinif = "avi-" + _LEVEL_SINIF[seviye]
    yanip = " avi-yanip" if yanip_sonme else ""
    alt = f'<span class="avi-kod">KOD: {html.escape(kod)}</span>' if kod else ""
    return f'<div class="avi-banner {sinif}{yanip}">{html.escape(baslik)}{alt}</div>'


def rozet_html(metin: str, renk: str) -> str:
    return (f'<span class="avi-rozet" style="color:{renk};border-color:{renk}">'
            f'{html.escape(metin)}</span>')


def panel_baslik(st, metin: str) -> None:
    st.markdown(f'<div class="avi-panel-baslik">{html.escape(metin)}</div>', unsafe_allow_html=True)


def bolum(st, baslik: str, alt: str = "") -> None:
    a = f"<small>{html.escape(alt)}</small>" if alt else ""
    st.markdown(f'<div class="avi-bolum">{html.escape(baslik)}{a}</div>', unsafe_allow_html=True)


def hero_html(baslik: str, alt: str, saat: str, rozetler: list[tuple[str, str]]) -> str:
    r = "".join(rozet_html(m, c) for m, c in rozetler)
    return (f'<div class="avi-hero"><div><h1>{html.escape(baslik)}</h1><div class="alt">{html.escape(alt)}</div>'
            f'<div style="margin-top:8px">{r}</div></div>'
            f'<div class="avi-saat"><small>GÖREV SAATİ</small>{html.escape(saat)}</div></div>')


def kpi_html(etiket: str, deger: str, birim: str = "", alt: str = "", renk: str = CAM) -> str:
    b = f"<span>{html.escape(birim)}</span>" if birim else ""
    a = f'<div class="a">{html.escape(alt)}</div>' if alt else ""
    return (f'<div class="avi-kpi" style="--r:{renk}"><div class="e">{html.escape(etiket)}</div>'
            f'<div class="d">{html.escape(deger)}{b}</div>{a}</div>')


def kpi_izgara_html(kartlar: list[str]) -> str:
    return '<div class="avi-kpi-grid">' + "".join(kartlar) + "</div>"


def led_serit_html(durumlar: list[tuple[str, str]]) -> str:
    """durumlar: [(alt sistem adı, seviye)] — seviye YEŞİL/SARI/KIRMIZI/MAVİ."""
    ogeler = "".join(f'<div class="avi-led-oge"><span class="avi-led" style="--r:{SEVIYE_RENK[s]}"></span>'
                     f'{html.escape(ad)}</div>' for ad, s in durumlar)
    return f'<div class="avi-led-serit">{ogeler}</div>'


def kutu_html(metin_kalin: str, metin: str, renk: str = CAM) -> str:
    return (f'<div class="avi-kutu" style="--r:{renk}"><b>{html.escape(metin_kalin)}</b> '
            f'{html.escape(metin)}</div>')
