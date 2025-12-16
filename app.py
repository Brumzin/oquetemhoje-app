import streamlit as st
import pandas as pd
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta, date
import base64
import time

# --- BIBLIOTECAS DE AUTOMACAO (SELENIUM) ---
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# --- 1. CONFIGURAÇÃO VISUAL ---
st.set_page_config(page_title="O Que Tem Hoje BSB", layout="wide", page_icon="🔥")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;800&display=swap');
    html, body, [class*="css"] { font-family: 'Montserrat', sans-serif; }
    .stApp { background-color: #09090b; color: white; }
    
    .neon-title {
        background: linear-gradient(90deg, #FF0080, #7928CA);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        font-weight: 800; font-size: 3rem; text-align: center; margin: 0;
    }

    /* CARDS */
    div[data-testid="stVerticalBlock"] > div > div[data-testid="stVerticalBlock"] {
        background-color: #18181b; border: 1px solid #27272a; border-radius: 16px; transition: 0.3s;
    }
    div[data-testid="stVerticalBlock"] > div > div[data-testid="stVerticalBlock"]:hover {
        border-color: #FF0080; transform: translateY(-5px);
    }
    div[data-testid="stImage"] img {
        height: 180px !important; object-fit: cover !important; width: 100% !important;
        border-radius: 16px 16px 0 0 !important;
    }

    /* TAGS */
    .tag { display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 11px; font-weight: 700; margin-right: 5px; margin-bottom: 5px; }
    .tag-vibe { background: linear-gradient(45deg, #FF0080, #7928CA); color: white; }
    .tag-free { background: #10b981; color: black; }
    .tag-paid { background: #3f3f46; color: white; }
    .tag-plat { border: 1px solid white; color: white; opacity: 0.7; }
    
    /* FOTO PERFIL */
    .profile-pic { border-radius: 50%; border: 3px solid #bc1888; width: 120px; height: 120px; object-fit: cover; margin: 0 auto; display: block;}
    </style>
""", unsafe_allow_html=True)

# --- 2. FUNÇÕES DE INTELIGÊNCIA ---

def detectar_vibe(titulo):
    t = titulo.lower()
    cats = {
        "🔥 FUNK": ['baile', 'funk', 'mandelão', 'mega', 'automotivo'],
        "⚡ ELETRÔNICA": ['techno', 'house', 'rave', 'eletrônica', 'dj', 'club', 'bpm', 'trance'],
        "🥁 PAGODE/SAMBA": ['samba', 'pagode', 'roda', 'resenha', 'feijoada'],
        "🤠 SERTANEJO": ['sertanejo', 'modão', 'agro', 'viola'],
        "🎸 ROCK": ['rock', 'banda', 'cover', 'metal', 'indie'],
        "🇧🇷 BRASILIDADES": ['forró', 'brasilidades', 'mpb', 'carnaval', 'bloquinho']
    }
    for vibe, keys in cats.items():
        if any(k in t for k in keys): return vibe
    return "🎉 ROLÊ"

def eh_role_jovem(titulo):
    proibidos = ["curso", "workshop", "palestra", "congresso", "infantil", "teatro", "online", "gestão", "imposto", "missa", "culto", "igreja", "coach"]
    return not any(p in titulo.lower() for p in proibidos)

def parser_data_generico(texto):
    try:
        # Tenta achar dia e mês (ex: 19 de Dez ou 19 dez)
        match = re.search(r"(\d{1,2})\s*(?:de)?\s*([A-Za-zç]{3,})", texto, re.IGNORECASE)
        if not match: return None
        
        dia, mes_str = int(match.group(1)), match.group(2).lower()
        meses = {'jan':1, 'fev':2, 'mar':3, 'abr':4, 'mai':5, 'jun':6, 'jul':7, 'ago':8, 'set':9, 'out':10, 'nov':11, 'dez':12}
        mes = next((v for k, v in meses.items() if k in mes_str), None)
        if not mes: return None
        
        hoje = datetime.now()
        ano = hoje.year
        if hoje.month == 12 and mes == 1: ano += 1
        
        return datetime(ano, mes, dia).date()
    except: return None

def get_img_base64(file):
    try:
        with open(file, "rb") as f: return base64.b64encode(f.read()).decode()
    except: return None

# --- 3. RASPAGEM PODEROSA (SELENIUM) ---

@st.cache_data(ttl=1800)
def raspar_tudo_selenium():
    """Abre um navegador invisível e busca dados no Shotgun e Sympla"""
    
    # Configurações do Chrome Invisível
    chrome_options = Options()
    chrome_options.add_argument("--headless") # Não abre janela
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    dados_totais = []
    
    # --- RASPAGEM SHOTGUN ---
    try:
        driver.get("https://shotgun.live/pt-br/brasilia")
        time.sleep(5) # Espera carregar o Javascript
        
        # Pega o HTML depois de carregado
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        # Shotgun é chato com classes, vamos buscar Links de Eventos
        links = soup.find_all('a', href=lambda x: x and '/events/' in x)
        
        for link in links:
            # Tenta achar título e imagem dentro do card
            titulo_div = link.find('div', class_=lambda x: x and 'title' in x.lower())
            if not titulo_div: titulo_div = link.find('h3')
            
            # Se não achou título explícito, tenta pegar o texto do link
            titulo = titulo_div.get_text(strip=True) if titulo_div else link.get_text(strip=True)
            
            # Limpa titulos vazios ou curtos
            if len(titulo) < 3: continue
            
            url_evento = "https://shotgun.live" + link['href']
            
            # Imagem
            img_tag = link.find('img')
            img_url = img_tag['src'] if img_tag else "https://shotgun.live/assets/img/logo-dark.png"
            
            # Data (Shotgun geralmente põe data em divs separadas, difícil pegar generico, vamos tentar no texto)
            texto_card = link.get_text(separator=' ', strip=True)
            data_obj = parser_data_generico(texto_card)
            data_str = data_obj.strftime("%d/%m") if data_obj else "Ver Site"

            dados_totais.append({
                "TITULO": titulo, "DATA_STR": data_str, "DATA_OBJ": data_obj,
                "PLATAFORMA": "SHOTGUN", "LINK": url_evento, "IMAGEM": img_url,
                "GRATIS": False, "VIBE": detectar_vibe(titulo)
            })
            
    except Exception as e:
        print(f"Erro Shotgun: {e}")

    # --- RASPAGEM SYMPLA (VIA SELENIUM PARA NÃO SER BLOQUEADO) ---
    try:
        driver.get("https://www.sympla.com.br/eventos/brasilia-df")
        time.sleep(3)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        links_sympla = soup.find_all('a', href=lambda x: x and '/evento/' in x)
        
        for link in links_sympla:
            t_tag = link.find('h3')
            if not t_tag: continue
            titulo = t_tag.get_text(strip=True)
            
            if not eh_role_jovem(titulo): continue
            
            url_ev = link['href']
            if not url_ev.startswith('http'): url_ev = 'https://www.sympla.com.br' + url_ev
            
            texto = link.get_text(separator=' ', strip=True)
            # Corrige bug 'Mara31'
            texto = re.sub(r'([a-zA-Zç]{3})', r' \1', texto) 
            
            data_obj = parser_data_generico(texto)
            data_str = data_obj.strftime("%d/%m") if data_obj else "Ver Site"
            
            img = link.find('img')
            img_url = img.get('src') or img.get('data-src') if img else None
            if not img_url: img_url = "https://via.placeholder.com/400x200?text=Sympla"
            
            gratis = "gratuito" in texto.lower() or "entrada franca" in texto.lower()
            
            dados_totais.append({
                "TITULO": titulo, "DATA_STR": data_str, "DATA_OBJ": data_obj,
                "PLATAFORMA": "SYMPLA", "LINK": url_ev, "IMAGEM": img_url,
                "GRATIS": gratis, "VIBE": detectar_vibe(titulo)
            })

    except Exception as e:
        print(f"Erro Sympla: {e}")
        
    driver.quit() # Fecha o navegador
    return pd.DataFrame(dados_totais).drop_duplicates(subset=['LINK'])

# --- 4. FRONTEND ---

with st.sidebar:
    b64 = get_img_base64("perfil.png") or get_img_base64("perfil.jpg")
    src = f"data:image/png;base64,{b64}" if b64 else "https://cdn-icons-png.flaticon.com/512/3135/3135715.png"
    
    st.markdown(f"<img src='{src}' class='profile-pic'>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center'>@oquetemhoje_bsb</h3>", unsafe_allow_html=True)
    st.link_button("📸 SEGUIR NO INSTA", "https://instagram.com/oquetemhoje_bsb", use_container_width=True)
    
    st.markdown("---")
    st.header("Filtros")
    f_vibe = st.multiselect("Vibe", ["🔥 FUNK", "⚡ ELETRÔNICA", "🤠 SERTANEJO", "🥁 PAGODE/SAMBA", "🎸 ROCK", "🎉 ROLÊ"])
    f_plat = st.multiselect("Plataforma", ["SYMPLA", "SHOTGUN"], default=["SYMPLA", "SHOTGUN"])
    f_data = st.radio("Quando?", ["Todos", "Hoje", "Amanhã", "Fim de Semana"])

st.markdown('<div class="neon-title">O QUE TEM HOJE</div>', unsafe_allow_html=True)

with st.spinner("O robô está varrendo a internet (Sympla + Shotgun)..."):
    df = raspar_tudo_selenium()

if not df.empty:
    # Filtros
    if f_vibe: df = df[df['VIBE'].isin(f_vibe)]
    if f_plat: df = df[df['PLATAFORMA'].isin(f_plat)]
    
    hj = date.today()
    if f_data == "Hoje": df = df[df['DATA_OBJ'] == hj]
    elif f_data == "Amanhã": df = df[df['DATA_OBJ'] == hj + timedelta(days=1)]
    elif f_data == "Fim de Semana": df = df[df['DATA_OBJ'].apply(lambda x: x and x >= hj and x.weekday() >= 4)]

    st.caption(f"{len(df)} eventos encontrados.")
    
    cols = st.columns(2)
    for i, row in df.reset_index().iterrows():
        with cols[i % 2]:
            with st.container():
                st.image(row['IMAGEM'], use_container_width=True)
                st.markdown(f"""
                    <div style="padding:10px">
                        <span class="tag tag-plat">{row['PLATAFORMA']}</span>
                        <span class="tag tag-vibe">{row['VIBE']}</span>
                        <h4 style="margin:5px 0">{row['TITULO']}</h4>
                        <p style="color:#aaa;font-size:0.9rem">📅 {row['DATA_STR']}</p>
                    </div>
                """, unsafe_allow_html=True)
                st.link_button("VER NO SITE 🎟️", row['LINK'], use_container_width=True)
                st.write("")
else:
    st.warning("Nenhum evento encontrado. O site pode ter mudado a estrutura.")