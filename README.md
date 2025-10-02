# 📚 AI 책 요약 및 질의응답 챗봇

AWS Bedrock Claude 4.0/4.5를 활용한 PDF 책 요약 및 실시간 질의응답 서비스입니다.

## 🎯 주요 기능

### 1. PDF 책 요약
- PDF 파일 업로드 및 텍스트 자동 추출
- AI 기반 상세/간단 요약 생성
- 대용량 책 처리를 위한 청크 분할 및 통합 요약
- 토큰 사용량 및 비용 실시간 계산

### 2. 실시간 질의응답 챗봇
- 업로드된 책 내용 기반 질문 답변
- 채팅 히스토리 관리
- 컨텍스트 기반 정확한 답변 제공

### 3. AWS 통합 서비스
- S3 자동 업로드 및 저장
- 다중 AWS 프로필 지원
- 실시간 계정 정보 표시

## 🏗️ 아키텍처 다이어그램

```mermaid
graph TB
    subgraph "사용자 인터페이스"
        A[Streamlit 웹 앱]
        B[PDF 업로드]
        C[요약 결과 표시]
        D[질의응답 챗봇]
    end
    
    subgraph "애플리케이션 레이어"
        E[BookSummaryChatbot]
        F[PDF 텍스트 추출]
        G[텍스트 청킹]
        H[요약 생성]
        I[질의응답 처리]
    end
    
    subgraph "AWS 서비스 (us-east-1)"
        J[Bedrock Runtime]
        K[Claude 4.0/4.5]
        L[S3 버킷]
        M[STS 인증]
    end
    
    subgraph "데이터 플로우"
        N[PDF 파일]
        O[추출된 텍스트]
        P[청크 분할]
        Q[요약 결과]
        R[질문/답변]
    end
    
    A --> B
    A --> C
    A --> D
    B --> E
    E --> F
    F --> G
    G --> H
    H --> I
    E --> J
    J --> K
    E --> L
    E --> M
    
    N --> O
    O --> P
    P --> Q
    Q --> R
    
    style A fill:#e1f5fe
    style J fill:#fff3e0
    style K fill:#fff3e0
    style L fill:#f3e5f5
```

## 🔧 기술 스택

- **Frontend**: Streamlit
- **AI Model**: AWS Bedrock Claude 4.0/4.5
- **Storage**: Amazon S3
- **Authentication**: AWS STS
- **PDF Processing**: PyPDF2
- **Language**: Python 3.8+

## 📦 설치 및 설정

### 1. 필요한 패키지 설치
```bash
pip install streamlit boto3 PyPDF2
```

### 2. AWS 자격 증명 설정
```bash
# AWS CLI 설치 후
aws configure

# 또는 프로필별 설정
aws configure --profile your-profile-name
```

### 3. S3 버킷 생성 (선택사항)
```bash
aws s3 mb s3://your-book-summary-bucket --region us-east-1
```

### 4. 코드에서 S3 버킷명 수정
`book_summary_chatbot.py` 파일에서:
```python
self.bucket_name = "your-book-summary-bucket"  # 실제 버킷명으로 변경
```

## 🚀 실행 방법

```bash
streamlit run book_summary_chatbot.py
```

브라우저에서 `http://localhost:8501` 접속

## 📋 사용 방법

### 1. 기본 설정
1. 사이드바에서 AWS 프로필 선택
2. Claude 모델 선택 (4.0 또는 4.5)
3. 요약 타입 선택 (상세/간단)

### 2. 책 요약 생성
1. PDF 파일 업로드
2. "📝 요약 생성" 버튼 클릭
3. 왼쪽 패널에서 요약 결과 확인

### 3. 질의응답 사용
1. 오른쪽 패널의 텍스트 입력창에 질문 입력
2. "질문하기" 버튼 클릭
3. AI 답변 확인
4. 채팅 히스토리에서 이전 대화 확인

## 💡 사용 예시

### 요약 생성 예시
```
입력: "마케팅 전략" 관련 PDF 업로드
출력: 
- 상세 요약: 각 챕터별 핵심 내용과 전략 분석
- 간단 요약: 3-5문장으로 핵심 포인트 정리
- 토큰 사용량: 입력 15,000 / 출력 2,500
- 예상 비용: $0.0825
```

### 질의응답 예시
```
Q: 이 책에서 가장 중요한 마케팅 전략은 무엇인가요?
A: 책에서 강조하는 가장 중요한 마케팅 전략은 고객 중심의 개인화된 접근법입니다. 
   특히 3장에서 언급된 데이터 기반 타겟팅과 4장의 옴니채널 전략이 핵심입니다...

Q: 디지털 마케팅과 전통 마케팅의 차이점은?
A: 책 2장에 따르면, 디지털 마케팅은 실시간 데이터 분석과 즉각적인 피드백이 
   가능한 반면, 전통 마케팅은 브랜드 인지도 구축에 더 효과적이라고 설명합니다...
```

## 🔄 데이터 플로우

### 요약 생성 플로우
1. **PDF 업로드** → PyPDF2로 텍스트 추출
2. **텍스트 청킹** → 모델 토큰 한계에 맞춰 분할
3. **개별 요약** → 각 청크별 요약 생성
4. **통합 요약** → 전체 요약으로 재구성
5. **S3 저장** → 원본 텍스트 백업
6. **결과 표시** → 요약 + 비용 정보

### 질의응답 플로우
1. **질문 입력** → 사용자 질문 수신
2. **컨텍스트 준비** → 책 텍스트 + 질문 결합
3. **AI 처리** → Claude 모델로 답변 생성
4. **답변 표시** → 실시간 답변 출력
5. **히스토리 저장** → 세션 내 대화 기록

## ⚙️ 구성 요소

### 클래스 구조
```python
class BookSummaryChatbot:
    - __init__(): AWS 클라이언트 초기화
    - extract_text_from_pdf(): PDF 텍스트 추출
    - chunk_text(): 텍스트 청킹
    - summarize_book(): 책 요약 생성
    - chat_about_book(): 질의응답 처리
    - upload_to_s3(): S3 업로드
    - calculate_cost(): 비용 계산
```

### 모델 설정
```python
models = {
    "claude-4.0": {
        "id": "us.anthropic.claude-sonnet-4-20250514-v1:0",
        "input_cost": 0.003,   # $0.003/1K tokens
        "output_cost": 0.015,  # $0.015/1K tokens
    },
    "claude-4.5": {
        "id": "us.anthropic.claude-sonnet-4-5-20250929-v1:0", 
        "input_cost": 0.0008,  # $0.0008/1K tokens
        "output_cost": 0.004,  # $0.004/1K tokens
    }
}
```

## 📁 파일 구조

```
book_summary/
├── book_summary_chatbot.py    # 메인 애플리케이션
├── requirements.txt           # 패키지 의존성
├── README.md                 # 프로젝트 문서
└── run.sh                    # 실행 스크립트
```

## 🔒 보안 및 권한

### 필요한 IAM 권한
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "s3:PutObject",
                "s3:GetObject",
                "sts:GetCallerIdentity"
            ],
            "Resource": "*"
        }
    ]
}
```

## 💰 비용 최적화

### 모델별 비용 비교
- **Claude 4.0**: 높은 정확도, 상대적으로 비쌈
- **Claude 4.5**: 빠른 처리, 저렴한 비용

### 비용 절약 팁
1. 간단 요약 사용으로 토큰 절약
2. 청크 크기 최적화
3. 불필요한 질문 최소화
4. 세션 관리로 중복 처리 방지

## 🚨 주의사항

- AWS Bedrock 서비스 사용 시 비용 발생
- 대용량 PDF 처리 시 시간 소요
- 네트워크 연결 필수
- us-east-1 리전에서만 동작

## 🔧 문제 해결

### 일반적인 오류
1. **AWS 인증 오류**: `aws configure` 재설정
2. **모델 접근 오류**: Bedrock 모델 액세스 권한 확인
3. **S3 업로드 실패**: 버킷 권한 및 존재 여부 확인
4. **PDF 읽기 오류**: 파일 형식 및 암호화 상태 확인

### 성능 최적화
- 청크 크기 조정으로 처리 속도 개선
- 모델 선택으로 비용/성능 균형 조절
- 세션 상태 관리로 메모리 사용량 최적화

## 📈 향후 개발 계획

- [ ] 다국어 지원
- [ ] 음성 질의응답
- [ ] 책갈피 및 하이라이트 기능
- [ ] 여러 책 동시 비교 분석
- [ ] 요약 내용 PDF 내보내기
- [ ] 사용자별 히스토리 관리

## 📞 지원

문제 발생 시:
1. AWS 콘솔에서 Bedrock 서비스 상태 확인
2. CloudWatch 로그 확인
3. IAM 권한 재검토
4. 네트워크 연결 상태 점검
