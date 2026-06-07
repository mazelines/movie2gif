# 설계 문서: movie2gif "Soft Cut" UI 전면 리뉴얼

- **날짜**: 2026-06-05
- **대상**: movie2gif 데스크톱 앱 (Python + PySide6)
- **핸드오프 출처**: `UI Design Handoff/` (`README.md`, `SoftCut.jsx`, `Soft Cut.html`, 렌더 PNG)
- **상태**: 승인됨 (브레인스토밍 완료)

## 1. 개요

movie2gif의 단일 화면 GUI를 핸드오프 시안 **"Soft Cut"** 비주얼 방향으로
전면 재구성한다. React/HTML 시안은 **표현 수단일 뿐**이며, 실제 작업은 이 디자인을
**기존 PySide6(Qt) 환경에서 Qt 위젯 + QSS로 high-fidelity 재현**하는 것이다.

페이퍼 톤 배경 + 라임/코랄 포인트의 따뜻한 단일 윈도우로, 미리보기·파일정보·프리셋
카드·필름스트립 트리밍·세부 옵션·출력 경로·변환 버튼·예상 용량·푸터를 세로로 배치한다.

## 2. 범위

### 포함
- 커스텀 frameless 타이틀바 (m2g 로고 + 창 버튼, 드래그 이동)
- 미리보기 패널 (실제 영상 프레임 썸네일 + 재생 글리프 + 태그)
- 파일 정보 패널 (FILE / 파일명 / 크기·길이·FPS)
- 프리셋 4분할 클릭 카드 (선택 강조)
- 필름스트립 구간 트리밍 (16칸 + 드래그 핸들 2개)
- 세부 옵션 (너비/FPS −+ 스테퍼, 디더링 드롭다운)
- 출력 경로 바 (변경 버튼)
- 변환 버튼(진행 상태 통합) + 예상 용량 박스
- MAZELINE 푸터
- 디자인 토큰 기반 중앙 테마(QSS)
- 백그라운드 프레임 추출
- 휴리스틱 예상 용량 추정

### 제외 (변경 없음 — 그대로 재사용)
- `presets.py` — 프리셋/디더 정의
- `ffmpeg_runner.py`의 기존 `probe_video` / `convert` / 2-pass 로직
  - (단, 프레임 추출 헬퍼 `extract_frames` **함수 1개만 추가**)
- `gui/worker.py` — 변환 QThread 워커

## 3. 결정 사항 (브레인스토밍 합의)

| 주제 | 결정 | 비고 |
|---|---|---|
| 타이틀바 | **Frameless 완전 재현** | OS 타이틀바 제거, 창 이동/min/max/close 직접 구현 |
| 미리보기·필름스트립 프레임 | **실제 프레임 추출 (백그라운드)** | 추출 전 줄무늬 플레이스홀더 유지 |
| 예상 용량 | **휴리스틱 추정** | `~` 접두로 "대략" 명시 |
| 로그창·진행 표시 | **변환 버튼에 진행 통합 + 로그 숨김** | 완료 시 "폴더 열기" 노출 |
| 구현 전략 | **모듈형 위젯 + 중앙 테마 (전략 A)** | 백엔드 불변 |

## 4. 아키텍처 & 파일 구조

```
movie2gif/
├─ presets.py            ← 변경 없음
├─ ffmpeg_runner.py      ← extract_frames() 함수만 추가
└─ gui/
   ├─ __init__.py        ← launch() 재노출
   ├─ worker.py          ← 변경 없음
   ├─ theme.py           ← [신규] 디자인 토큰 + QSS 단일 출처
   ├─ estimate.py        ← [신규] 휴리스틱 용량 추정
   ├─ frame_loader.py    ← [신규] 백그라운드 프레임 추출 QThread 워커
   ├─ main_window.py     ← [재작성] frameless 셸 + 위젯 조립 + 상태 배선
   └─ widgets/           ← [신규]
      ├─ __init__.py
      ├─ titlebar.py
      ├─ preview_panel.py
      ├─ file_panel.py
      ├─ preset_cards.py
      ├─ trim_strip.py
      ├─ option_steppers.py
      ├─ output_bar.py
      └─ convert_bar.py
```

### 핵심 원칙
- **백엔드 불변**: `presets.py`/`worker.py` 무변경. `ffmpeg_runner.py`는 추출 함수 1개만 추가.
- **theme.py가 스타일 단일 출처**: JSX의 색상 상수 + `softCutStyles`를 Python 토큰 + QSS로 1:1 포팅. 위젯은 `objectName`을 달고 QSS 선택자로 스타일링.
- **위젯은 표시 + 시그널 방출만, 상태 소유는 MainWindow**: 위젯 간 직접 의존 없음.
- **frameless 처리**: MainWindow가 `Qt.FramelessWindowHint` + 둥근 모서리. 타이틀바가 드래그 이동, 버튼은 min/max/close 시그널 방출. 가장자리 리사이즈는 그립으로 처리.

## 5. 컴포넌트 명세

### theme.py
- 토큰 상수: `INK(#2A2622)`, `INK_SOFT(#4A463C)`, `PAPER(#F6F2EA)`, `SURFACE(#FFFFFF)`,
  `SURFACE_2(#F0ECE0)`, `LINE(#E4DECF)`, `MUTE(#9C9582)`, `MUTE_2(#8A836F)`,
  `LIME(#CDE86A)`, `LIME_TEXT(#7C8A2E)`, `CORAL(#F47458)`, `PREVIEW_BG(#322D28)`.
- `app_qss() -> str`: 전역 QSS 문자열.
- `font_setup()`: Archivo / Space Mono 번들 시도 → 실패 시 시스템 sans + monospace 대체.
- `apply_shadow(widget, ...)`: `QGraphicsDropShadowEffect` 헬퍼 (QSS로 표현 불가한 그림자).

### estimate.py
- `estimate_bytes(width, height, fps, duration, dither) -> int`: 프레임수 × 픽셀수 × 경험계수.
  원본(width=0)이면 소스 해상도 사용.
- `format_size(bytes) -> str`: `"~4.2MB"` 형태 (항상 `~` 접두).

### ffmpeg_runner.extract_frames (추가 함수)
- `extract_frames(path, count, width=160) -> list[bytes]`: 영상 길이를 count등분한
  타임스탬프에서 작은 JPEG 프레임 bytes 리스트 반환. 기존 `_run_kwargs()`/`resolve_ffmpeg()`
  재사용, Windows `CREATE_NO_WINDOW` 동일 적용.

### frame_loader.py
- `FrameLoader(QObject)`: `load(path, count)` → `extract_frames` 호출, 완료 시
  `framesReady(list[QPixmap])`, 실패 시 `failed(str)` 방출. worker.py와 동일 QThread 패턴.

### widgets/trim_strip.py (가장 복잡)
- 16칸 프레임(QPixmap 있으면 표시, 없으면 그라데이션) + 코랄 핸들 2개를 `QPainter`로 그리는 커스텀 `QWidget`.
- 마우스 드래그로 시작/종료 핸들 이동, 선택 구간 밖 opacity 0.32. `trimChanged(start_sec, end_sec)` 방출.
- 입력: `set_duration(sec)`, `set_frames(pixmaps)`.

### 나머지 위젯 (표시 setter + 액션 시그널)
- `titlebar.py`: `minimizeRequested`, `maximizeRequested`, `closeRequested`; 드래그 이동.
- `preview_panel.py`: `set_thumbnail(pixmap)`, `set_duration_badge(text)`; `clicked` (파일 선택).
- `file_panel.py`: `set_info(name, size, length, fps)`; `clicked`.
- `preset_cards.py`: `presetSelected(str)`; `set_selected(name)`.
- `option_steppers.py`: `widthChanged(int)`, `fpsChanged(int)`, `ditherChanged(str)`; setter들.
- `output_bar.py`: `changeClicked()`; `set_path(text)`.
- `convert_bar.py`: `convertClicked()`; `set_progress(frac, label)`, `set_estimate(text)`, `set_state(...)`.

## 6. 상태 관리 & 데이터 흐름

### 상태 소유 — MainWindow 단일 소유
```
_video_path, _video_info(width/height/duration/fps)
_selected_preset   (기본 "Web Standard")
_width, _fps, _dither
_trim_start, _trim_end
_output_path, _output_auto
_status            (idle / loaded / converting / done / error)
```

### 흐름
1. **파일 로드**: `probe_video()` → file_panel 갱신, `trim_strip.set_duration()`, trim 전체구간 초기화
   → `FrameLoader.load()` 백그라운드 → `framesReady` 시 preview·trim에 프레임 주입
   → 출력경로 자동 제안 → 예상용량 재계산 → `status=loaded`.
2. **프리셋 선택**: `_apply_preset()`이 width/fps/dither 갱신(`_suppress` 플래그로 순환 방지)
   → 스테퍼·드롭다운 표시 갱신 → 예상용량 재계산. 옵션 수동 변경 시 `Custom` 전환.
3. **트리밍**: `trimChanged(s,e)` → 상태 갱신 → 상단 값 갱신 → 예상용량 재계산.
4. **옵션 변경**: 각 시그널 → 상태 갱신 → Custom 전환 + 예상용량 재계산.
5. **변환**: `convertClicked` → 유효성 검사 → `ConvertOptions` 구성 → 기존 `ConvertWorker`/`run_in_thread`
   → `progress`를 `convert_bar.set_progress()`로 버튼에 통합 → 변환중 입력 비활성화
   → 완료 시 실측 용량 + "폴더 열기", 실패 시 다이얼로그.

### 파생값 / 순환 방지
- 예상용량은 preset/trim/width/fps/dither 변경 시 단일 메서드 `_refresh_estimate()`로 통일.
- 프로그램이 위젯을 갱신할 때는 `_suppress` 플래그로 사용자 변경 시그널과 구분
  (기존 `_suppress_preset_switch` 패턴 계승).

## 7. 프리셋 매핑 (시안 라벨 ↔ presets.py)

| 카드 라벨 | `presets.py` name | width | fps | dither |
|---|---|---|---|---|
| Small | `Web Small` | 360 | 10 | `bayer:bayer_scale=5` |
| Standard (기본) | `Web Standard` | 480 | 12 | `bayer:bayer_scale=5` |
| High-Q | `Web High Quality` | 640 | 15 | `sierra2_4a` |
| Original | `Original Size` | 0(원본) | 15 | `sierra2_4a` |

디더링 드롭다운은 `presets.py`의 `DITHER_OPTIONS` 그대로 사용.
카드의 `bayer:5`는 `bayer:bayer_scale=5`의 축약 표기.

## 8. 에러 처리 & 엣지 케이스

| 상황 | 처리 |
|---|---|
| 비디오 probe 실패 | `QMessageBox.warning`, 로드 중단 (현 동작 유지) |
| 프레임 추출 실패 | 줄무늬 플레이스홀더 유지 + ▶. 변환은 막지 않음. 로그만 기록 |
| 추출이 변환보다 느림 | 백그라운드라 변환 눌러도 정상 (썸네일·변환 독립) |
| end ≤ start | 변환 시 경고 다이얼로그 (현 동작 유지) |
| 출력경로 없음/.gif 아님 | 자동 `.gif` 보정 + 빈 경로 경고 (현 동작 유지) |
| 변환 중 창 닫기 | 기존 closeEvent cancel→wait→terminate 계승 (orphan 방지) |
| 변환 중 입력 변경 | 입력 위젯 disable |
| ffmpeg 미탐지 | 기존 `resolve_ffmpeg` RuntimeError 그대로 |
| frameless 최대화/스냅 | 최대화 시 둥근모서리 해제, 복원 시 재적용. 에어로 스냅은 기본 비활성(frameless 한계) — 더블클릭/버튼 보완 |
| 번들 폰트 없음 | `theme.font_setup()`이 시스템 폰트로 대체 |

**원칙**: 기존 잘 동작하는 에러 처리(probe/변환/취소/종료)는 그대로 계승,
신규 기능(프레임 추출·예상용량)은 실패해도 핵심 변환 흐름을 막지 않게 격리.

## 9. 테스트 전략

- `estimate.py` — `estimate_bytes`/`format_size` 단위 테스트(해상도·fps·구간 입력 → 합리 범위·단조성). GUI 불필요.
- `ffmpeg_runner.extract_frames` — 짧은 테스트 영상으로 N장 추출 통합 테스트. ffmpeg 없으면 skip.
- `theme.app_qss()` — 비어있지 않음·핵심 토큰 포함 스모크 테스트.
- 수동 검증 — frameless 창 동작, 드래그 트리밍, 프리셋, 실제 변환을 앱 실행 + 시안 PNG 육안 비교.
- 회귀 안전 — 백엔드 미변경으로 기존 변환 동작 보존. `pytest` 유무 확인 후 없으면 최소 설정 추가.

## 10. 디자인 토큰 (참조)

```
--ink: #2A2622   --ink-soft: #4A463C   --paper: #F6F2EA   --surface: #FFFFFF
--surface-2: #F0ECE0   --line: #E4DECF   --mute: #9C9582   --mute-2: #8A836F
--lime: #CDE86A   --lime-text: #7C8A2E   --coral: #F47458   --preview-bg: #322D28

Radius: 16(window) 12(card/preview/btn) 11(preset/trim) 9(option) 7(logo/sel) 20(pill)
Border: 1px solid line (강조 1.5px coral/lime-text)
Shadow: window 0 24px 60px -24px rgba(42,38,34,0.4) / convert 0 12px 28px -10px rgba(244,116,88,0.7)
Font: 본문 Archivo, 수치 Space Mono (대체: 시스템 sans + monospace)
```

상세 수치(간격·폰트 크기·각 위젯 픽셀값)는 `UI Design Handoff/README.md`와
`SoftCut.jsx`의 `softCutStyles`를 단일 출처로 따른다.
