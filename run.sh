#!/bin/bash

echo "📚 AI 책 요약 및 질의응답 챗봇 시작"
echo "=================================="

# 가상환경 활성화 (선택사항)
# source venv/bin/activate

# 필요한 패키지 설치 확인
echo "패키지 의존성 확인 중..."
pip install -r requirements.txt

# Streamlit 앱 실행
echo "Streamlit 앱 실행 중..."
echo "브라우저에서 http://localhost:8501 접속하세요"
streamlit run book_summary_chatbot.py
