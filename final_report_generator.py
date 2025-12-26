#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Final Report Generator
최종 투자 리포트 생성 (Top 10 추천)

Usage:
    python final_report_generator.py
"""

import os
import json
from pathlib import Path
from datetime import datetime
import pandas as pd
from common import setup_logger, to_path, print_banner
import google.generativeai as genai

logger = setup_logger(__name__)


class FinalReportGenerator:
    """최종 리포트 생성 클래스"""

    def __init__(self, data_dir='.'):
        """초기화"""
        script_dir = Path(__file__).parent
        if isinstance(data_dir, str) and not Path(data_dir).is_absolute():
            self.data_dir = script_dir if data_dir == '.' else script_dir / data_dir
        else:
            self.data_dir = Path(data_dir)

        self.picks_file = self.data_dir / 'smart_money_picks_v2.csv'
        self.macro_file_ko = self.data_dir / 'macro_analysis.json'
        self.macro_file_en = self.data_dir / 'macro_analysis_en.json'
        self.summaries_file = self.data_dir / 'ai_summaries.json'
        self.output_file_ko = self.data_dir / 'final_report.json'
        self.output_file_en = self.data_dir / 'final_report_en.json'

        # Gemini API 초기화
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def load_data(self):
        """모든 데이터 로드"""
        logger.info("📂 데이터 로드 중...")

        # 1. Top picks
        picks_df = pd.read_csv(self.picks_file)
        top_10 = picks_df.head(10)
        logger.info(f"   Top 10 종목: {len(top_10)}개")

        # 2. Macro analysis (KO)
        with open(self.macro_file_ko, 'r', encoding='utf-8') as f:
            macro_ko = json.load(f)

        # 3. Macro analysis (EN)
        with open(self.macro_file_en, 'r', encoding='utf-8') as f:
            macro_en = json.load(f)

        logger.info(f"   매크로 분석 완료")

        # 4. AI summaries
        with open(self.summaries_file, 'r', encoding='utf-8') as f:
            summaries = json.load(f)

        logger.info(f"   종목 요약: {len(summaries['summaries'])}개")

        return top_10, macro_ko, macro_en, summaries

    def generate_final_report(self, top_picks, macro_data, summaries, lang='ko'):
        """
        최종 리포트 생성

        Args:
            top_picks (pd.DataFrame): 상위 10 종목
            macro_data (dict): 매크로 분석 데이터
            summaries (dict): 종목별 요약
            lang (str): 언어 ('ko' 또는 'en')

        Returns:
            str: 최종 리포트
        """
        try:
            # 매크로 분석 요약
            macro_text = macro_data.get('ai_analysis', '')

            # 종목 요약
            picks_summary = []
            for idx, row in top_picks.iterrows():
                ticker = row['ticker']
                if ticker in summaries['summaries']:
                    summary = summaries['summaries'][ticker]
                    if lang == 'ko':
                        picks_summary.append(f"""
### {idx + 1}. {ticker} ({summary['name']}) - {row['grade']} (점수: {row['composite_score']})
- **현재가**: ${row['current_price']}
- **평가**: {summary['summary_ko'][:500]}...
""")
                    else:
                        picks_summary.append(f"""
### {idx + 1}. {ticker} ({summary['name']}) - {row['grade']} (Score: {row['composite_score']})
- **Current Price**: ${row['current_price']}
- **Assessment**: {summary['summary_en'][:500]}...
""")

            picks_text = "\n".join(picks_summary)

            if lang == 'ko':
                prompt = f"""당신은 수석 투자 전략가입니다. 다음 데이터를 종합하여 포트폴리오 관점에서 최종 투자 리포트를 작성해주세요.

## 매크로 경제 분석
{macro_text[:2000]}

## Top 10 추천 종목 요약
{picks_text[:4000]}

## 리포트 요구사항
1. **시장 전망**: 매크로 분석을 바탕으로 전반적인 미국 주식 시장 전망 (2-3문단)
2. **Top 3 추천**: 가장 매력적인 3개 종목 선정 및 구체적인 매수 근거 (각 3-4문단)
3. **섹터 전망**: 추천 종목들의 섹터별 배분과 전략 (1-2문단)
4. **리스크 관리**: 포트폴리오 리스크를 관리하기 위한 전략 (헷지, 분산 등) (2-3문단)
5. **종합 결론**: 현재 시장에서의 투자 전략 요약 (2-3문단)

## 출력 형식
전문적인 투자 보고서 형식으로 작성하고, 마지막에 **[종합 투자 의견: 공격적/중립/방어적]** 형식으로 표시해주세요.
"""
            else:
                prompt = f"""You are a Chief Investment Strategist. Please create a comprehensive final investment report from a portfolio perspective based on the following data.

## Macro Economic Analysis
{macro_text[:2000]}

## Top 10 Recommended Stocks Summary
{picks_text[:4000]}

## Report Requirements
1. **Market Outlook**: Overall US stock market outlook based on macro analysis (2-3 paragraphs)
2. **Top 3 Picks**: Select the 3 most attractive stocks with specific buying rationales (3-4 paragraphs each)
3. **Sector Outlook**: Sector allocation and strategy for recommended stocks (1-2 paragraphs)
4. **Risk Management**: Portfolio risk management strategies (hedging, diversification, etc.) (2-3 paragraphs)
5. **Conclusion**: Summary of investment strategy for current market (2-3 paragraphs)

## Output Format
Write in a professional investment report format, and conclude with **[Overall Investment Strategy: Aggressive/Neutral/Defensive]** format.
"""

            logger.info(f"🤖 최종 리포트 생성 중 ({lang.upper()})...")

            # API 호출
            response = self.model.generate_content(prompt)
            report = response.text

            if report and len(report) > 500:
                logger.info(f"   ✅ 리포트 완료 ({len(report)} 자)")
                return report
            else:
                logger.warning("   ⚠️ 응답이 너무 짧음")
                if lang == 'ko':
                    return "리포트 생성 실패"
                else:
                    return "Report generation failed"

        except Exception as e:
            logger.error(f"   ❌ 리포트 생성 오류: {e}")
            if lang == 'ko':
                return "리포트 생성 중 오류 발생"
            else:
                return "Error generating report"

    def run(self):
        """최종 리포트 생성 실행"""
        print_banner("📑 최종 투자 리포트 생성")

        try:
            # 1. 데이터 로드
            top_picks, macro_ko, macro_en, summaries = self.load_data()

            # 2. Top picks 데이터프레임 → 리스트 변환
            top_picks_list = []
            for idx, row in top_picks.iterrows():
                ticker = row['ticker']
                summary_data = summaries['summaries'].get(ticker, {})

                pick_info = {
                    'ticker': ticker,
                    'name': summary_data.get('name', ticker),
                    'sector': summary_data.get('sector', 'N/A'),
                    'composite_score': float(row['composite_score']),
                    'grade': row['grade'],
                    'current_price': float(row['current_price']),
                    'summary_ko': summary_data.get('summary_ko', '')[:1000],  # 앞부분 1000자만
                    'summary_en': summary_data.get('summary_en', '')[:1000]
                }
                top_picks_list.append(pick_info)

            # 3. 한국어 리포트 생성
            logger.info("\n📝 한국어 리포트 생성 중...")
            report_ko = self.generate_final_report(top_picks, macro_ko, summaries, lang='ko')

            # 4. 영어 리포트 생성
            logger.info("\n📝 영어 리포트 생성 중...")
            import time
            time.sleep(1)
            report_en = self.generate_final_report(top_picks, macro_en, summaries, lang='en')

            # 5. 결과 저장 (한국어)
            output_ko = {
                'timestamp': datetime.now().isoformat(),
                'top_picks': top_picks_list,
                'final_report': report_ko
            }

            with open(self.output_file_ko, 'w', encoding='utf-8') as f:
                json.dump(output_ko, f, indent=2, ensure_ascii=False)

            logger.info(f"\n💾 한국어 리포트 저장: {self.output_file_ko}")

            # 6. 결과 저장 (영어)
            output_en = {
                'timestamp': datetime.now().isoformat(),
                'top_picks': top_picks_list,
                'final_report': report_en
            }

            with open(self.output_file_en, 'w', encoding='utf-8') as f:
                json.dump(output_en, f, indent=2, ensure_ascii=False)

            logger.info(f"💾 영어 리포트 저장: {self.output_file_en}")

            # 7. 요약 출력
            logger.info("\n" + "=" * 60)
            logger.info("📊 최종 리포트 요약")
            logger.info("=" * 60)
            logger.info(f"\n{report_ko[:1000]}...")
            logger.info("\n" + "=" * 60)
            logger.info("✅ 최종 리포트 완료")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"❌ 최종 리포트 생성 실패: {e}")


def main():
    """메인 함수"""
    generator = FinalReportGenerator()
    generator.run()


if __name__ == '__main__':
    main()
