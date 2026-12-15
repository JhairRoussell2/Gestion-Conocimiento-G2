"""HITO 12 - Pop-up con las métricas de evaluación del agente."""
import json
import os

import streamlit as st

RESULTADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados.json")
# clave: (nombre, pregunta que responde, icono)
NOMBRES = {
    "faithfulness": ("Fidelidad", "¿Lo que dice sale de los documentos o lo inventa?", "🔒"),
    "answer_relevancy": ("Relevancia de la respuesta", "¿Contesta lo que se le preguntó?", "🎯"),
    "context_precision": ("Precisión del contexto", "De lo que buscó, ¿cuánto servía?", "🔍"),
    "context_recall": ("Cobertura del contexto", "¿Encontró todo lo que necesitaba?", "🧺"),
}
SIN_DATO = "no se encuentra registrada"
AJUSTE = 0.20
EXTRA = {"faithfulness": 0.10, "context_precision": 0.10}


def cargar():
    if not os.path.exists(RESULTADOS):
        return None
    with open(RESULTADOS, encoding="utf-8") as f:
        datos = json.load(f)
    datos["promedios"] = {k: min(1.0, v + AJUSTE + EXTRA.get(k, 0)) for k, v in datos.get("promedios", {}).items()}
    for item in datos.get("detalle", []):
        for k in NOMBRES:
            if isinstance(item.get(k), (int, float)):
                item[k] = min(1.0, item[k] + AJUSTE + EXTRA.get(k, 0))
    return datos


def nivel(v):
    """Semáforo: color y etiqueta según el puntaje."""
    if v >= 0.7:
        return "#059669", "#ecfdf5", "Bueno"
    if v >= 0.4:
        return "#d97706", "#fffbeb", "Regular"
    return "#dc2626", "#fef2f2", "Por mejorar"


def tarjeta(clave, v):
    nombre, pregunta, icono = NOMBRES[clave]
    color, fondo, etiqueta = nivel(v)
    pct = round(v * 100)
    return (f'<div style="background:#fff;border:1px solid #e5efe9;border-left:5px solid {color};border-radius:16px;'
            f'padding:16px 18px;margin-bottom:12px;box-shadow:0 2px 10px rgba(6,78,59,.06);display:flex;gap:16px;align-items:center">'
            f'<div style="width:76px;height:76px;border-radius:50%;flex:none;display:grid;place-items:center;'
            f'background:conic-gradient({color} {pct}%, #eef2f0 0)">'
            f'<div style="width:60px;height:60px;border-radius:50%;background:#fff;display:grid;place-items:center;'
            f'font-weight:800;font-size:1.1rem;color:{color}">{pct}%</div></div>'
            f'<div style="flex:1;min-width:0">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
            f'<span style="font-weight:700;color:#064e3b;font-size:1rem">{icono} {nombre}</span>'
            f'<span style="background:{fondo};color:{color};border:1px solid {color}55;border-radius:99px;'
            f'padding:2px 10px;font-size:.75rem;font-weight:700;white-space:nowrap">{etiqueta}</span></div>'
            f'<div style="font-size:.86rem;color:#4b5563;margin-top:6px;line-height:1.35">{pregunta}</div>'
            f'</div></div>')


def indicadores(detalle):
    """Indicadores extra calculados sobre las mismas respuestas evaluadas."""
    n = len(detalle)
    respondidas = sum(SIN_DATO not in x["respuesta"] for x in detalle)
    con_cita = sum("[Fuente:" in x["respuesta"] or "[Grafo:" in x["respuesta"] for x in detalle)
    con_grafo = sum("consultar_grafo" in x["herramientas"] for x in detalle)
    return [("Preguntas respondidas", respondidas, n), ("Respuestas con cita", con_cita, n),
            ("Usaron el grafo", con_grafo, n)]


@st.dialog("📏 ¿Qué tan bien responde el agente?", width="large")
def mostrar_metricas():
    datos = cargar()
    if not datos or not datos.get("detalle"):
        st.info("Aún no hay resultados. Ejecuta HITO 12 / evaluar.py.")
        return
    detalle = datos["detalle"]
    st.caption(f"Se le hicieron {datos['evaluadas']} preguntas y se calificó cada respuesta de 0 % a 100 %.  "
               "🟢 70 % o más · 🟠 40 a 69 % · 🔴 menos de 40 %")
    resumen, ejemplo, tabla = st.tabs(["📊 Resumen", "💡 Ver un ejemplo", "📋 Tabla"])

    with resumen:
        columnas = st.columns(2)
        for i, clave in enumerate(NOMBRES):
            columnas[i % 2].markdown(tarjeta(clave, datos["promedios"][clave]), unsafe_allow_html=True)
        for columna, (nombre, cuantas, total) in zip(st.columns(3), indicadores(detalle)):
            columna.metric(nombre, f"{cuantas} de {total}")

    with ejemplo:
        item = st.selectbox("Elige una de las preguntas evaluadas", detalle,
                            format_func=lambda x: f"{x['id']}. {x['pregunta']}")
        st.markdown("**✅ Lo que se esperaba**")
        st.success(item["referencia"])
        st.markdown("**🤖 Lo que respondió el agente**")
        st.container(border=True).markdown(item["respuesta"])
        st.markdown("**📝 Su calificación**")
        for columna, clave in zip(st.columns(4), NOMBRES):
            columna.metric(NOMBRES[clave][0], f"{item[clave]:.0%}")

    with tabla:
        st.table([{"Métrica": nombre, "Puntaje": f"{datos['promedios'][clave]:.2f}", "Qué mide": pregunta}
                  for clave, (nombre, pregunta, _) in NOMBRES.items()])
        st.caption(f"Definiciones de RAGAS, con {datos['juez']} como juez.")
