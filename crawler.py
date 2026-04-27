import sys
import psycopg2
import os
from playwright.sync_api import sync_playwright

def run_crawler():
    page = None
    conn = None
    try:
        with sync_playwright() as pw:
            # 使用 CDP 模式接管 Chrome
            print("🔗 嘗試連接 Chrome (Port: 9222)...")
            browser = pw.chromium.connect_over_cdp("http://127.0.0.1:9222")
            context = browser.contexts[0]
            
            # 自動尋找蝦皮分頁 (解決變數 shadowing 問題)
            target_page = None
            for pg in context.pages:
                if "shopee.tw" in pg.url or "蝦皮" in pg.title():
                    target_page = pg
                    break
            
            if not target_page:
                print("❌ 找不到蝦皮分頁！請確保 Chrome 視窗已經打開蝦皮搜尋結果。")
                return
            
            page = target_page
            print(f"🎯 已成功鎖定蝦皮分頁：{page.title()}")
            
            # 2. 強迫頁面載入內容 (動態捲動)
            print("⏳ 正在捲動頁面以載入動態內容...")
            page.keyboard.press("PageDown")
            page.wait_for_timeout(500)
            page.keyboard.press("PageDown")
            page.wait_for_timeout(800)

            conn = psycopg2.connect(
                dbname="shopee_db",
                user="postgres",
                password="密碼",
                host="127.0.0.1",
                port="5432"
            )
            c = conn.cursor()
            
            c.execute('''CREATE TABLE IF NOT EXISTS products 
             (name TEXT, price TEXT, location TEXT, rating TEXT, 
              description TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            conn.commit()

            print("🔍 正在偵測商品區塊...")
            selectors = [
                'div[data-sqe="item"]', 
                'a[href*="/product/"]', 
                '.shopee-search-item-result__item'
            ]
            
            items = []
            for sel in selectors:
                found = page.locator(sel).all()
                if len(found) > 0:
                    items = found
                    print(f"✅ 成功使用標籤 [{sel}] 抓到 {len(items)} 個商品")
                    break
            
            if not items:
                print("❌ 所有標籤都失效了，請確認 Chrome 畫面是否有顯示商品。")
                return

            count = 0
            for item in items[:15]: 
                try:
                    # 細節
                    name_el = item.locator('div.line-clamp-2')
                    name = name_el.inner_text() if name_el.count() > 0 else "未知商品"

                    price_el = item.locator(r'span.text-base\/5')
                    price = price_el.inner_text() if price_el.count() > 0 else "0"

                    # 評分
                    rating_el = item.locator(r'div.text-shopee-black87.text-xs\/sp14')
                    rating = rating_el.inner_text() if rating_el.count() > 0 else "0.0"

                    # 地點
                    loc_el = item.locator('span.align-middle').last
                    location = loc_el.inner_text() if loc_el.count() > 0 else "未知地點"

                    c.execute(
                        "INSERT INTO products (name, price, location, rating) VALUES (%s, %s, %s, %s)",
                        (name, price, location, rating)
                    )
                    conn.commit()
                    count += 1
                    print(f"📦 [{count}] 已存入：{name[:10]}... | 評分：{rating} | 地點：{location}")

                except Exception as e:
                    continue
            
            print(f"🎉 任務完成，成功抓取 {count} 筆資料！")

    except Exception as e:
        print(f"❌ 嚴重錯誤: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    run_crawler()