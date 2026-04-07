import pandas as pd
import numpy as np

def calculate_expected_value(df: pd.DataFrame) -> pd.DataFrame:
    """
    取得した出走馬データ（DataFrame）に対して、
    ダミーのAI勝率予測を行い、オッズと掛け合わせて「期待値」を算出します。
    """
    if df.empty:
        return df

    # --- 1. 勝率の予測（ダミーAIロジック） ---
    # 今回はプロトタイプのためAIによるガチ学習モデルの代わりに、
    # オッズの逆数などをベースにしつつ、ランダムな揺らぎを加えた「AI予測勝率」を擬似的に作ります。
    
    # オッズの逆数をベース（オッズが低い＝勝率が高い）
    base_prob = 1.0 / (df["オッズ"] + 0.1) 
    
    # ランダムなノイズを掛けてAIの独自予想っぽくする (0.8倍〜1.2倍)
    np.random.seed() # 毎回変わるように乱数列を初期化
    noise = np.random.uniform(0.8, 1.2, len(df))
    ai_prob = base_prob * noise
    
    # 確率の合計が100% (1.0) になるように正規化
    df["AI予測勝率"] = ai_prob / ai_prob.sum()

    # --- 2. 期待値（回収率）の算出 ---
    # 期待値 = 予測勝率 * 単勝オッズ
    # ※ 1.0 (100%) を超えれば長期的に買ってプラスになる計算です。
    df["期待値(単勝)"] = df["AI予測勝率"] * df["オッズ"]

    # 見やすくするためにパーセント表示用の列も作成
    df["AI予測勝率(%)"] = (df["AI予測勝率"] * 100).round(2)
    df["期待値(単勝)"] = df["期待値(単勝)"].round(2)
    
    # 予想印（◎, 〇, ▲, △, ☆）を勝率上位と期待値上位の2軸で付与
    df["ランク_勝率"] = df["AI予測勝率"].rank(method="first", ascending=False)
    df["ランク_期待値"] = df["期待値(単勝)"].rank(method="first", ascending=False)
    
    def assign_mark(rank):
        if rank == 1: return "◎"
        elif rank == 2: return "〇"
        elif rank == 3: return "▲"
        elif rank == 4: return "△"
        elif rank == 5: return "☆"
        return ""
        
    df["予想印(勝率)"] = df["ランク_勝率"].apply(assign_mark)
    df["予想印(期待値)"] = df["ランク_期待値"].apply(assign_mark)
    df = df.drop(columns=["ランク_勝率", "ランク_期待値"], errors="ignore")

    return df
