# 💊 PillMate
> **AI 기반 약물 상호작용 분석 및 복용 관리 서비스**

PillMate는 사용자가 촬영한 약 봉투나 처방전 이미지를 분석하여 약물 간의 위험도를 판별하고 관리하는 헬스케어 솔루션입니다. 본 프로젝트는 확장성과 독립적인 배포를 위해 **MSA(Microservices Architecture)** 구조로 설계되었습니다.

---

## 🏗 Project Architecture

```text
PILLMATE/
├── 🧠 backend-ai/               # AI 및 분석 마이크로서비스
│   ├── main_logic.py            # AI 서비스 엔트리 포인트
│   ├── services/                # 핵심 비즈니스 로직
│   │   ├── OCRtest.py           # 이미지 텍스트 추출 (OCR)
│   │   ├── get_item_seq.py      # 약물 고유 코드 식별
│   │   ├── interaction_engine.py # 병용금기 판별 알고리즘 (1:1 약물 비교)
│   │   ├── check_interaction.py  # DUR 데이터 조회·전처리 로직
│   │   ├── DRUGtest.py          # 약물 데이터 매칭
│   │   └── DURtest.py           # DUR 금기 정보 조회
│   ├── test_samples/            # 테스트용 이미지 리소스
│   └── requirements.txt         # AI 서비스 의존성 파일
│
├── 🗄️ backend-core/              # 데이터 및 API 마이크로서비스
│   └── app/
│       ├── database.py          # AWS RDS 연결 및 세션 관리
│       ├── db_test.py           # DB 연동 테스트 스크립트
│       ├── api/                 # RESTful API 엔드포인트
│       └── models/                # DB 테이블 스키마 (ORM)
│
├── 🎨 frontend/                 # Flutter/Stitch 기반 앱 소스
├── 🏗️ infra/                    # IaC (Terraform) 및 인프라 설정
└── README.md



