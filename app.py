import streamlit as st
import sqlite3
import pandas as pd
import datetime

# ---------------------------------------------------------
# 1. データベースの準備
# ---------------------------------------------------------
def get_connection():
    return sqlite3.connect('kakeibo.db')

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE,
            category TEXT,
            amount INTEGER,
            type TEXT,
            note TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------
# 2. デザインと入力画面
# ---------------------------------------------------------
st.set_page_config(page_title="家計簿アプリ", layout="wide") # 画面を広く使う設定を追加
st.title("💰 家計簿アプリ Ver.2.1")

# --- A. サイドバー（操作パネル） ---
st.sidebar.header("🛠 操作パネル")

# 1. 表示する月の選択
st.sidebar.subheader("📅 表示する月")
today = datetime.date.today()
selected_year = st.sidebar.selectbox("年", range(2024, 2027), index=1)
selected_month = st.sidebar.selectbox("月", range(1, 13), index=today.month - 1)

# 2. 今月の予算設定
st.sidebar.subheader("🎯 今月の目標")
budget = st.sidebar.number_input("今月の予算 (円)", min_value=0, value=50000, step=1000)

# 3. 入力フォーム
st.sidebar.markdown("---")
st.sidebar.subheader("📝 新しい記録")
date = st.sidebar.date_input("日付", today)
type_option = st.sidebar.radio("種類", ["支出", "収入"], horizontal=True)
category = st.sidebar.selectbox("カテゴリー", ["食費", "交通費", "日用品", "家賃", "給料", "娯楽", "その他"])
amount = st.sidebar.number_input("金額 (円)", min_value=0, step=100)
note = st.sidebar.text_input("メモ")

if st.sidebar.button("追加する"):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO transactions (date, category, amount, type, note) VALUES (?, ?, ?, ?, ?)",
              (date, category, amount, type_option, note))
    conn.commit()
    conn.close()
    st.sidebar.success("保存しました！")


# ---------------------------------------------------------
# 3. メイン画面（分析と表示）
# ---------------------------------------------------------
conn = get_connection()
df = pd.read_sql("SELECT * FROM transactions", conn)
conn.close()

if not df.empty:
    df["date"] = pd.to_datetime(df["date"])

    # フィルター処理
    df_filtered = df[
        (df["date"].dt.year == selected_year) & 
        (df["date"].dt.month == selected_month)
    ]

    st.header(f"{selected_year}年 {selected_month}月の家計簿")

    # --- 集計ロジック ---
    total_income = df_filtered[df_filtered["type"] == "収入"]["amount"].sum()
    total_expense = df_filtered[df_filtered["type"] == "支出"]["amount"].sum()
    balance = total_income - total_expense  # 収支差額
    remaining_budget = budget - total_expense # 予算残り

    # --- 表示ロジック（4列表示） ---
    col1, col2, col3, col4 = st.columns(4)
    
    col1.metric("💰 収入", f"¥{total_income:,}")
    col2.metric("💸 支出", f"¥{total_expense:,}")
    # balanceがプラスなら緑、マイナスなら赤で矢印が出ます
    col3.metric("⚖️ 収支バランス", f"¥{balance:,}", delta=f"{balance:,}円")
    col4.metric("🏦 予算残り", f"¥{remaining_budget:,}")

    # --- 予算管理メーター ---
    st.subheader("📊 予算の状況")
    
    if total_expense > budget:
        st.error(f"⚠️ 予算オーバーです！ ({total_expense - budget}円 の赤字)")
    else:
        if budget > 0:
            usage_ratio = total_expense / budget
            st.progress(min(usage_ratio, 1.0))
            if usage_ratio >= 0.8:
                st.warning(f"⚠️ ピンチ！予算の80%を使いました。あと {remaining_budget}円 です。")
            else:
                st.success(f"✅ 順調です！あと {remaining_budget}円 使えます。")

    # --- グラフと履歴 ---
    st.markdown("---")
    left_column, right_column = st.columns([1, 1])

    with left_column:
        st.subheader("内訳グラフ")
        expense_df = df_filtered[df_filtered["type"] == "支出"]
        if not expense_df.empty:
            chart_data = expense_df.groupby("category")["amount"].sum()
            st.bar_chart(chart_data)
        else:
            st.info("支出データがありません")

    with right_column:
        st.subheader("履歴")
        show_df = df_filtered.copy()
        show_df["date"] = show_df["date"].dt.strftime("%Y-%m-%d")
        st.dataframe(show_df[["date", "category", "amount", "note", "type"]], hide_index=True, use_container_width=True)

else:
    st.info("データがまだありません。サイドバーから入力してください。")