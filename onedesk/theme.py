"""Gold and midnight styling for native Streamlit widgets."""
import streamlit as st
from urllib.parse import quote
from .visuals import ICONS

CSS = """
<style>
:root {--od-bg:#0c0b15;--od-panel:#171622;--od-gold:#ffc164;--od-amber:#f39a32;--od-line:#66503a;--od-text:#f5eee5;--od-muted:#b8b2b7}
.stApp,[data-testid="stAppViewContainer"] {background:radial-gradient(ellipse at 76% 9%,#322014 0%,transparent 29%),radial-gradient(ellipse at 8% 42%,#191320 0%,transparent 38%),var(--od-bg);color:var(--od-text)}
[data-testid="stHeader"] {background:transparent!important;height:2.15rem}
[data-testid="stToolbar"],footer {display:none!important}
.block-container {max-width:1500px;padding:1.25rem 4.8% 3rem;min-width:0}
[data-testid="stMainBlockContainer"] {min-width:0}
[data-testid="stSidebar"] {background:linear-gradient(155deg,#201b23,#100f1a 65%);border-right:1px solid #674c34}
[data-testid="stSidebar"] [data-testid="stRadio"] label {border-radius:9px;padding:5px 8px}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#39291d}
.od-topbar {display:flex;align-items:center;justify-content:space-between;gap:16px;padding:9px 15px;border:1px solid #51423b;border-radius:15px;background:linear-gradient(110deg,rgba(34,32,43,.94),rgba(39,32,34,.88));box-shadow:0 6px 22px #0004,inset 0 1px #ffffff0d;position:relative;z-index:5;min-height:58px}
.od-topbar a,.od-quick-links a,.od-feature {text-decoration:none!important}
.od-logo {display:inline-flex;align-items:center;gap:10px;white-space:nowrap;font-size:23px;font-weight:750;letter-spacing:-.8px;color:#fff2e4!important}
.od-logo b,.od-logo-mark {color:var(--od-gold)} .od-logo-mark {display:grid;place-items:center;filter:drop-shadow(0 0 7px #e9903b99)}
.od-desktop-nav,.od-nav-actions {display:flex;align-items:center;gap:5px}
.od-nav-link {color:#e1dce0!important;font-size:14px;white-space:nowrap;padding:12px 10px;position:relative;border-radius:8px}
.od-nav-link:hover,.od-nav-link.active {color:var(--od-gold)!important;background:#e3a0440e}
.od-nav-link.active:after {content:"";height:2px;position:absolute;bottom:3px;left:12px;right:12px;background:var(--od-amber);box-shadow:0 0 8px #f6a63d99}
.od-nav-actions {gap:10px}.od-cta {background:linear-gradient(135deg,#ffd06b,#f49825);color:#211409!important;font-size:14px;font-weight:700;padding:10px 15px;border:1px solid #ffc46a;border-radius:9px;white-space:nowrap;box-shadow:0 0 15px #f59a2848}
.od-cta:hover {box-shadow:0 0 20px #f59a2870}
.od-language,.od-mobile-menu {position:relative}
.od-language summary,.od-mobile-menu summary {list-style:none;cursor:pointer;border:1px solid #5e5050;border-radius:9px;background:#28232c;color:#f3e6d4;padding:8px 11px;font-size:14px;white-space:nowrap}
.od-language summary::-webkit-details-marker,.od-mobile-menu summary::-webkit-details-marker {display:none}
.od-language>div,.od-mobile-menu nav {position:absolute;right:0;top:calc(100% + 7px);background:#211c25;border:1px solid #725437;border-radius:12px;box-shadow:0 10px 25px #0008;padding:6px;min-width:115px;z-index:20}
.od-language>div a {display:block;color:#f4e5d4;padding:8px 10px;border-radius:7px;font-size:14px}
.od-language>div a:hover {background:#49321e}.od-mobile-menu {display:none}
.od-language>div {min-width:190px;max-height:min(65vh,420px);overflow-y:auto}
.od-desktop-nav {min-width:0;flex-wrap:wrap;justify-content:center}
.od-nav-link,.od-cta {white-space:normal;text-align:center}
.od-category-card,.od-feature {overflow-wrap:anywhere}
.od-brand {display:flex;align-items:center;gap:10px;font-size:22px;font-weight:700;color:#fff0df;margin-bottom:16px}
.od-mark {display:grid;place-items:center;width:36px;height:36px;color:var(--od-gold);background:#3c291c;border:1px solid #80562c;border-radius:10px}
.od-brand b,.od-kicker {color:var(--od-gold)}
.od-kicker {font-size:11px;font-weight:700;letter-spacing:1.6px;text-transform:uppercase}
.od-hero {position:relative;overflow:hidden;border:1px solid #62462c;border-radius:20px;padding:26px 30px;margin:10px 0 18px;background:linear-gradient(115deg,#211922,#20191a 70%,#352316);box-shadow:0 8px 24px #0003}
.od-hero h1 {font-size:clamp(30px,4vw,48px);line-height:1.12;letter-spacing:-1.8px;margin:10px 0;color:#fff5e8}
.od-hero p {color:#d1c6be;max-width:700px;line-height:1.55;margin:6px 0}
.st-key-hero_shell {margin-top:18px;margin-bottom:10px}
.st-key-hero_shell [data-testid="stHorizontalBlock"] {align-items:center;gap:clamp(12px,2vw,32px)}
.od-home-badge {display:inline-flex;align-items:center;gap:7px;color:#ffd18a;background:linear-gradient(100deg,#3c2a1e,#271d1c);border:1px solid #8b5b2d;border-radius:30px;padding:5px 12px;font-size:13px;font-weight:600;box-shadow:0 0 15px #d77d2728;margin-bottom:13px}
[data-testid="stMarkdownContainer"] h1.od-home-title {font-size:clamp(38px,5.2vw,76px)!important;font-weight:780;line-height:1.04!important;letter-spacing:-.055em;color:#fff5e7;text-shadow:0 0 25px #f99e4860;margin:0 0 3px!important;padding:0!important}
.od-home-subtitle {font-size:clamp(24px,3.1vw,46px);font-weight:750;letter-spacing:-.045em;line-height:1.15;background:linear-gradient(100deg,#ffd16b,#f18022);background-clip:text;-webkit-background-clip:text;color:transparent;margin:4px 0 11px}
.od-home-description {font-size:clamp(14px,1.3vw,19px);color:#c9c3c7;line-height:1.55;margin:0 0 16px}
.st-key-home_ask {border:1px solid #a96c2e;border-radius:13px;padding:7px 9px;background:linear-gradient(110deg,#261e20,#1a1720);box-shadow:0 0 16px #e6903030}
.st-key-home_ask [data-testid="stForm"] {border:0;padding:0}
.st-key-home_ask [data-testid="stHorizontalBlock"] {align-items:center;gap:8px}
.st-key-home_ask [data-testid="stTextInput"] input {min-height:40px}
.st-key-globe_art [data-testid="stImage"],.st-key-globe_art [data-testid="stImageContainer"] {width:100%!important;max-width:100%!important}
.st-key-globe_art img {width:100%!important;max-width:100%!important;height:auto;filter:drop-shadow(0 0 12px #ea8e2618)}
.od-quick-links {display:flex;flex-wrap:wrap;gap:7px;margin:10px 0 2px}
.od-quick-links a {display:inline-flex;align-items:center;gap:5px;border:1px solid #6b5038;background:linear-gradient(120deg,#33271f,#211b20);border-radius:30px;padding:6px 10px;font-size:12px;color:#ebd3b4!important;white-space:nowrap}
.od-quick-links .od-line-icon {color:var(--od-gold)}.od-quick-links a:hover {border-color:var(--od-gold);background:#432c1b}
.od-line-icon {display:inline-block;flex:none;width:var(--od-icon-size,24px);height:var(--od-icon-size,24px);background-color:currentColor;-webkit-mask:var(--od-icon-mask) center/contain no-repeat;mask:var(--od-icon-mask) center/contain no-repeat}
.od-is-14 {--od-icon-size:14px}.od-is-24 {--od-icon-size:24px}.od-is-32 {--od-icon-size:32px}.od-is-38 {--od-icon-size:38px}
.od-category-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;margin:10px 0}
.od-category-card {display:flex;flex-direction:column;align-items:flex-start;gap:7px;min-width:0;padding:16px;border:1px solid #684c33;border-radius:14px;background:linear-gradient(145deg,#29212a,#181620);color:#f5eee5!important;text-decoration:none!important;transition:border-color .18s,transform .18s}
.od-category-card:hover {border-color:#f6b34e;transform:translateY(-2px)}
.od-category-card .od-icon {color:#ffc164}.od-category-card strong {font-size:17px;line-height:1.3}
.od-category-card .od-muted {flex:1}.od-category-card .od-card-action {color:#ffc164;font-size:13px;font-weight:650}
.od-section-title {display:flex;align-items:center;gap:9px;border-bottom:1px solid #4a3530;margin:7px 0 14px;padding-bottom:8px}
.od-section-title span {color:var(--od-gold);font-size:24px;text-shadow:0 0 9px #fba43c}
.od-section-title h2 {font-size:clamp(21px,2.15vw,32px);font-weight:730;line-height:1.2;margin:0;color:#fff1df}
.od-section-sub {color:var(--od-muted);font-size:14px}
.od-feature-grid {display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:clamp(8px,1.15vw,18px);margin:0 0 20px}
.od-feature {--tone:#ffb94f;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;min-width:0;min-height:117px;padding:12px 7px;text-align:center;border:1.5px solid var(--tone);border-radius:13px;background:linear-gradient(145deg,#2d2327,#191520);color:#fff3e6!important;box-shadow:0 0 13px color-mix(in srgb,var(--tone) 25%,transparent),inset 0 0 12px #ffffff08;transition:transform .18s,box-shadow .18s}
.od-feature.od-tone-1 {--tone:#e5a33c}.od-feature.od-tone-2 {--tone:#f48b32}
.od-feature span {color:var(--tone);filter:drop-shadow(0 0 5px color-mix(in srgb,var(--tone) 65%,transparent))}
.od-feature strong {font-size:clamp(12px,1.05vw,16px);font-weight:660;line-height:1.3;overflow-wrap:anywhere}
.od-feature:hover {transform:translateY(-3px);box-shadow:0 0 20px color-mix(in srgb,var(--tone) 48%,transparent)}
.od-card-title {font-size:17px;font-weight:700;color:#fff0dd;margin:8px 0}
.od-muted {color:#c4b5a9;font-size:13px;line-height:1.5}
.od-icon {font-size:24px;display:inline-grid;place-items:center;width:43px;height:43px;border:1px solid #755332;border-radius:12px;background:#38271d;filter:drop-shadow(0 0 5px #ef9d3840)}
.od-stat {border:1px solid #624831;border-radius:14px;background:linear-gradient(140deg,#261d22,#191620);padding:14px 16px;min-height:78px}
.od-stat strong {display:block;color:#ffd18b;font-size:25px;line-height:1.25}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#524034!important;border-radius:15px!important;background:linear-gradient(140deg,#211b23,#17151f)}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-baseweb="select"]>div {background-color:#1d1923!important;color:#f5e9dc!important;border-color:#574132!important;border-radius:9px!important}
.stButton button,.stDownloadButton button,.stLinkButton a,[data-testid="stFormSubmitButton"] button {border-radius:10px!important;border-color:#705135;color:#f3dfc7;min-height:39px}
.stButton button[kind="primary"],[data-testid="stFormSubmitButton"] button,.st-key-home_ask button {background:linear-gradient(135deg,#ffc65b,#ed8f21)!important;color:#261707!important;border:1px solid #ffbd57!important;font-weight:700}
.stButton button:hover,.stLinkButton a:hover {border-color:#ffc164!important;color:#ffc164}
a:focus-visible,summary:focus-visible,button:focus-visible {outline:2px solid #ffd17b!important;outline-offset:3px}
.od-rtl {direction:rtl;text-align:right;font-size:18px}
@media(max-width:1100px) {
 .od-desktop-nav {gap:0}.od-nav-link {padding:11px 7px;font-size:13px}.od-logo {font-size:20px}.od-cta {padding:9px 11px;font-size:13px}
 .od-feature-grid {grid-template-columns:repeat(4,minmax(0,1fr))}
}
@media(max-width:850px) {
 .block-container {padding-left:3.5%;padding-right:3.5%}
 .od-desktop-nav,.od-nav-actions>.od-cta {display:none}.od-mobile-menu {display:block}
 .od-mobile-menu nav {display:flex;flex-direction:column;min-width:190px;max-height:70vh;overflow:auto}
 .od-mobile-menu nav a {padding:12px;min-height:44px}.od-nav-link.active:after {display:none}
}
@media(max-width:700px) {
 .block-container {padding:2.3rem 14px 2rem}
 .od-topbar {padding:8px 10px;gap:6px;min-height:48px;border-radius:12px}
 .od-logo {font-size:19px;gap:6px}.od-logo-mark .od-line-icon {--od-icon-size:26px}
 .od-nav-actions {gap:5px}.od-language summary,.od-mobile-menu summary {display:flex;align-items:center;min-height:44px;padding:7px 8px;font-size:13px}
 .st-key-hero_shell {margin-top:20px}
 .st-key-hero_shell [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important;gap:8px!important}
 .st-key-hero_shell [data-testid="stColumn"] {flex:1 1 100%!important;width:100%!important;min-width:0!important}
 .st-key-globe_art {max-width:440px;margin:0 auto}
 .od-feature-grid {grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
 .od-feature {min-height:105px;padding:10px 6px}.od-feature strong {font-size:13px}
 .od-category-grid {grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
 .od-category-card {padding:12px;overflow-wrap:anywhere}
 .od-category-card strong {font-size:15px}
 .od-hero {padding:19px}.od-home-badge {font-size:11px}
 [data-testid="stHorizontalBlock"] {min-width:0;flex-wrap:wrap!important}
 [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex:1 1 145px!important;width:auto!important;min-width:0!important}
 .st-key-hero_shell [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex:1 1 100%!important;width:100%!important}
 .st-key-home_ask [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important}
 .st-key-home_ask [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex:1 1 100%!important;width:100%!important}
 .stButton button,.stDownloadButton button,.stLinkButton a {min-height:44px}
}
@media(prefers-reduced-motion:reduce) {* {transition:none!important;animation:none!important;scroll-behavior:auto!important}}
</style>
"""

def apply_theme():
    rules = []
    for name, paths in ICONS.items():
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
               'stroke="black" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">' + paths + '</svg>')
        rules.append(f'.od-i-{name} {{--od-icon-mask:url("data:image/svg+xml,{quote(svg, safe="")}")}}')
    st.markdown(CSS + "<style>" + "".join(rules) + "</style>", unsafe_allow_html=True)
