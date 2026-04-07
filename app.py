import streamlit as st
import pandas as pd
from scraper import scrape_netkeiba_shutuba
from model import calculate_expected_value

st.set_page_config(page_title="AI競馬予想アプリ", layout="wide")

st.title("🏇 AI競馬予想システム（プロトタイプ）")
st.write("指定したレースURL（netkeibaのrace_id）からデータを取得し、AIが勝率と期待値を計算します。")

# レースIDの入力
st.subheader("1. レース情報を入力")
race_id_input = st.text_input("netkeibaのレースID (12桁の数字 例: 202405020101)", "202405020101")

if st.button("予想を実行する!!"):
    if not race_id_input:
        st.error("レースIDを入力してください。")
    else:
        with st.spinner("出馬表とオッズを取得中..."):
            try:
                # 1. データのスクレイピング
                df_shutuba = scrape_netkeiba_shutuba(race_id_input)
                
                if df_shutuba.empty:
                    st.warning("データが取得できませんでした。レースIDが正しいか確認してください。（※まだオッズが発表されていない無効なレースの可能性があります）")
                else:
                    st.success("データ取得完了！期待値を計算しています...")
                    
                    # 2. 期待値の計算
                    df_result = calculate_expected_value(df_shutuba)
                    
                    # 必要なカラムだけを抽出して表示順を整理
                    display_cols = ["馬番", "予想印(勝率)", "予想印(期待値)", "馬名", "騎手", "斤量", "オッズ", "AI予測勝率(%)", "期待値(単勝)"]
                    df_display = df_result[display_cols]
                    
                    # 馬番の昇順にソート（出馬表本来の並びに合わせる）
                    df_display = df_display.sort_values("馬番", ascending=True).reset_index(drop=True)
                    
                    st.subheader(f"📊 予想結果 (レースID: {race_id_input})")
                    
                    # Streamlitの機能でテーブルをリッチに表示（期待値が1以上の行をハイライトするなど）
                    def highlight_expected_value(val):
                        if isinstance(val, (int, float)) and val >= 1.0:
                            return 'background-color: #ffcccc; color: red; font-weight: bold'
                        return ''
                        
                    # スタイルの詳細設定（中央揃え、ハイライト等）
                    styled_df = (
                        df_display.style
                        .map(highlight_expected_value, subset=['期待値(単勝)'])
                        .set_properties(subset=["馬番", "予想印(勝率)", "予想印(期待値)"], **{"text-align": "center"})
                    )
                        
                    # 列幅や桁数などの見た目の設定
                    col_config = {
                        "馬番": st.column_config.NumberColumn("馬番"),
                        "予想印(勝率)": st.column_config.TextColumn("予想印(勝率)"),
                        "予想印(期待値)": st.column_config.TextColumn("予想印(期待値)"),
                        "斤量": st.column_config.TextColumn("斤量"),
                        "オッズ": st.column_config.NumberColumn("オッズ", format="%.2f"),
                        "AI予測勝率(%)": st.column_config.NumberColumn("AI予測勝率(%)", format="%.2f"),
                        "期待値(単勝)": st.column_config.NumberColumn("期待値(単勝)", format="%.2f"),
                    }
                    
                    st.dataframe(
                        styled_df, 
                        use_container_width=False,  
                        column_config=col_config
                    )
                    
                    st.info("**解説:**\n\n・**AI予測勝率**: AIが算出した各馬の勝つ確率です。\n・**期待値(単勝)**: この数値が「1.0」を超えている馬の単勝馬券を買い続ければ、理論上はプラス収支になります。")

                    # 買い目の提案（アドバイス）
                    top_prob = df_result.sort_values("AI予測勝率(%)", ascending=False)["馬番"].tolist()[:5]
                    top_ev = df_result.sort_values("期待値(単勝)", ascending=False)["馬番"].tolist()[:5]
                    
                    if len(top_prob) >= 5 and len(top_ev) >= 5:
                        st.subheader("💡 AIからのおすすめ馬券の買い方")
                        st.markdown(f"""
                        **【堅実に当てたい】 勝率重視の馬連・ワイド 流し**
                        勝率の本命◎（**{top_prob[0]}番**）を軸にして、勝率〇〜☆（**{top_prob[1]}, {top_prob[2]}, {top_prob[3]}, {top_prob[4]}番**）への4点

                        **【高配当を狙う】 期待値（妙味）重視の3連複 フォーメーション**
                        1頭目：期待値の本命◎（**{top_ev[0]}番**）
                        2頭目：期待値の〇, ▲（**{top_ev[1]}, {top_ev[2]}番**）
                        3頭目：期待値の〇, ▲, △, ☆（**{top_ev[1]}, {top_ev[2]}, {top_ev[3]}, {top_ev[4]}番**）
                        （計5点）
                        
                        *※上記はAIの数値を元にした買い目の一例です。馬券の購入は自己負担のない範囲でお楽しみください！*
                        """)
                    
            except Exception as e:
                st.error(f"エラーが発生しました: {e}")
