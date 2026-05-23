# movie2gif

MP4 비디오를 웹 업로드용 GIF로 변환하는 Windows 데스크톱 GUI 도구입니다.

- 드래그앤드롭으로 파일 선택
- 웹 최적화 **프리셋** + FPS/해상도/트리밍/디더링 **수동 조절**
- ffmpeg **2-pass**(palettegen + paletteuse) 변환으로 고품질·저용량
- 시스템 ffmpeg를 우선 사용하고, 없으면 `imageio-ffmpeg` 번들 바이너리로 자동 폴백

## 설치

```powershell
cd D:\MazeLineGit\movie2gif
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> 시스템에 ffmpeg가 설치되어 있지 않아도 `imageio-ffmpeg`가 함께 설치되므로
> 별도 설정 없이 동작합니다. (단, `ffprobe`는 시스템 ffmpeg에만 포함되며
> 없을 경우 `ffmpeg -i` stderr 파싱으로 대체합니다.)

## 실행

```powershell
python -m movie2gif
```

## 프리셋

| 이름 | width | fps | dither | 용도 |
|---|---|---|---|---|
| Web Small | 360 | 10 | bayer:5 | 채팅/문서 (~1–3MB) |
| Web Standard | 480 | 12 | bayer:5 | 일반 블로그/SNS (~3–6MB) |
| Web High Quality | 640 | 15 | sierra2_4a | 포트폴리오/제품 데모 (~6–10MB) |
| Original Size | 원본 | 15 | sierra2_4a | 원본 해상도 유지 |

프리셋을 선택하면 옵션 값이 자동으로 채워지며, 한 번이라도 수동으로 값을
바꾸면 `Custom`으로 전환됩니다.

## 실행파일(.exe) 빌드

PyInstaller로 단일 파일 Windows 실행파일을 만듭니다. 결과물은 `dist\movie2gif.exe`이며
ffmpeg 바이너리까지 포함되어 시스템에 ffmpeg가 없어도 동작합니다.

빌드 옵션 두 가지:

| 옵션 | 결과 크기 | ffmpeg 출처 | 추가 사전작업 |
|---|---|---|---|
| 기본 (fallback) | ~77MB | `imageio-ffmpeg` 전체 (83MB) | 없음 |
| **슬림 (권장)** | **~46MB** | `tools/ffmpeg.exe` (커스텀 빌드 ~5MB) | 슬림 ffmpeg 한 번 빌드 |

```powershell
# 1) 빌드 의존성 설치 (pyinstaller 포함)
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 2) (선택) 슬림 ffmpeg 빌드 — 아래 "슬림 ffmpeg" 섹션 참고
#    tools/ffmpeg.exe 가 있으면 .spec 이 자동으로 그것을 번들

# 3) PyInstaller 실행
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm movie2gif.spec

# 4) 실행
.\dist\movie2gif.exe
```

첫 실행 시 `%TEMP%\_MEIxxxxxx\`에 압축 해제되므로 부팅이 1–3초 걸립니다.

## 배포 / 공유

`dist\movie2gif.exe` **파일 하나만** 전달하면 끝입니다. Python·PySide6/Qt·ffmpeg가
전부 .exe 안에 들어있어 단독 실행됩니다.

전달받는 쪽에서 알아둘 점:

- **대상 OS**: Windows 10/11 **x64** 한정 (ARM Windows 미지원).
- **VC++ 재배포 패키지**: PySide6/Qt6이 의존합니다. 최근 Windows 머신에는 보통
  깔려있지만, 없는 환경이라면
  [Microsoft VC++ Redistributable x64](https://aka.ms/vs/17/release/vc_redist.x64.exe)를
  먼저 설치해야 할 수 있습니다.
- **첫 실행 지연**: ~140MB를 `%TEMP%\_MEIxxxxxx\`에 압축 해제하므로 처음 1–3초가
  걸립니다 (이후 실행은 캐시되어 빨라짐).
- **SmartScreen / 백신 경고**: 코드 서명을 하지 않았기 때문에 Windows SmartScreen이
  "Windows의 PC 보호" 경고를 띄울 수 있습니다. **추가 정보 → 실행**으로 통과합니다.
  PyInstaller 단일파일은 일부 백신이 휴리스틱으로 의심하기도 합니다.

## 슬림 ffmpeg 빌드

실행파일 크기의 대부분은 ffmpeg 바이너리입니다. `imageio-ffmpeg`가 제공하는
ffmpeg는 모든 코덱·필터·외부 라이브러리를 포함한 83MB짜리 풀빌드인데, 본 도구는
다음만 사용합니다:

- 디먹서: `mov`, `matroska`, `avi`, `image2`, `png_pipe`
- 디코더: `h264, hevc, vp8, vp9, av1, mpeg4, mjpeg, png`
- 인코더: `gif, png`
- 필터: `fps, scale, palettegen, paletteuse, split, format, setpts`

`--disable-everything` 기반으로 위 항목만 활성화하면 ffmpeg.exe가 **83MB → 5MB**로
줄고, 최종 .exe도 **77MB → 46MB**로 줄어듭니다 (PyInstaller zlib 압축 후 기준).

### 빌드 절차

빌드는 [MSYS2](https://www.msys2.org/) UCRT64 환경에서 수행합니다.

```powershell
# MSYS2 설치 (winget)
winget install --id MSYS2.MSYS2

# 첫 시스템 업데이트
& C:\msys64\usr\bin\bash.exe -lc "pacman -Syu --noconfirm"
& C:\msys64\usr\bin\bash.exe -lc "pacman -Syu --noconfirm"  # 두 번 실행

# 빌드 toolchain 설치
& C:\msys64\usr\bin\bash.exe -lc "pacman -S --needed --noconfirm base-devel mingw-w64-ucrt-x86_64-toolchain mingw-w64-ucrt-x86_64-nasm mingw-w64-ucrt-x86_64-yasm mingw-w64-ucrt-x86_64-pkgconf git diffutils make"
```

이후 UCRT64 셸에서 빌드 스크립트 실행:

```bash
# MSYS2 UCRT64 셸
cd /d/MazeLineGit/movie2gif
bash scripts/build-slim-ffmpeg.sh
```

스크립트가 ffmpeg n7.1.2 소스를 `.ffmpeg-build/`에 받아 빌드하고, 결과를
`tools/ffmpeg.exe`로 복사합니다. 이후 `pyinstaller --noconfirm movie2gif.spec`를
실행하면 슬림 ffmpeg가 자동으로 번들됩니다.

> `tools/ffmpeg.exe`는 `.gitignore`에 포함되어 있어 저장소에 커밋되지 않습니다.
> 개발자마다 각자의 머신에서 한 번 빌드하면 됩니다.

## 파일 구조

```
movie2gif/
├── requirements.txt           # 런타임 의존성
├── requirements-dev.txt       # + pyinstaller (빌드용)
├── movie2gif.spec             # PyInstaller 빌드 스펙
├── run.py                     # PyInstaller 진입 스크립트
├── scripts/
│   └── build-slim-ffmpeg.sh   # MSYS2 UCRT64에서 슬림 ffmpeg 빌드
├── tools/
│   └── ffmpeg.exe             # 슬림 ffmpeg (빌드 후 생성, gitignored)
├── movie2gif/
│   ├── __main__.py            # python -m movie2gif 진입점
│   ├── ffmpeg_runner.py       # ffmpeg 탐지 + 2-pass 변환 + 진행률 파서
│   ├── presets.py             # 웹 최적화 프리셋
│   └── gui/
│       ├── main_window.py     # 메인 윈도우 (드래그앤드롭, 옵션, 로그)
│       └── worker.py          # QThread 변환 워커
└── README.md
```

## 동작 원리

ffmpeg 표준 2-pass GIF 변환 파이프라인을 사용합니다:

```
# Pass 1 — 256색 팔레트 생성
ffmpeg -ss <start> -to <end> -i in.mp4 \
  -vf "fps=<fps>,scale=<w>:-1:flags=lanczos,palettegen=stats_mode=diff" \
  -y palette.png

# Pass 2 — 팔레트를 사용해 GIF 인코딩
ffmpeg -ss <start> -to <end> -i in.mp4 -i palette.png \
  -lavfi "[0:v]fps=<fps>,scale=<w>:-1:flags=lanczos[v];
          [v][1:v]paletteuse=dither=<dither>:diff_mode=rectangle" \
  -y out.gif
```

`-progress pipe:1`로 ffmpeg가 출력하는 `out_time_ms`를 파싱해 진행률을 표시합니다.

## 라이선스 / 의존성

- PySide6 (LGPLv3)
- imageio-ffmpeg (BSD-2-Clause, ffmpeg 바이너리는 LGPL/GPL)
