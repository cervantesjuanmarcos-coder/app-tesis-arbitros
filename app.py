import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import date, datetime

# Configuración de página móvil-amigable
st.set_page_config(page_title="Monitoreo Árbitros", page_icon="⚽", layout="centered")

# Conexión a Supabase usando secretos
url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]
supabase = create_client(url, key)

st.title("⚽ Monitoreo Fisiológico y Carga")

# Selector de Árbitro
codigos = [f"ARB{str(i).zfill(2)}" for i in range(1, 11)]
arbitro = st.selectbox("Selecciona tu código de árbitro:", codigos)
fecha_sel = st.date_input("Fecha de registro:", date.today())

# Pestañas organizadas por prioridad metodológica
tab1, tab2, tab3, tab4 = st.tabs([
    "1️⃣ Mañana (VFC + TQR)", 
    "2️⃣ Hábitos/Confusores", 
    "3️⃣ Post-Partido (Sáb/Dom)",
    "📊 Panel Investigador"
])

# --- PESTAÑA 1: PRIORIDAD MATUTINA ---
with tab1:
    st.subheader("Protocolo Matutino (Al despertar)")
    st.info("Realiza primero tu medición en Kubios HRV en reposo y registra inmediatamente tu TQR.")
    
    with st.form("form_matutino"):
        col1, col2, col3 = st.columns(3)
        rmssd = col1.number_input("RMSSD (ms)", min_value=0.0, step=0.1)
        sdnn = col2.number_input("SDNN (ms)", min_value=0.0, step=0.1)
        fc_rep = col3.number_input("FC Reposo (lpm)", min_value=30, max_value=150, value=60)
        
        tqr = st.slider("Escala TQR (6 = Muy mal recuperado | 20 = Totalmente recuperado)", 6, 20, 14)
        archivo_kubios = st.file_uploader("Subir reporte CSV/PDF de Kubios (Opcional)", type=["csv", "pdf", "txt", "png", "jpg"])
        
        enviado_mat = st.form_submit_button("Guardar Registro Matutino", use_container_width=True)
        
        if enviado_mat:
            file_url = None
            if archivo_kubios:
                nombre_archivo = f"kubios/{arbitro}_{fecha_sel}_{archivo_kubios.name}"
                supabase.storage.from_("archivos_polar").upload(nombre_archivo, archivo_kubios.getvalue())
                file_url = supabase.storage.from_("archivos_polar").get_public_url(nombre_archivo)
                
            data = {
                "codigo_arbitro": arbitro,
                "fecha": str(fecha_sel),
                "rmssd": rmssd,
                "sdnn": sdnn,
                "fc_reposo": fc_rep,
                "tqr_puntaje": tqr,
                "archivo_kubios_url": file_url
            }
            supabase.table("registro_matutino").insert(data).execute()
            st.success("✅ VFC y TQR guardados correctamente.")

# --- PESTAÑA 2: FACTORES CONFUSORES ---
with tab2:
    st.subheader("Cuestionario de Control (Día anterior / Mañana)")
    with st.form("form_confusores"):
        horas_sueno = st.number_input("Horas de sueño anoche:", min_value=0.0, max_value=16.0, value=7.5, step=0.5)
        cal_sueno = st.slider("Calidad del sueño (1 = Muy mala | 5 = Excelente)", 1, 5, 3)
        cal_alim = st.slider("Calidad de alimentación ayer (1 = Muy mala | 5 = Excelente)", 1, 5, 3)
        
        alcohol = st.checkbox("¿Ingeriste bebidas alcohólicas ayer?")
        unidades_alc = st.number_input("Si marcaste sí, ¿cuántas copas/cervezas?", min_value=0, step=1)
        
        fumo = st.checkbox("¿Fumaste ayer o hoy por la mañana?")
        cigarros = st.number_input("Cantidad de cigarros:", min_value=0, step=1)
        
        analgesico = st.checkbox("¿Tomaste algún analgésico o antiinflamatorio?")
        det_analg = st.text_input("¿Cuál y qué dosis? (Ej. Ibuprofeno 400mg)")
        
        enviado_conf = st.form_submit_button("Guardar Factores de Control", use_container_width=True)
        
        if enviado_conf:
            data = {
                "codigo_arbitro": arbitro,
                "fecha": str(fecha_sel),
                "horas_sueno": horas_sueno,
                "calidad_sueno": cal_sueno,
                "calidad_alimentacion": cal_alim,
                "consumo_alcohol": alcohol,
                "unidades_alcohol": unidades_alc,
                "fumo": fumo,
                "cantidad_cigarros": cigarros,
                "tomo_analgesicos": analgesico,
                "detalle_analgesico": det_analg
            }
            supabase.table("factores_confusores").insert(data).execute()
            st.success("✅ Factores confusores registrados.")

# --- PESTAÑA 3: POST-PARTIDO ---
with tab3:
    st.subheader("Registro Post-Partido (30 min después)")
    with st.form("form_partido"):
        minutos = st.number_input("Duración total del partido (minutos):", min_value=1, max_value=150, value=90)
        rpe = st.slider("Percepción del Esfuerzo sRPE (0 = Reposo | 10 = Máximo)", 0, 10, 7)
        
        col_fc1, col_fc2 = st.columns(2)
        fc_med = col_fc1.number_input("FC Media del partido (lpm)", min_value=0, max_value=230, value=145)
        fc_max = col_fc2.number_input("FC Máxima del partido (lpm)", min_value=0, max_value=230, value=185)
        
        archivo_polar = st.file_uploader("Subir archivo CSV del Polar H10 (Polar Flow/Beat)", type=["csv", "txt"])
        
        enviado_part = st.form_submit_button("Guardar Datos del Partido", use_container_width=True)
        
        if enviado_part:
            file_url = None
            if archivo_polar:
                nombre_archivo = f"partidos/{arbitro}_{fecha_sel}_{archivo_polar.name}"
                supabase.storage.from_("archivos_polar").upload(nombre_archivo, archivo_polar.getvalue())
                file_url = supabase.storage.from_("archivos_polar").get_public_url(nombre_archivo)
                
            carga_ua = minutos * rpe
            data = {
                "codigo_arbitro": arbitro,
                "fecha": str(fecha_sel),
                "minutos_jugados": minutos,
                "rpe": rpe,
                "carga_interna_ua": carga_ua,
                "fc_media": fc_med,
                "fc_maxima": fc_max,
                "archivo_polar_url": file_url
            }
            supabase.table("registro_partido").insert(data).execute()
            st.success(f"✅ Partido guardado. Carga Interna calculada: {carga_ua} UA.")

# --- PESTAÑA 4: DESCARGA PARA TESIS ---
with tab4:
    st.subheader("Panel de Investigador (Exportar Datos)")
    clave = st.text_input("Contraseña de investigador:", type="password")
    
    if clave == st.secrets["ADMIN_PASSWORD"]:
        st.success("Acceso concedido")
        
        res_mat = supabase.table("registro_matutino").select("*").execute().data
        res_conf = supabase.table("factores_confusores").select("*").execute().data
        res_part = supabase.table("registro_partido").select("*").execute().data
        
        df_mat = pd.DataFrame(res_mat)
        df_conf = pd.DataFrame(res_conf)
        df_part = pd.DataFrame(res_part)
        
        st.write("**Registros Matutinos (VFC + TQR)**")
        st.dataframe(df_mat)
        if not df_mat.empty:
            st.download_button("⬇️ Descargar VFC y TQR (CSV)", df_mat.to_csv(index=False).encode('utf-8'), "vfc_tqr_tesis.csv", "text/csv")
            
        st.write("**Factores Confusores**")
        st.dataframe(df_conf)
        if not df_conf.empty:
            st.download_button("⬇️ Descargar Confusores (CSV)", df_conf.to_csv(index=False).encode('utf-8'), "confusores_tesis.csv", "text/csv")
            
        st.write("**Registros Post-Partido**")
        st.dataframe(df_part)
        if not df_part.empty:
            st.download_button("⬇️ Descargar Partidos (CSV)", df_part.to_csv(index=False).encode('utf-8'), "partidos_tesis.csv", "text/csv")
