# 머니플랜랩 (MoneyPlan Lab)

파킹통장·CMA 일복리, 정기예금·적금 만기, 배당소득세·금융소득종합과세, 예적금 풍차돌리기, 예금자보호 한도 분산을 계산하는 정적 웹사이트입니다. 2026년 12월 기준 금리·세법을 반영했습니다.

- 기준 URL: `https://asas907595-jpg.github.io/savings-dividend-kit`
- 애드센스: `ca-pub-2724184968728867`
- 문의: asas907595@gmail.com

## 구성

```
.
├── index.html                     허브 + 파킹통장 빠른 이자 위젯
├── calculators/
│   ├── index.html                 계산기 목록
│   ├── parking-cma.html           파킹통장·CMA 일복리
│   ├── deposit-savings.html       정기예금·정기적금 만기 (15.4/9.5/0% 비교)
│   ├── dividend-tax.html          배당소득세·금융소득종합과세
│   ├── savings-ladder.html        예적금 풍차돌리기
│   └── protection-split.html      예금자보호 한도 분산
├── guides/
│   ├── index.html
│   ├── parking-cma-mmf.html       파킹통장 vs CMA vs MMF
│   ├── tax-free-isa.html          비과세종합저축·ISA
│   ├── financial-income-2000.html 금융소득 2,000만 원·건보료
│   ├── us-dividend-tax.html       미국 배당 ETF·환율
│   ├── deposit-protection.html    예금자보호 1억 원
│   └── dividend-pipeline.html     월 50만·100만 원 배당
├── css/style.css                  디자인 시스템 (에메랄드 + 골드 + 딥 차콜)
├── js/
│   ├── core-calc.js               순수 계산 로직 (DOM 비의존)
│   ├── common.js                  공통 UI 유틸
│   └── ui-*.js                    페이지별 바인딩
├── scripts/
│   ├── test_calculators.py        계산 로직 단위 테스트 (dukpy)
│   ├── test_ui.py                 페이지 UI 스모크 테스트 (DOM 스텁)
│   └── verify_site.py             구조·링크·애드센스·본문 길이 검증
├── about.html privacy.html terms.html contact.html 404.html
├── ads.txt robots.txt sitemap.xml .nojekyll
```

## 테스트

```bash
python3 scripts/test_calculators.py   # 69개 수식 검증
python3 scripts/test_ui.py            # 26개 UI 바인딩·재계산 검증
python3 scripts/verify_site.py        # 구조·링크·메타 검증 (700+ 항목)
```

`test_*.py` 는 `dukpy`(Duktape JS 엔진)로 브라우저와 동일한 `js/core-calc.js` 를 실행합니다. Node.js가 필요 없습니다.

## 배포

GitHub Pages의 프로젝트 페이지(`/savings-dividend-kit/`)를 기준으로 모든 내부 링크를 상대경로(`./`, `../`)로 작성했습니다. 커스텀 도메인 루트(`/`)로 옮겨도 링크가 그대로 동작합니다. 저장소 루트에 이 폴더의 내용을 올리고 Pages를 `main` 브랜치 루트로 설정하면 됩니다.

## 계산 기준

- 이자: 1년 365일, 일복리는 `원금 × ((1 + 연금리/365)^일수 − 1)`
- 적금: 월초 납입, 단리 또는 월복리
- 세율: 일반 15.4%(소득세 14% + 지방소득세 1.4%), 세금우대 9.5%, 비과세 0%
- 종합과세: 금융소득 2,000만 원 초과 시 기본세율 6~45% + 지방소득세 10%, 비교과세 반영
- 예금자보호: 2025.9.1부터 1인당 1억 원
- 미국 배당: 원천징수 15%(W-8BEN) + 한국 추가 0.4%, 실효 15.4%

## 고지

모든 계산 결과는 참고용 추정치이며 금융상품 가입·투자 권유가 아닙니다. 금리·세율·제도는 변경될 수 있으므로 가입·신고 전 금융회사 공시와 국세청 안내를 확인하세요.
