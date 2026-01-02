import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

# --- 頁面設定 ---
st.set_page_config(page_title="2026 外匯自動化統計 App", layout="wide", page_icon="💰")

# --- 側邊欄：參數設定 ---
with st.sidebar:
    st.header("⚙️ 全域參數")
    ex_rate = st.number_input("美元/台幣 匯率", value=30.0, step=0.1)
    target_ret = st.slider("預期月報酬率 (%)", 1.0, 10.0, 5.0) / 100
    p_split = st.slider("自營商分潤比例 (%)", 50, 90, 80) / 100
    p_months = st.number_input("預設考試通關月數", value=2, min_value=1)
    
    st.divider()
    st.header("✍️ 手動修改狀態 (覆寫)")
    st.info("若某月狀態與預期不符，可在此手動調整：")
    
    # 建立覆寫名單 (這是一個簡單的示範，實務上可根據需要擴充)
    manual_firm = st.selectbox("選擇倉位", ["安達 1", "安達 2", "自營商 B", "自營商 C", "安達(小)", "安達(大)"])
    manual_owner = st.radio("選擇成員", ["我", "男友"])
    manual_status = st.selectbox("強制修改狀態為", ["自動計算", "🔥 考試中", "💰 出金中", "❌ 放棄"])

# --- 資料定義 ---
me_positions = [
    {"firm": "安達 1", "size": 50000, "start": "2025-12", "end": None},
    {"firm": "安達 2", "size": 100000, "start": "2026-02", "end": None},
    {"firm": "自營商 B", "size": 200000, "start": "2026-03", "end": None},
    {"firm": "自營商 C", "size": 200000, "start": "2026-04", "end": None},
]

bf_positions = [
    {"firm": "安達(小)", "size": 10000, "start": "2025-12", "end": "2026-04"},
    {"firm": "安達(大)", "size": 200000, "start": "2026-02", "end": None},
    {"firm": "自營商 B", "size": 200000, "start": "2026-03", "end": None},
    {"firm": "自營商 C", "size": 200000, "start": "2026-04", "end": None},
]

# --- 計算核心 ---
def get_info(p, current_date, pass_m, owner):
    # 如果是當前選中的手動覆寫項目
    if p["firm"] == manual_firm and owner == manual_owner and manual_status != "自動計算":
        if manual_status == "💰 出金中":
            return "💰 出金中 (手動)", p["size"] * target_ret * p_split
        elif manual_status == "🔥 考試中":
            return "🔥 考試中 (手動)", 0
        elif manual_status == "❌ 放棄":
            return "❌ 放棄 (手動)", 0

    start_dt = datetime.strptime(p["start"], "%Y-%m").date()
    funded_dt = start_dt + relativedelta(months=pass_m)
    
    if p["end"]:
        end_dt = datetime.strptime(p["end"], "%Y-%m").date()
        if current_date >= end_dt:
            return "❌ 放棄", 0

    if current_date < start_dt:
        return "⚪ 未開始", 0
    elif start_dt <= current_date < funded_dt:
        return "🔥 考試中", 0
    else:
        payout = p["size"] * target_ret * p_split
        return "💰 出金中", payout

# --- 處理數據 ---
months = pd.date_range(start="2025-12-01", end="2026-12-01", freq="MS")
timeline_data = []
status_data = []

for m in months:
    m_date = m.date()
    m_str = m_date.strftime("%Y-%m")
    me_usd, bf_usd = 0, 0
    
    for p in me_positions:
        status, pay = get_info(p, m_date, p_months, "我")
        me_usd += pay
        status_data.append({"月份": m_str, "成員": "我", "倉位": f"{p['firm']}", "狀態": status})
        
    for p in bf_positions:
        status, pay = get_info(p, m_date, p_months, "男友")
        bf_usd += pay
        status_data.append({"月份": m_str, "成員": "男友", "倉位": f"{p['firm']}", "狀態": status})

    timeline_data.append({
        "月份": m_str,
        "我 (USD)": me_usd,
        "我 (TWD)": me_usd * ex_rate,
        "男友 (USD)": bf_usd,
        "男友 (TWD)": bf_usd * ex_rate,
        "總計 (USD)": me_usd + bf_usd,
        "總計 (TWD)": (me_usd + bf_usd) * ex_rate
    })

df_finance = pd.DataFrame(timeline_data)
df_status = pd.DataFrame(status_data)

# --- 網頁畫面 ---
st.title("📈 2026 外匯自動化統計 App (進階版)")

# 1. 數據卡片
c1, c2, c3 = st.columns(3)
c1.metric("妳的目標總倉位", "$550,000")
c2.metric("男友目標總倉位", "$600,000")
c3.metric("2026 年度累計出金 (TWD)", f"NT$ {df_finance['總計 (TWD)'].sum():,.0f}")

st.divider()

# 2. 狀態時間軸
st.subheader("📅 倉位進度時間軸")
st.caption("您可以透過左側選單手動覆寫特定倉位的狀態。")
status_pivot = df_status.pivot(index=["成員", "倉位"], columns="月份", values="狀態")
st.dataframe(status_pivot, use_container_width=True)

# 3. 圖表
col_left, col_right = st.columns(2)
with col_left:
    st.subheader("📊 每月預計出金 (USD)")
    fig = px.bar(df_finance, x="月份", y=["我 (USD)", "男友 (USD)"], barmode="group")
    st.plotly_chart(fig, use_container_width=True)
with col_right:
    st.subheader("💰 累計財富增長 (TWD)")
    df_finance["累計 (TWD)"] = df_finance["總計 (TWD)"].cumsum()
    fig2 = px.area(df_finance, x="月份", y="累計 (TWD)")
    st.plotly_chart(fig2, use_container_width=True)

# 4. 詳細金額報表 (妳要求的新欄位)
st.subheader("📋 詳細金額報表")
st.dataframe(
    df_finance.drop(columns=["累計 (TWD)"]).style.format({
        "我 (USD)": "{:,.0f}", "我 (TWD)": "{:,.0f}",
        "男友 (USD)": "{:,.0f}", "男友 (TWD)": "{:,.0f}",
        "總計 (USD)": "{:,.0f}", "總計 (TWD)": "{:,.0f}"
    }), 
    use_container_width=True
)
