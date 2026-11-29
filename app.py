"""PymeFlow - interfaz web (Streamlit). Ejecutar con:  streamlit run app.py"""
import os
import re
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from agent import (DEFAULT_PROFILE, create_client, daily_summary, dataframe_to_excel_bytes,
                   process_batch, results_to_dataframe)

load_dotenv()
st.set_page_config(page_title="PymeFlow", page_icon="🧶", layout="wide")

CATEGORY_LABEL = {"pedido": "🛒 Pedido", "cotizacion": "💬 Cotización",
                  "reclamo": "⚠️ Reclamo", "consulta": "❓ Consulta"}
URGENCY_LABEL = {"alta": "🔴 Alta", "media": "🟡 Media", "baja": "🟢 Baja"}


def load_sample():
    st.session_state["messages_text"] = Path("sample_messages.txt").read_text(encoding="utf-8")


def split_messages(text: str):
    return [m.strip() for m in re.split(r"\n\s*---+\s*\n", text) if m.strip()]


# ---------------- Barra lateral ----------------
with st.sidebar:
    st.header("⚙️ Configuración")
    api_key = st.text_input("Clave de API de Anthropic", type="password",
                            value=os.getenv("ANTHROPIC_API_KEY", ""))
    st.caption("Tu clave no se guarda; solo se usa durante esta sesión.")
    profile = st.text_area("Perfil del negocio (productos, precios, horarios)",
                           value=DEFAULT_PROFILE, height=380)
    st.caption("El agente solo usa esta información para responder. Edítala para tu negocio.")

# ---------------- Cabecera ----------------
st.title("🧶 PymeFlow")
st.write("Convierte mensajes desordenados de WhatsApp o correo en **pedidos organizados** y "
         "**respuestas listas para enviar**.")

st.text_area("Pega los mensajes de tus clientes (sepáralos con una línea `---`)",
             key="messages_text", height=260,
             placeholder="Hola quiero 2 tortas para el sábado...\n\n---\n\nCuánto cuesta...")
col1, col2, _ = st.columns([1, 1, 4])
col1.button("📋 Cargar ejemplos", on_click=load_sample)
run = col2.button("🚀 Procesar", type="primary")

# ---------------- Procesamiento ----------------
if run:
    msgs = split_messages(st.session_state.get("messages_text", ""))
    if not api_key:
        st.error("Falta la clave de API (barra lateral o archivo .env).")
    elif not msgs:
        st.warning("Pega al menos un mensaje.")
    else:
        client = create_client(api_key)
        bar = st.progress(0.0, text="Procesando mensajes...")
        results = process_batch(client, msgs, profile,
                                on_progress=lambda i, n: bar.progress(i / n, text=f"Procesando {i}/{n}"))
        try:
            summary = daily_summary(client, results, profile)
        except Exception as e:
            summary = f"No se pudo generar el resumen: {e}"
        bar.empty()
        st.session_state["results"] = results
        st.session_state["summary"] = summary
        # Guardar también una copia local en Excel
        df_saved = results_to_dataframe(results)
        if not df_saved.empty:
            Path("output").mkdir(exist_ok=True)
            Path("output/pedidos.xlsx").write_bytes(dataframe_to_excel_bytes(df_saved))

# ---------------- Resultados ----------------
results = st.session_state.get("results")
if results:
    ok = [r for r in results if not r["error"]]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Mensajes", len(results))
    m2.metric("Pedidos", sum(1 for r in ok if r["category"] == "pedido"))
    m3.metric("Urgentes", sum(1 for r in ok if r["urgency"] == "alta"))
    m4.metric("Con datos faltantes", sum(1 for r in ok if r["missing"]))

    st.subheader("📊 Resumen del día")
    st.info(st.session_state.get("summary", ""))

    st.subheader("✉️ Mensajes y respuestas")
    for i, r in enumerate(results):
        if r["error"]:
            with st.expander(f"Mensaje {i+1} — ❌ Error", expanded=True):
                st.error(r["error"])
                st.caption(r["message"])
            continue
        title = (f"Mensaje {i+1} — {CATEGORY_LABEL.get(r['category'], r['category'])} · "
                 f"Urgencia {URGENCY_LABEL.get(r['urgency'], r['urgency'])}")
        with st.expander(title, expanded=(i == 0)):
            st.markdown(f"**Mensaje del cliente:** {r['message']}")
            st.caption(f"Razón: {r['reason']}")
            if r["order"]:
                o = r["order"]
                st.markdown(f"**Cliente:** {o.get('customer') or '—'} · "
                            f"**Entrega:** {o.get('delivery_date') or '—'} · "
                            f"**Dirección:** {o.get('delivery_address') or '—'}")
                st.table([{"Producto": it["product"], "Cantidad": it["quantity"],
                           "Unidad": it.get("unit") or ""} for it in o["items"]])
            if r["missing"]:
                st.warning("Faltan datos: " + ", ".join(r["missing"]))
            st.text_area("Respuesta sugerida (puedes editarla)", value=r["reply"],
                         key=f"reply_{i}", height=130)
            st.checkbox("✅ Aprobar para enviar", key=f"ok_{i}")

    df = results_to_dataframe(results)
    st.subheader("📑 Tabla de pedidos")
    if df.empty:
        st.write("No hay pedidos en este lote.")
    else:
        st.dataframe(df.drop(columns=["Mensaje original"]), use_container_width=True)
        st.download_button("⬇️ Descargar Excel", data=dataframe_to_excel_bytes(df),
                           file_name="pedidos.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
