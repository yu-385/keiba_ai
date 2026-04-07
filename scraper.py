import requests
from bs4 import BeautifulSoup
import pandas as pd
import re

def scrape_netkeiba_shutuba(race_id):
    """
    netkeibaの出馬表ページからデータをスクレイピングし、
    出走馬のリストとオッズ（取得可能な場合）を返す関数です。
    """
    # レースIDを文字列にして前後の空白を取り除きます
    str_race_id = str(race_id).strip()
    
    # レースIDの5〜6文字目（場所コード）を見て、中央(JRA)か地方(NAR)かを判定します
    # JRAの競馬場コードは01〜10、地方はそれより大きい数値になります
    place_code = int(str_race_id[4:6])
    if place_code <= 10:
        url = f"https://race.netkeiba.com/race/shutuba.html?race_id={str_race_id}"
    else:
        url = f"https://nar.netkeiba.com/race/shutuba.html?race_id={str_race_id}"

    
    # User-Agentを指定してアクセスを自然に見せます
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    response = requests.get(url, headers=headers)
    response.encoding = 'EUC-JP' # netkeibaは通常EUC-JPです
    
    if response.status_code != 200:
        raise Exception(f"ページの取得に失敗しました。Status Code: {response.status_code}")
        
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 出走馬の行を取得
    horse_rows = soup.find_all("tr", class_="HorseList")
    
    horse_data = []
    
    for row in horse_rows:
        try:
            # 馬番（NARは「Umaban1」など数字がつくため正規表現で広めにマッチ）
            umaban_td = row.find("td", class_=re.compile(r"Umaban"))
            umaban = int(umaban_td.text.strip()) if umaban_td else None
            
            # 馬名
            horse_name_td = row.find("span", class_="HorseName")
            horse_name = horse_name_td.text.strip() if horse_name_td else "不明"
            
            # オッズ（単勝）
            odds_td = row.find("td", class_="Txt_R")
            odds_str = odds_td.text.strip() if odds_td else "0.0"
            
            # 「***」などの未確定文字を排除して数値変換
            try:
                odds = float(odds_str)
            except ValueError:
                odds = 0.0
                
            # 騎手
            jockey_a = row.find("td", class_="Jockey").find("a")
            jockey = jockey_a.text.strip() if jockey_a else "不明"
            
            # 斤量（JRAとNARの両対応）
            weight = "0"
            # NAR用の斤量は Txt_C クラスのtdに入っていることが多い
            for txt_c in row.find_all("td", class_="Txt_C"):
                if re.match(r"^\d{2}\.\d$", txt_c.text.strip()):
                    weight = txt_c.text.strip()
                    break
            
            # もしNAR方式で見つからなければJRA方式（Jockeyのtd内のspan）を探す
            if weight == "0":
                jockey_td = row.find("td", class_="Jockey")
                if jockey_td:
                    for span in jockey_td.find_all("span"):
                        if re.match(r"^\d{2}\.\d$", span.text.strip()) or str(span.text.strip()).isdigit():
                            weight = span.text.strip()
            
            if umaban is not None:
                horse_data.append({
                    "馬番": umaban,
                    "馬名": horse_name,
                    "騎手": jockey,
                    "オッズ": odds,
                    "斤量": weight
                })
        except Exception as e:
            # 一部の行のパースに失敗してもスキップして続行します
            print(f"Error parsing row: {e}")
            continue
            
    # pandas DataFrameに変換
    df = pd.DataFrame(horse_data)
    return df

# テスト実行用
if __name__ == "__main__":
    # 例: 2024年東京1R
    sample_id = "202405010101"
    df = scrape_netkeiba_shutuba(sample_id)
    print(df)
