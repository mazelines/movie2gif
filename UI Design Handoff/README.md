# Handoff: movie2gif — "Soft Cut" GUI

## Overview
movie2gif는 MP4 영상을 웹 업로드용 GIF로 변환하는 **Windows 데스크톱 앱**입니다.
이 핸드오프는 단일 화면 GUI의 **"Soft Cut"** 비주얼 방향 하나를 다룹니다.
드래그앤드롭으로 불러온 영상의 미리보기·메타데이터를 보여주고, 프리셋/구간 트리밍/세부 옵션을 조절해
GIF로 변환하는 한 화면짜리 인터페이스입니다.

## About the Design Files
이 번들의 파일(`Soft Cut.html`, `SoftCut.jsx`)은 **HTML/React로 만든 디자인 레퍼런스**입니다 — 의도한 외형과
구성을 보여주는 시각 시안이며, 그대로 가져다 쓰는 프로덕션 코드가 아닙니다.
실제 구현은 **기존 코드베이스의 환경에서 이 디자인을 재현**하는 작업입니다.
현재 앱은 **Python + PySide6(Qt for Python)** 기반 데스크톱 앱이므로, 이 시안을 **Qt 위젯 + QSS(Qt Style Sheets)**로
재현하는 것이 목표입니다. (참고: 시안은 React/inline-style로 작성됐지만 이는 표현 수단일 뿐, 웹앱으로 만들라는 의미가 아닙니다.)

## Fidelity
**High-fidelity (hifi).** 색상·타이포·간격·라운드·그림자가 최종 의도에 가깝게 지정돼 있습니다.
아래 디자인 토큰과 컴포넌트 명세를 그대로 따라 픽셀에 가깝게 재현하면 됩니다.
단, 미리보기 썸네일 이미지·실제 GIF 미리보기는 **플레이스홀더**이며 실제 영상 프레임으로 대체해야 합니다.

## Screen: 변환 메인 화면 (단일 윈도우)

전체 컨테이너는 한 개의 앱 윈도우입니다.
- 너비: **720px** 고정 (Qt에서는 최소 너비로 두고 리사이즈 허용 권장)
- 배경: 페이퍼 `#F6F2EA`, 1px 헤어라인 테두리 `#E4DECF`, 라운드 16px
- 그림자: `0 24px 60px -24px rgba(42,38,34,0.4)` (앱 창 자체엔 OS 그림자가 있으므로 내부 패널 기준으로 참고)
- 본문 패딩: 상하 `18px / 16px`, 좌우 `20px`

세로 구성 순서(위 → 아래):
1. 타이틀바
2. 미리보기 + 파일 정보 패널 (가로 2분할)
3. 프리셋 (가로 4분할 카드)
4. 구간 트리밍 (필름스트립 + 핸들)
5. 세부 옵션 (너비 / FPS / 디더링, 가로 3분할)
6. 출력 경로 바
7. 변환 버튼 + 예상 용량 박스
8. 푸터(브랜딩)

### 1. 타이틀바
- 높이 46px, 배경 흰색 `#FFFFFF`, 하단 1px `#E4DECF`, 좌우 패딩 14px
- 좌측: 로고 뱃지 `m2g` (배경 라임 `#CDE86A`, 글자 `#2A2622`, weight 800, 12.5px, padding 4×9, radius 7) + 앱명 `movie → gif` (`#6E6857`, weight 700, 12.5px, letter-spacing 0.06em, 줄바꿈 금지)
- 우측: 창 버튼 `–` `□` `✕` (각 26×24, radius 6, 색 `#9C9582`; 닫기만 코랄 `#F47458`)

### 2. 미리보기 + 파일 패널
가로 flex, gap 14px, 하단 마진 22px.
- **미리보기 (flex:1, 높이 152px)**: 배경 `#322D28`, radius 12, overflow hidden, 내용 가운데 정렬
  - 대각 줄무늬 오버레이: `repeating-linear-gradient(45deg, rgba(255,255,255,0.025) 0 16px, transparent 16px 32px)`
  - 재생 버튼: 52×52 원형, 배경 라임 `#CDE86A`, ▶ 글리프 `#2A2622`(17px, 좌측 패딩 3), 그림자 `0 6px 18px rgba(0,0,0,0.35)`
  - 좌상단 태그 `Preview`: 배경 `rgba(246,242,234,0.92)`, 글자 `#2A2622`, weight 700, 10.5px, padding 3×9, radius 20
  - 우하단 시간 `0:05`: Space Mono, 배경 코랄 `#F47458`, 글자 흰색, weight 700, 11px, padding 2×8, radius 20
- **파일 패널 (너비 200px)**: 배경 흰색, 1px `#E4DECF`, radius 12, padding 13×15, 세로 gap 7
  - 라벨 `FILE`: 10px, weight 800, `#9C9582`, letter-spacing 0.12em
  - 파일명 `screen-recording.mp4`: 16.5px, weight 800, `#2A2622`, line-height 1.12, letter-spacing -0.02em (2줄)
  - 메타 행 3개(크기/길이/FPS): 각 행 위 1px `#E4DECF`, 좌측 키 11px weight 700 `#9C9582`, 우측 값 12.5px weight 700 `#2A2622` Space Mono
  - 값 예시: 크기 `1920×1080`, 길이 `5.00s`, FPS `30`

### 3. 프리셋 (4개 카드)
가로 flex, gap 8px, 하단 마진 22px. 섹션 라벨 `프리셋` (11px, weight 800, `#8A836F`, letter-spacing 0.1em, uppercase).
각 카드: flex:1, 배경 흰색, 1px `#E4DECF`, radius 11, padding 10×11, 세로 gap 4, 클릭 가능.
- 이름: 13px, weight 800, `#4A463C` (선택 시 `#2A2622`)
- 스펙: 10.5px, weight 600, `#9C9582`, Space Mono (줄바꿈 금지)
- 용량 배지: 9.5px, weight 700, 배경 `#F0ECE0`, 글자 `#8A836F`, padding 2×7, radius 20
- **선택 상태(presetOn)**: 테두리 `#7C8A2E`, 배경 `#FBFCEF`, 그림자 `0 6px 16px -8px rgba(124,138,46,0.5)`, 용량 배지는 배경 라임 `#CDE86A`·글자 `#7C8A2E`

프리셋 데이터(카드 표기 라벨 / 너비·fps / 예상용량):
| 카드 라벨 | 스펙 | 용량 |
|---|---|---|
| Small | 360 / 10 | 1–3MB |
| Standard (기본 선택) | 480 / 12 | 3–6MB |
| High-Q | 640 / 15 | 6–10MB |
| Original | 원본 / 15 | Large |

> 실제 변환 파라미터는 기존 `presets.py`의 `PRESETS` 정의를 그대로 사용하세요. 카드 라벨은 백엔드 프리셋과 아래처럼 1:1 매핑됩니다:
>
> | 카드 라벨 | `presets.py` name | width | fps | dither |
> |---|---|---|---|---|
> | Small | `Web Small` | 360 | 10 | `bayer:bayer_scale=5` |
> | Standard | `Web Standard` | 480 | 12 | `bayer:bayer_scale=5` |
> | High-Q | `Web High Quality` | 640 | 15 | `sierra2_4a` |
> | Original | `Original Size` | 0(원본) | 15 | `sierra2_4a` |
>
> 사용자가 옵션을 직접 바꾸면 `Custom`(presets.py의 `CUSTOM_LABEL`)으로 전환되는 기존 동작을 유지하세요.

### 4. 구간 트리밍
라벨 행: 좌측 `구간 트리밍`(섹션 라벨 스타일), 우측 값 `0.00 → 4.30s`(11.5px, weight 700, 코랄 `#F47458`, Space Mono).
트랙: position relative, 높이 50px, 1px `#E4DECF`, radius 11, 배경 흰색, padding 3.
- 프레임 16칸: flex:1, gap 2, radius 4, 배경 `linear-gradient(135deg,#4A463C,#6E6857)`; 선택 구간 밖(인덱스 0 및 14·15)은 opacity 0.32
- 선택 오버레이(trimSel): left 5%, width 77%, 1.5px 코랄 테두리, radius 7, 배경 `rgba(244,116,88,0.06)`
- 핸들 2개: 너비 9px, 배경 코랄 `#F47458`, radius 5, 그림자 `0 2px 8px rgba(244,116,88,0.5)`; 위치 left 5% / 82%
- **동작**: 핸들 드래그로 시작/종료 지점 조절 → 우측 값과 선택 오버레이가 실시간 갱신. 선택 길이 = 종료 − 시작.

### 5. 세부 옵션 (3개)
가로 flex, gap 10px, 하단 마진 18px. 각 필드 세로 gap 7.
- 라벨: 11px, weight 700, `#8A836F` (`너비 (px)`, `FPS`, `디더링`)
- 입력 박스: 높이 40px, 배경 흰색, 1px `#E4DECF`, radius 9
  - 너비·FPS: 좌우 `−`/`+` 스테퍼(각 34px폭, weight 700, 16px, `#9C9582`) + 가운데 값(13.5px, weight 700, `#2A2622`, Space Mono). 값 예시 480 / 12
  - 디더링: `space-between`, padding 0 12, 값 `bayer:5` + caret `▾`(`#9C9582`, 11px). 드롭다운 선택지는 `presets.py`의 `DITHER_OPTIONS`를 그대로 사용: `none`, `bayer:bayer_scale=1`, `bayer:bayer_scale=3`, `bayer:bayer_scale=5`, `floyd_steinberg`, `sierra2`, `sierra2_4a`. (카드의 `bayer:5`는 `bayer:bayer_scale=5`의 축약 표기)

### 6. 출력 경로 바
가로 flex, gap 10, 배경 `#F0ECE0`, 1px `#E4DECF`, radius 10, padding 10×13, 하단 마진 16.
- 태그 `출력`: 10.5px, weight 800, `#8A836F`, letter-spacing 0.06em
- 경로: 12px, weight 600, `#9C9582`, Space Mono, 말줄임(ellipsis); 확장자 `.gif`만 `#2A2622` 강조
- 우측 `변경` 버튼: 11px, weight 700, 라임 텍스트 `#7C8A2E` → 클릭 시 파일 저장 위치 선택 다이얼로그

### 7. 변환 버튼 + 예상 용량
가로 flex, gap 12, 하단 마진 16.
- **변환 버튼(flex:1, 높이 54px)**: 배경 코랄 `#F47458`, 글자 흰색, 16px, weight 800, radius 12, 그림자 `0 12px 28px -10px rgba(244,116,88,0.7)`. 내용 `GIF로 변환` + 화살표 `→`(19px). 줄바꿈 금지.
- **예상 용량 박스(너비 110px)**: 배경 흰색, 1px `#E4DECF`, radius 12, 세로 정렬. `예상`(10px, weight 700, `#9C9582`) + 값 `4.2MB`(17px, weight 800, `#2A2622`, Space Mono). 값은 선택한 프리셋·구간·옵션에 따라 추정 갱신.

### 8. 푸터
가로 가운데 정렬, gap 8, 상단 패딩 4.
- 점 `●`(라임 `#CDE86A`, 9px) + `made by`(10.5px, weight 600, `#B4AD99`) + `MAZELINE`(10.5px, weight 800, `#6E6857`, letter-spacing 0.1em)

## Interactions & Behavior
- **파일 불러오기**: 드래그앤드롭 또는 미리보기/파일 패널 클릭 → 파일 선택. 불러오면 미리보기 썸네일·메타데이터(크기/길이/FPS) 채움.
- **프리셋 선택**: 카드 클릭 → 단일 선택. 선택 시 너비/FPS 옵션값이 프리셋 기본값으로 갱신(수동 변경 시 사용자값 우선).
- **트리밍**: 핸들 드래그로 시작/종료 조절, 값·오버레이 실시간 갱신.
- **옵션 스테퍼**: `−`/`+`로 너비·FPS 증감. 디더링은 드롭다운.
- **예상 용량**: 프리셋/구간/옵션 변경 시 재추정.
- **변환**: 버튼 클릭 → ffmpeg 2-pass 변환 실행. 진행 중 상태 표시(진행바/스피너) 필요 — 현재 시안엔 진행 상태 UI가 없으므로 변환 버튼을 진행 상태로 전환하거나 오버레이를 추가하는 것을 권장(개발자 재량).
- **상태**: 파일 미로딩 / 로딩됨 / 변환중 / 완료 / 오류. 변환중엔 입력 비활성화, 완료 시 "폴더 열기" 노출 권장.

## State Management
- `inputPath` — 선택된 MP4 경로 (+ 메타데이터: width, height, duration, fps, codec)
- `selectedPreset` — 현재 프리셋 (기본 `Standard`)
- `width`, `fps`, `dither` — 세부 옵션 값
- `trimStart`, `trimEnd` — 구간(초)
- `outputPath` — GIF 저장 경로
- `estimatedSize` — 예상 용량(파생값)
- `status` — idle / loaded / converting / done / error
- `progress` — 변환 진행률(0–100)

## Design Tokens
```
/* Colors */
--ink:        #2A2622;  /* 본문 텍스트(따뜻한 차콜) */
--ink-soft:   #4A463C;  /* 보조 텍스트 */
--paper:      #F6F2EA;  /* 앱 배경 */
--surface:    #FFFFFF;  /* 카드/패널 */
--surface-2:  #F0ECE0;  /* 출력 바 / 배지 배경 */
--line:       #E4DECF;  /* 헤어라인 테두리 */
--mute:       #9C9582;  /* 메타/플레이스홀더 텍스트 */
--mute-2:     #8A836F;  /* 섹션 라벨 */
--lime:       #CDE86A;  /* 포인트(로고/재생/선택 배지) */
--lime-text:  #7C8A2E;  /* 페이퍼 위 라임 텍스트/선택 테두리 */
--coral:      #F47458;  /* 1차 액션(변환/트림/시간) */
--preview-bg: #322D28;  /* 미리보기 영역 */

/* Radius */  16(window) · 12(card/preview/btn) · 11(preset/trim) · 9(option) · 7(logo/sel) · 20(pill/badge)
/* Border */  1px solid var(--line)  (강조 시 1.5px coral / lime-text)
/* Shadow */
  window:  0 24px 60px -24px rgba(42,38,34,0.4)
  play:    0 6px 18px rgba(0,0,0,0.35)
  preset-on: 0 6px 16px -8px rgba(124,138,46,0.5)
  convert: 0 12px 28px -10px rgba(244,116,88,0.7)

/* Typography */
  본문/UI:  Archivo (600/700/800/900)
  수치/모노: Space Mono (400/700)  ← 크기·시간·경로·용량 등 숫자 표기
  스케일:   16(버튼) · 16.5(파일명) · 13.5(옵션값) · 13(프리셋명) · 12.5(메타/타이틀) · 11(라벨) · 10.5 · 10 · 9.5
```
> 폰트는 시안에서 Google Fonts(Archivo, Space Mono)를 사용했습니다. Qt에서는 동일/유사 폰트를 번들하거나
> 시스템 sans-serif + 모노 조합으로 대체하세요.

## Assets
- 미리보기 썸네일 / GIF 미리보기: **플레이스홀더**(줄무늬 + ▶). 실제 영상 첫 프레임 또는 디코딩된 미리보기로 대체.
- 아이콘: 별도 에셋 없음. ▶ · − · + · ▾ · ✕ · □ · – 는 텍스트 글리프 사용. 필요 시 코드베이스 아이콘셋으로 교체 가능.
- 로고: 텍스트 워드마크 `m2g` / `MAZELINE` (이미지 아님).

## Files
- `Soft Cut.html` — 독립 실행 미리보기. 브라우저로 열면 그대로 렌더됩니다.
- `SoftCut.jsx` — 컴포넌트 + 전체 인라인 스타일 정의(`softCutStyles`, 색상 상수). 모든 수치·색·간격의 단일 원본(source of truth)입니다.
