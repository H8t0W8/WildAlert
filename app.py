import os
import streamlit as st
from PIL import Image
import pandas as pd
from model import WildlifeMonitorModel
from alerts import CAMERAS_DB, SETTLEMENT, evaluate_danger, send_telegram_alert
from generate_logs import generate_synthetic_logs

st.set_page_config(page_title="WildAlert: Антиконфликт", layout="wide")
st.title("WildAlert: Система мониторинга дикой природы")

@st.cache_resource
def load_ml_model() -> WildlifeMonitorModel:
    return WildlifeMonitorModel()

if not os.path.exists("data/camera_logs.csv"):
    generate_synthetic_logs()

with st.sidebar:
    st.header("Настройки системы")
    selected_camera = st.selectbox("Источник снимка (Фотоловушка)", list(CAMERAS_DB.keys()))
    st.divider()
    st.subheader("Оповещения (Telegram)")
    tg_token = st.text_input("Bot Token", type="password")
    tg_chat_id = st.text_input("Chat ID")

tab_live, tab_analytics = st.tabs(["📷 Анализ снимка (Онлайн)", "📈 Тренды, статистика и карта"])

with tab_live:
    uploaded_file = st.file_uploader("Загрузите снимок с фотоловушки", type=["jpg", "jpeg", "png"])

    if uploaded_file:
        image = Image.open(uploaded_file).convert("RGB")
        model = load_ml_model()

        with st.spinner("Анализ кадра моделями YOLOv8 + BioCLIP..."):
            result = model.analyze_image(image)
            alerts = evaluate_danger(result["objects"], selected_camera)

        for alert in alerts:
            if alert["level"] == "critical":
                st.error(alert["message"])
            else:
                st.warning(alert["message"])

            if tg_token and tg_chat_id:
                send_telegram_alert(alert["message"], tg_token, tg_chat_id)

        if not alerts and result["objects"]:
            st.success("✅ Угроз не выявлено: животные находятся в глубине заповедной зоны.")

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Результат детекции")
            st.image(result["annotated_image"], use_container_width=True)
        with col2:
            st.subheader("Распознанные объекты")
            if result["objects"]:
                st.dataframe(pd.DataFrame(result["objects"]), use_container_width=True)
            else:
                st.info("На снимке не найдено животных или людей.")

with tab_analytics:
    df_logs = pd.read_csv("data/camera_logs.csv")
    species_filter = st.multiselect(
        "Фильтр по видам животных",
        options=df_logs["species_ru"].unique(),
        default=df_logs["species_ru"].unique()
    )
    df_filtered = df_logs[df_logs["species_ru"].isin(species_filter)]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Всего фиксаций (30 дн.)", len(df_filtered))
    m2.metric("Амурский тигр", len(df_filtered[df_filtered["species_en"] == "Amur tiger"]))
    m3.metric("Бурый медведь", len(df_filtered[df_filtered["species_en"] == "brown bear"]))
    m4.metric("Критических тревог (< 3 км)", len(df_filtered[df_filtered["status"] == "Критично"]))

    st.divider()
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.subheader("Динамика встреч по дням (Тренд)")
        st.line_chart(df_filtered.groupby(["date", "species_ru"]).size().unstack(fill_value=0))
    with chart_col2:
        st.subheader("Суточная активность (по часам)")
        st.bar_chart(df_filtered.groupby(["hour", "species_ru"]).size().unstack(fill_value=0))

    st.subheader("Карта фотоловушек и населённого пункта")
    map_points = []
    for cam_name, coords in CAMERAS_DB.items():
        crit_count = len(df_logs[(df_logs["camera_id"] == cam_name) & (df_logs["status"] == "Критично")])
        map_points.append({
            "lat": coords["lat"],
            "lon": coords["lon"],
            "color": "#FF0000" if crit_count > 0 else "#00AA00",
            "size": 120
        })
    map_points.append({
        "lat": SETTLEMENT["lat"],
        "lon": SETTLEMENT["lon"],
        "color": "#0066FF",
        "size": 180
    })
    st.map(pd.DataFrame(map_points), color="color", size="size")
    st.caption("🔵 Синяя точка — п. Барабаш | 🔴 Красные — камеры с опасными выходами хищников | 🟢 Зелёные — безопасная зона")
