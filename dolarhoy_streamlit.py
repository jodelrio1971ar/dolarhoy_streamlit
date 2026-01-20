# --- START OF FILE dolarhoy_streamlit.py ---

import streamlit as st
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import re
import time
import pandas as pd
import plotly.graph_objects as go
import os  # Necesario para os._exit

# Configuración de la página
st.set_page_config(
    page_title="Dashboard Dólar",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Cargar estilos CSS
try:
    with open('styles.css') as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
except:
    pass

URL_BASE = "https://dolarhoy.com"

DOLAR_TYPES = {
    "Dólar Blue": "/cotizaciondolarblue",
    "Dólar MEP": "/cotizaciondolarbolsa",
    "Contado con Liquidación": "/cotizaciondolarcontadoconliqui",
    "Dólar Tarjeta": "/cotizacion-dolar-tarjeta",
    "Dólar Oficial": "/cotizaciondolaroficial",
}

# --- Variables de Sesión ---
if 'dollar_data' not in st.session_state:
    st.session_state.dollar_data = []

if 'last_update' not in st.session_state:
    st.session_state.last_update = None

if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = True

if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = time.time()

# --- Funciones de Utilidad ---

def render_salir():
    """Muestra animación de salida y termina el script."""
    st.balloons()
    time.sleep(1)
    # Nota: os._exit termina el proceso de Python inmediatamente
    os._exit(0)

def clean_price(price_text):
    if not price_text or price_text == 'N/A':
        return None
    cleaned = price_text.replace('$', '').replace('.', '').replace(',', '.').strip()
    cleaned = re.sub(r'[^\d.]', '', cleaned)
    try:
        return float(cleaned)
    except:
        return None

def extract_dollar_prices(soup, dolar_name):
    compra_val = None
    venta_val = None
    
    # Búsqueda genérica flexible
    for section in ['compra', 'venta']:
        container = soup.find('div', class_=section)
        if container:
            value_div = container.find(['div', 'span'], class_=re.compile(r'val|value'))
            if value_div:
                val = value_div.get_text(strip=True)
                if section == 'compra': compra_val = val
                else: venta_val = val

    if not venta_val:
        for tile in soup.find_all('div', class_='is-child'):
            content = tile.get_text().lower()
            value_div = tile.find(['div', 'span'], class_=re.compile(r'val|value'))
            if value_div:
                val_text = value_div.get_text(strip=True)
                if 'compra' in content: compra_val = val_text
                elif 'venta' in content: venta_val = val_text

    return compra_val, venta_val

def fetch_all_dollar_data():
    dollar_data = []
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    for dolar_name, path in DOLAR_TYPES.items():
        try:
            url = f"{URL_BASE}{path}"
            response = requests.get(url, headers=headers, timeout=5)
            soup = BeautifulSoup(response.content, 'html.parser')
            c_val, v_val = extract_dollar_prices(soup, dolar_name)
            
            # Identificar estilo para CSS
            css_class = "oficial"
            if "Blue" in dolar_name: css_class = "blue"
            elif "MEP" in dolar_name: css_class = "mep"
            elif "Liquidación" in dolar_name: css_class = "ccl"
            elif "Tarjeta" in dolar_name: css_class = "tarjeta"

            dollar_data.append({
                'Tipo': dolar_name,
                'Compra': c_val if c_val else '—',
                'Venta': v_val if v_val else '—',
                'Compra_Num': clean_price(c_val),
                'Venta_Num': clean_price(v_val),
                'Class': css_class,
                'URL': url
            })
        except:
            pass
    return dollar_data

def render_kpi_card(item):
    """Genera HTML para tarjeta estilo Dashboard"""
    return f"""
    <div class="kpi-card {item['Class']}">
        <div class="kpi-title">{item['Tipo']}</div>
        <div class="kpi-grid">
            <div class="kpi-value-group">
                <span class="kpi-label">COMPRA</span>
                <span class="kpi-value">{item['Compra']}</span>
            </div>
            <div class="kpi-value-group">
                <span class="kpi-label">VENTA</span>
                <span class="kpi-value">{item['Venta']}</span>
            </div>
        </div>
    </div>
    """

def main():
    # --- SIDEBAR (Controles) ---
    with st.sidebar:
        st.markdown("## 📊 Panel de Control")
        st.markdown("---")
        
        if st.button("🔄 Actualizar Datos", type="primary"):
            with st.spinner("Conectando con el mercado..."):
                st.session_state.dollar_data = fetch_all_dollar_data()
                st.session_state.last_update = datetime.now().strftime("%H:%M:%S")
                st.session_state.last_refresh = time.time()
                st.rerun()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.session_state.auto_refresh = st.toggle("Auto-refresh (30m)", value=st.session_state.auto_refresh)
        
        if st.session_state.last_update:
            st.caption(f"Última sincronización: {st.session_state.last_update}")
        
        st.markdown("---")
        st.markdown("<div style='margin-top: auto;'></div>", unsafe_allow_html=True)
        
        # Botón de Salida solicitado
        if st.button("❌ Cerrar Aplicación", type="secondary"):
            render_salir()

    # --- MAIN CONTENT ---
    
    # Header del Dashboard
    col_title, col_status = st.columns([3, 1])
    with col_title:
        st.markdown(f"""
            <div class="dashboard-title">
                Mercado Cambiario Argentina
                <span class="last-update-tag">{datetime.now().strftime('%d/%m/%Y')}</span>
            </div>
        """, unsafe_allow_html=True)

    # Carga inicial
    if not st.session_state.dollar_data:
        st.session_state.dollar_data = fetch_all_dollar_data()
        st.session_state.last_update = datetime.now().strftime("%H:%M:%S")

    # Layout de Grilla para KPIs
    if st.session_state.dollar_data:
        st.markdown("### Cotizaciones Principales")
        
        # Primera fila: Los 3 más importantes (Blue, MEP, CCL)
        top_row = st.columns(3)
        priority_indices = [0, 1, 2] # Asumiendo orden del dict, ajustar si cambia
        
        for i, idx in enumerate(priority_indices):
            if idx < len(st.session_state.dollar_data):
                with top_row[i]:
                    st.markdown(render_kpi_card(st.session_state.dollar_data[idx]), unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Segunda fila: Resto
        second_row = st.columns(3)
        rest_indices = range(3, len(st.session_state.dollar_data))
        col_idx = 0
        for idx in rest_indices:
            with second_row[col_idx % 3]:
                st.markdown(render_kpi_card(st.session_state.dollar_data[idx]), unsafe_allow_html=True)
            col_idx += 1

        st.markdown("---")

        # Tabs para Gráficos y Tabla
        tab_chart, tab_table = st.tabs(["📈 Análisis Comparativo", "📄 Tabla Detallada"])
        
        with tab_chart:
            valid_data = [d for d in st.session_state.dollar_data if d['Venta_Num']]
            if valid_data:
                fig = go.Figure(data=[
                    go.Bar(
                        x=[d['Tipo'].replace('Dólar ', '') for d in valid_data],
                        y=[d['Venta_Num'] for d in valid_data],
                        text=[f"${d['Venta_Num']:.0f}" for d in valid_data],
                        textposition='auto',
                        marker_color=['#2563eb', '#7c3aed', '#059669', '#db2777', '#9ca3af']
                    )
                ])
                fig.update_layout(
                    title="Comparativa Valor de Venta (ARS)",
                    template="plotly_white",
                    height=400,
                    margin=dict(t=40, b=20, l=20, r=20)
                )
                fig.update_traces(marker_cornerradius=5)
                # FIX: se removió use_container_width=True por obsolescencia
                # Plotly en streamlit moderno suele ajustar el ancho automáticamente.
                st.plotly_chart(fig)

        with tab_table:
            df = pd.DataFrame(st.session_state.dollar_data)
            st.dataframe(
                df[['Tipo', 'Compra', 'Venta']], 
                width="stretch",  # FIX: Reemplazado use_container_width=True
                hide_index=True,
                column_config={
                    "Tipo": st.column_config.TextColumn("Instrumento", width="large"),
                }
            )

    # Lógica Auto-refresh
    if st.session_state.auto_refresh:
        if time.time() - st.session_state.last_refresh > 1800:
            st.session_state.dollar_data = fetch_all_dollar_data()
            st.session_state.last_update = datetime.now().strftime("%H:%M:%S")
            st.session_state.last_refresh = time.time()
            st.rerun()

if __name__ == "__main__":
    main()