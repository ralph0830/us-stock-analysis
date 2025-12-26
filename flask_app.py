#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Stock Market Flask API
미국 주식 시장 분석 웹 서버

Usage:
    python flask_app.py
    (Development server runs on http://localhost:5001)
"""

import os
import json
from pathlib import Path
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import pandas as pd
import yfinance as yf
from common import setup_logger, to_path

logger = setup_logger(__name__)

# Flask 앱 생성
app = Flask(__name__, static_folder='templates')
CORS(app)  # 모든 경로에서 CORS 허용

# 데이터 디렉토리
DATA_DIR = to_path('.')


def load_json_file(filename, default=None):
    """JSON 파일 로드 헬퍼 함수"""
    file_path = DATA_DIR / filename
    if file_path.exists():
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"파일 로드 실패 ({filename}): {e}")
            return default
    return default


def load_csv_file(filename):
    """CSV 파일 로드 헬퍼 함수"""
    file_path = DATA_DIR / filename
    if file_path.exists():
        try:
            df = pd.read_csv(file_path)
            return df
        except Exception as e:
            logger.error(f"파일 로드 실패 ({filename}): {e}")
            return pd.DataFrame()
    return pd.DataFrame()


# ============================================================================
# API 엔드포인트
# ============================================================================

@app.route('/')
def index():
    """메인 페이지 (Frontend UI)"""
    return send_from_directory('templates', 'index.html')


@app.route('/api/us/smart-money', methods=['GET'])
def get_smart_money():
    """Smart Money Top Picks

    Query Parameters:
        - top: 상위 N개 (기본값: 20)
        - lang: 언어 ('ko', 'en', 기본값: 'ko')
    """
    try:
        top_n = request.args.get('top', 20, type=int)
        lang = request.args.get('lang', 'ko')

        # 스크리닝 결과 로드
        picks_df = load_csv_file('smart_money_picks_v2.csv')

        if picks_df.empty:
            return jsonify({'error': '스크리닝 결과 없음'}), 404

        # Top N 선택
        top_picks = picks_df.head(top_n)

        # 종목별 추가 정보
        picks_list = []
        for _, row in top_picks.iterrows():
            ticker = row['ticker']

            # AI 요약에서 추가 정보 가져오기
            summaries = load_json_file('ai_summaries.json', {})
            summary_data = summaries.get('summaries', {}).get(ticker, {})

            pick_data = {
                'ticker': ticker,
                'name': summary_data.get('name', ticker),
                'sector': summary_data.get('sector', 'N/A'),
                'composite_score': float(row['composite_score']),
                'grade': row['grade'],
                'current_price': float(row['current_price']),
                'volume_score': float(row['volume_score']),
                'institutional_score': float(row['institutional_score']),
                'technical_score': float(row['technical_score']),
                'fundamental_score': float(row['fundamental_score']),
                'analyst_score': float(row['analyst_score']),
                'relative_strength_score': float(row['relative_strength_score'])
            }

            picks_list.append(pick_data)

        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'total': len(picks_list),
            'picks': picks_list
        })

    except Exception as e:
        logger.error(f"Smart Money 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/macro-analysis', methods=['GET'])
def get_macro_analysis():
    """매크로 경제 분석

    Query Parameters:
        - lang: 언어 ('ko', 'en', 기본값: 'ko')
    """
    try:
        lang = request.args.get('lang', 'ko')

        # 언어별 파일 로드
        if lang == 'en':
            macro_data = load_json_file('macro_analysis_en.json')
        else:
            macro_data = load_json_file('macro_analysis.json')

        if not macro_data:
            return jsonify({'error': '매크로 분석 데이터 없음'}), 404

        return jsonify({
            'timestamp': macro_data.get('timestamp'),
            'analysis': macro_data.get('ai_analysis', ''),
            'indicators': macro_data.get('indicators', {})
        })

    except Exception as e:
        logger.error(f"매크로 분석 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/stock-chart/<ticker>', methods=['GET'])
def get_stock_chart(ticker):
    """주가 차트 데이터

    Path Parameters:
        - ticker: 티커 심볼

    Query Parameters:
        - period: 기간 ('1mo', '3mo', '6mo', '1y', '2y', '5y', 기본값: '3mo')
    """
    try:
        period = request.args.get('period', '3mo')

        # yfinance로 데이터 가져오기
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)

        if hist.empty:
            return jsonify({'error': f'{ticker} 데이터 없음'}), 404

        # OHLCV 데이터 포맷팅
        chart_data = []
        for date, row in hist.iterrows():
            chart_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'open': round(float(row['Open']), 2),
                'high': round(float(row['High']), 2),
                'low': round(float(row['Low']), 2),
                'close': round(float(row['Close']), 2),
                'volume': int(row['Volume'])
            })

        return jsonify({
            'ticker': ticker.upper(),
            'period': period,
            'data': chart_data
        })

    except Exception as e:
        logger.error(f"주가 차트 엔드포인트 오류 ({ticker}): {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/technical-indicators/<ticker>', methods=['GET'])
def get_technical_indicators(ticker):
    """기술적 지표

    Path Parameters:
        - ticker: 티커 심볼

    Query Parameters:
        - period: 기간 (기본값: '3mo')
    """
    try:
        period = request.args.get('period', '3mo')

        # 가격 데이터 로드
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)

        if hist.empty or len(hist) < 20:
            return jsonify({'error': f'{ticker} 데이터 부족'}), 404

        closes = hist['Close']

        # RSI 계산
        delta = closes.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss.replace(0, 0.0001)
        rsi = 100 - (100 / (1 + rs))
        current_rsi = float(rsi.iloc[-1])

        # MACD 계산
        ema12 = closes.ewm(span=12, adjust=False).mean()
        ema26 = closes.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal

        # 볼린저 밴드
        sma20 = closes.rolling(window=20).mean()
        std20 = closes.rolling(window=20).std()
        upper_band = sma20 + (std20 * 2)
        lower_band = sma20 - (std20 * 2)

        # 지지/저항 (최근 20일 기준)
        recent_high = float(closes.tail(20).max())
        recent_low = float(closes.tail(20).min())

        return jsonify({
            'ticker': ticker.upper(),
            'indicators': {
                'rsi': {
                    'value': round(current_rsi, 2),
                    'signal': '과매수' if current_rsi > 70 else '과매도' if current_rsi < 30 else '중립'
                },
                'macd': {
                    'value': round(float(macd.iloc[-1]), 2),
                    'signal': round(float(signal.iloc[-1]), 2),
                    'histogram': round(float(histogram.iloc[-1]), 2)
                },
                'bollinger_bands': {
                    'upper': round(float(upper_band.iloc[-1]), 2),
                    'middle': round(float(sma20.iloc[-1]), 2),
                    'lower': round(float(lower_band.iloc[-1]), 2)
                },
                'support_resistance': {
                    'support': round(recent_low, 2),
                    'resistance': round(recent_high, 2)
                }
            }
        })

    except Exception as e:
        logger.error(f"기술적 지표 엔드포인트 오류 ({ticker}): {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/sector-heatmap', methods=['GET'])
def get_sector_heatmap():
    """섹터 히트맵 데이터"""
    try:
        heatmap_data = load_json_file('sector_heatmap.json')

        if not heatmap_data:
            return jsonify({'error': '섹터 히트맵 데이터 없음'}), 404

        return jsonify({
            'timestamp': heatmap_data.get('timestamp'),
            'period': heatmap_data.get('period'),
            'sectors': heatmap_data.get('sectors', [])
        })

    except Exception as e:
        logger.error(f"섹터 히트맵 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/final-report', methods=['GET'])
def get_final_report():
    """최종 투자 리포트

    Query Parameters:
        - lang: 언어 ('ko', 'en', 기본값: 'ko')
    """
    try:
        lang = request.args.get('lang', 'ko')

        # 언어별 파일 로드
        if lang == 'en':
            report_data = load_json_file('final_report_en.json')
        else:
            report_data = load_json_file('final_report.json')

        if not report_data:
            return jsonify({'error': '최종 리포트 데이터 없음'}), 404

        return jsonify({
            'timestamp': report_data.get('timestamp'),
            'report': report_data.get('final_report', ''),
            'top_picks': report_data.get('top_picks', [])
        })

    except Exception as e:
        logger.error(f"최종 리포트 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/economic-calendar', methods=['GET'])
def get_economic_calendar():
    """경제 캘린더"""
    try:
        calendar_data = load_json_file('weekly_calendar.json')

        if not calendar_data:
            return jsonify({'error': '경제 캘린더 데이터 없음'}), 404

        return jsonify({
            'timestamp': calendar_data.get('timestamp'),
            'total_events': calendar_data.get('total_events', 0),
            'events': calendar_data.get('events', []),
            'impact_analysis_ko': calendar_data.get('impact_analysis_ko', ''),
            'impact_analysis_en': calendar_data.get('impact_analysis_en', '')
        })

    except Exception as e:
        logger.error(f"경제 캘린더 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/options-flow', methods=['GET'])
def get_options_flow():
    """옵션 플로우 데이터"""
    try:
        options_data = load_json_file('options_flow.json')

        if not options_data:
            return jsonify({'error': '옵션 플로우 데이터 없음'}), 404

        return jsonify({
            'timestamp': options_data.get('timestamp'),
            'options_flow': options_data.get('options_flow', [])
        })

    except Exception as e:
        logger.error(f"옵션 플로우 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/insider-trades', methods=['GET'])
def get_insider_trades():
    """내부자 거래 데이터"""
    try:
        insider_data = load_json_file('insider_moves.json')

        if not insider_data:
            return jsonify({'error': '내부자 거래 데이터 없음'}), 404

        return jsonify({
            'timestamp': insider_data.get('timestamp'),
            'insider_moves': insider_data.get('insider_moves', [])
        })

    except Exception as e:
        logger.error(f"내부자 거래 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/portfolio-risk', methods=['GET'])
def get_portfolio_risk():
    """포트폴리오 리스크 데이터"""
    try:
        risk_data = load_json_file('portfolio_risk.json')

        if not risk_data:
            return jsonify({'error': '포트폴리오 리스크 데이터 없음'}), 404

        return jsonify({
            'timestamp': risk_data.get('timestamp'),
            'tickers': risk_data.get('tickers', []),
            'portfolio_volatility': risk_data.get('portfolio_volatility', 0),
            'avg_correlation': risk_data.get('avg_correlation', 0),
            'correlation_matrix': risk_data.get('correlation_matrix', {})
        })

    except Exception as e:
        logger.error(f"포트폴리오 리스크 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/realtime-prices', methods=['POST'])
def get_realtime_prices():
    """실시간 가격 업데이트 (배치 요청)

    Request Body:
        {
            "tickers": ["AAPL", "MSFT", "GOOGL", ...]
        }
    """
    try:
        data = request.get_json()

        if not data or 'tickers' not in data:
            return jsonify({'error': 'tickers 파라미터 필요'}), 400

        tickers = data['tickers']
        prices = {}

        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                price = info.get('currentPrice') or info.get('regularMarketPrice')

                if price:
                    prices[ticker] = {
                        'price': round(price, 2),
                        'change': round(info.get('regularMarketChange', 0), 2),
                        'change_percent': round(info.get('regularMarketChangePercent', 0), 2)
                    }
            except Exception as e:
                logger.warning(f"{ticker} 가격 조회 실패: {e}")
                prices[ticker] = {'error': str(e)}

        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'prices': prices
        })

    except Exception as e:
        logger.error(f"실시간 가격 엔드포인트 오류: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# 에러 핸들러
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """404 에러 핸들러"""
    return jsonify({'error': '엔드포인트를 찾을 수 없습니다'}), 404


@app.errorhandler(500)
def internal_error(error):
    """500 에러 핸들러"""
    return jsonify({'error': '서버 내부 오류'}), 500


# ============================================================================
# 메인 실행
# ============================================================================

if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("🚀 US Stock Market Flask API 시작")
    logger.info("=" * 60)

    # 개발 서버 실행
    app.run(
        host='0.0.0.0',
        port=5001,
        debug=False,  # Threading mode에서는 debug=True 사용 불가
        threaded=True
    )
