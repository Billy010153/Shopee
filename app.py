import streamlit as st
import subprocess
import pandas as pd
import sqlite3
import sys
from sqlalchemy import create_engine 
import psycopg2

st.set_page_config(page_title="蝦皮購物網站資料抓取", page_icon="🛒", layout="wide")

st.title("🛒 蝦皮購物網站資料抓取")

st.info("""
**💡 操作步驟說明：**
1. 請先確保已透過「安全模式（Port 9222）」啟動 Chrome 瀏覽器。
2. 在該瀏覽器中手動前往蝦皮網頁，搜尋您要的商品，並將畫面停留在「搜尋結果清單」。
3. 確認畫面無驗證碼阻擋後，點擊下方【抓取當前畫面商品】按鈕。
""")

if st.button("🚀 抓取當前畫面商品", type="primary"):
    with st.spinner('正在掃描瀏覽器畫面並抓取資料...'):
        try:
            import os
            my_env = os.environ.copy()
            my_env["PYTHONIOENCODING"] = "utf-8"
            
            result = subprocess.run(
                [sys.executable, "crawler.py"], 
                capture_output=True, text=True, check=True,
                encoding='utf-8', env=my_env
            )
            
            st.success("✅ 抓取完成")
            
            try:
                # 建立 SQLAlchemy 連線引擎 (格式：postgresql://帳號:密碼@主機:埠號/資料庫名)
                engine = create_engine('postgresql://postgres:密碼@localhost:5432/shopee_db')
                
                query = "SELECT * FROM products ORDER BY created_at DESC LIMIT 15"
                df = pd.read_sql_query(query, engine)
                
                if not df.empty:
                    st.write("### 📦 抓取結果預覽：")
                    st.dataframe(df, use_container_width=True)

                    # 解決 Excel 亂碼的 utf-8-sig
                    csv_string = df.to_csv(index=False, encoding='utf-8-sig')

                    csv_bytes = csv_string.encode('utf-8-sig')

                    st.download_button(
                        label="📥 下載為 CSV 檔案",
                        data=csv_bytes, 
                        file_name='shopee_scraped_data.csv',
                        mime='text/csv',
                    )
                else:
                    st.warning("資料庫中目前沒有資料。")
                    
            except Exception as db_error:
                st.error(f"資料庫讀取失敗，請確認 PostgreSQL 是否有啟動: {db_error}")
        except subprocess.CalledProcessError as e:
            st.error(f"執行 crawler.py 失敗: {e}")
        except Exception as e:
            st.error(f"發生錯誤: {e}")