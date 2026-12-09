# umvfx 작업 규칙 (Claude · ChatGPT/Codex 공용)

마인크래프트 스킬 VFX를 **MythicMobs 5 + BetterModel**로 만드는 저장소입니다. 작업 전에 이 파일을 끝까지 읽으세요.

## 0. 공동 작업 규칙 (Claude + ChatGPT/Codex가 같은 저장소를 씀)

이 파일(`AGENTS.md`)이 **두 AI가 함께 보는 단 하나의 규칙서**입니다. Claude는 `CLAUDE.md` → 이 파일, Codex는 이 파일을 바로 읽습니다. 규칙을 바꾸면 여기만 고치세요.

**작업 시작 전**
1. `git pull --rebase origin add-carrier-boss`로 상대가 올린 것부터 받습니다. 작업 중 파일이 있으면 `git stash -u` → pull → `git stash pop`.
2. `WORKLOG.md` 맨 위 항목을 읽어 상대가 무엇을 하는 중인지 확인합니다. **"진행 중"인 영역의 파일은 건드리지 않습니다.**
3. 시작하는 작업을 `WORKLOG.md` 맨 위에 `진행 중`으로 한 줄 적습니다.

**작업 끝날 때**
1. 바로 커밋하고 **반드시 push**합니다. 로컬에만 커밋을 남겨 두지 않습니다 (서로 rebase 충돌이 나는 가장 큰 원인).
2. `WORKLOG.md`의 내 항목을 `완료`로 바꾸고, 바뀐 파일·테스트 명령·남은 문제를 짧게 적습니다.
3. 커밋 메시지 끝에 누가 했는지 표시: Claude는 `Co-Authored-By: Claude ...`, Codex는 `Co-Authored-By: Codex`.

**충돌 피하기**
- 스킬마다 파일을 따로 씁니다: `vfx_<스킬>.yml`, `vfx_<스킬>.bbmodel`, `tools/make_<스킬>.py`. 남의 스킬 파일은 요청 없이 고치지 않습니다.
- 여럿이 같이 고치는 공용 파일: `AGENTS.md`, `README.md`, `WORKLOG.md`, `server/sync_to_server.bat`, `server/build_resourcepack.ps1`, `.gitignore`. 이 파일들은 **자기 줄/섹션만 추가**하고 남의 줄을 지우거나 고쳐 쓰지 않습니다. 충돌 나면 양쪽 내용을 모두 남깁니다.
- 리소스팩은 통합 `UMVFX` 하나. `resourcepack/VFX_Glow`(글리프·아이템·사운드)와 `resourcepack/UMVFX_Atmosphere`(코어 쉐이더)는 `build_resourcepack.ps1`가 합칩니다. 새 팩 폴더를 따로 만들지 않습니다.

## 1. 환경

| 항목 | 값 |
|---|---|
| 저장소 (작업 공간) | `%APPDATA%\.minecraft\umvfx` |
| 테스트 서버 | `%APPDATA%\.minecraft\vfx-server` (Paper 1.21.4-232, MythicMobs 5.13.0, **BetterModel 2.2.0**) |
| Java | `%LOCALAPPDATA%\Packages\Microsoft.4297127D64EC6_8wekyb3d8bbwe\LocalCache\Local\runtime\java-runtime-delta\windows-x64\java-runtime-delta\bin\java.exe` (Java 21) |
| 클라이언트 | 마인크래프트 1.21.4, 리소스팩은 **통합 팩 `UMVFX` 하나**만 사용 (BetterModel 모델 + VFX_Glow를 `server/copy_resourcepack.bat`가 합쳐서 `resourcepacks\UMVFX` 폴더로 만듦) |

## 2. 절대 규칙

1. **ModelEngine을 쓰지 않습니다.** 서버는 무료 BetterModel 2.2.0입니다. ModelEngine JAR를 요구하거나 ModelEngine 문법(`blueprints/`, `meg reload`)으로 만들지 마세요. BetterModel 3.x는 Java 25용이라 이 서버에서 안 돌아갑니다.
2. **마인크래프트 명령어로 만들지 않습니다.** MythicMobs `command{}` 메커닉, 데이터팩, `summon item_display`, `data merge` 등 바닐라 명령어로 연출하지 마세요. 연출은 아래 두 가지로만 만듭니다.
   - **BetterModel 모델(.bbmodel)의 본과 애니메이션**: 빛, 마법진, 고리, 기둥 등 눈에 보이는 모든 것
   - **MythicMobs 메커닉**: `model`, `state`, `tint`, `summon`(운반 몹), `remove`, `effect:particles`, `effect:particlesphere`, `sound`, `sendtitle`, `potion`, `damage`, `setvariable` 등
3. **서버 폴더(`vfx-server`)에 직접 쓰지 않습니다.** 모든 수정은 이 저장소 안에서 하고, 사용자가 `server\sync_to_server.bat`를 실행해 서버로 복사합니다 (5장 참고).

## 3. 파일 규칙

- MythicMobs 파일 이름은 반드시 `vfx_*.yml`로 짓습니다. 그 외 이름은 `.gitignore`에 막혀 커밋되지 않습니다.
  - 스킬: `server/plugins/MythicMobs/Skills/vfx_<이름>.yml`, 스킬 ID는 `VFX_<이름>_...`
  - 몹: `server/plugins/MythicMobs/Mobs/vfx_<이름>.yml`
- 모델: `server/plugins/BetterModel/models/vfx_<이름>.bbmodel`
- 모델·텍스처는 손으로 만들지 말고 `tools/`의 Python 생성기로 만듭니다(재생성 가능하게). **`tools/make_carrier_model.py`를 템플릿으로 쓰세요.** 텍스처 생성(numpy/Pillow), 판(plane)·교차 광원·고리·애니메이션 키프레임 헬퍼가 다 들어 있습니다.
- 화면 플래시 같은 폰트 글리프는 `server/resourcepack/VFX_Glow`에 넣습니다(현재 U+E000 = 화면 플래시).

## 4. BetterModel 2.2.0 노하우 (이번에 실제로 확인한 것)

- **카메라를 바라보는(billboard) 본 태그가 없습니다.** 문서에 있는 태그는 head, hitbox, tag, shadow뿐입니다. 빛·광원은 **세로 판 4장(0/45/90/135도 회전한 본) + 수평 판 1장**을 교차시켜 어느 각도에서든 둥글게 보이게 합니다 (`glow_ball()` 참고).
- 텍스처 `render_mode: "emissive"`로 두면 밤에도 밝게 보입니다. 투명 PNG(알파)가 그대로 반투명으로 나옵니다.
- 텍스처는 512px 이하로 하세요(현재 256px 사용).
- 큐브(요소)는 32px(2블록) 안으로 만들고, 큰 크기는 **애니메이션 scale 키프레임**이나 `model{s=...}` 배율로 키웁니다.
- `model{s=2.2}`처럼 배율을 주면 **위치도 같이 배율이 곱해집니다.** 코어 중심 높이를 18px로 둔 이유입니다(18×2.2÷16 ≈ 2.5블록).
- 한 애니메이션 안에서 **같은 본에 animator를 두 번 만들면 앞의 것이 덮어써집니다.** 회전·위치·스케일 키프레임은 한 리스트로 합치세요.
- 회전 애니메이션은 0.25초 간격 키프레임으로 쪼개야 180도 넘는 회전이 엉뚱한 방향으로 가지 않습니다 (`spin_track()` 참고).
- 일회성 연출(충격파, 빛기둥 등)은 기존 프리셋처럼 **투명 운반 몹**(ARMOR_STAND, Marker, Invisible)에 모델을 붙이고 `state`로 애니메이션을 재생한 뒤 `remove{delay=..}`로 지웁니다. 예: `Mobs/vfx_carrier.yml`의 `VFX_CARRIER_BEAM`, `VFX_CARRIER_SHOCK`
- `config.yml`의 `follow-mob-invisibility: false`가 있어야 투명 몹에 붙은 모델이 보입니다(이미 설정됨). 2.2.0은 `indicator.progress_bar: true`일 때 게임 안 `/bettermodel reload`가 오류를 냅니다(현재 false).

## 5. MythicMobs 함정 (이번에 실제로 막혔던 것)

- **서버 최대 체력 상한이 1024입니다.** `Health: 1500`처럼 넘기면 잘려서 퍼센트 판정이 틀어집니다. 보스는 1000 이하로 두세요.
- 체력 조건은 **`healthpercent{p=<66%}`** 를 쓰세요. `health{h=<990}`, `health{h=0to990}`는 이 버전에서 기대대로 동작하지 않았습니다.
- 페이즈 전환은 `~onDamaged`가 아니라 **`~onTimer:10` + 변수**로 체크해야 한 번씩만 정확히 실행됩니다.
  ```yaml
  - setvariable{var=caster.phase;type=INTEGER;value=1} @self ~onSpawn
  - skill{s=VFX_x_to2} @self ~onTimer:10 ?variableequals{var=caster.phase;value=1} ?healthpercent{p=<66%}
  ```
  (`VFX_x_to2` 안에서 먼저 `setvariable value=2`를 하고 연출 스킬 호출)
- 주변 플레이어 대상 스킬은 `?playerwithin{d=24}` 조건을 붙이세요. 없으면 플레이어가 없을 때도 발동합니다.
- 화면 플래시: `sendtitle{title="&e<U+E000 글리프>";subtitle="";fadeIn=0;duration=3;fadeOut=16} @PlayersInRadius{r=48}` (글리프는 VFX_Glow 리소스팩)
- 암전: `potion{type=DARKNESS;duration=40;level=0;hasParticles=false;hasIcon=false} @PlayersInRadius{r=48}`

## 6. 서버 반영과 테스트 순서

1. 저장소에서 생성기 실행 → 모델·스킬 파일 생성, 커밋
2. 사용자가 `server\sync_to_server.bat` 실행 → 저장소의 vfx 파일과 VFX_Glow를 서버로 복사
3. 서버 콘솔에서 `bettermodel reload` → `mm reload`
   - 로그에서 `N of models are loaded successfully`, `Loaded N mobs / skills` 숫자가 늘었는지, 오류가 없는지 확인
4. `server\copy_resourcepack.bat` 실행 → 통합 리소스팩 `UMVFX` 갱신 → 게임에서 **F3+T**. 리소스팩을 따로 더 만들지 말고 항상 이 통합 팩에 합칠 것
5. 테스트 명령 (콘솔에서도 가능)
   - `mm mobs spawn <몹ID> 1 vfx_world,0,120,10`
   - `damage @e[type=husk,limit=1,x=0,y=120,z=10,distance=..3] 400` (페이즈 확인)
   - `mm debug 3`으로 어떤 조건이 실패하는지 확인, 끝나면 `mm debug 0`
   - 정리: `mm mobs killall`

## 7. 참고 구현: CARRIER 보스

`tools/make_carrier_model.py`, `Skills/vfx_carrier.yml`, `Mobs/vfx_carrier.yml`이 이 규칙을 모두 지킨 완성 예시입니다. 새 스킬은 이 구조를 그대로 따라 만드세요.
- `vfx_carrier_core`: 코어 + 교차 판 광원(halo·hot·rays) + 기울어진 빛 고리 2개 + 렌즈 플레어, `idle`/`exposed` 애니메이션
- `vfx_carrier_shock` / `vfx_carrier_beam`: 운반 몹으로 소환되는 일회성 연출 모델

## 8. 다음 작업: 대규모 섬멸 마법

목표 이미지: 하늘로 솟는 흰·시안 빛기둥, 높이별로 점점 작아지며 떠오르는 공중 마법진 여러 층, 빛기둥 주위를 기울어져 도는 룬 고리, 바닥의 거대한 마법진(동심원·오각별·보조 원)과 가장자리에서 솟는 빛 커튼, 떠오르는 반짝이 입자.

권장 구성 (CARRIER와 같은 방식):
- 모델 `vfx_annihilation` (생성기 `tools/make_annihilation_model.py`)
  - 본: `ground_circle`(수평 판), `sky_circle_1~3`(수평 판, 높이별), `rune_ring_a/b`(기울인 tilt 본 → 회전 spin 본), `pillar`(세로 판 4장 교차), `curtain`(바닥 원 둘레를 따라 세로 판 여러 장)
  - 애니메이션 `cast`(바닥 마법진 펼쳐짐 → 공중 마법진 순서대로 상승·확대 → 룬 고리 회전 시작, 약 2초), `fire`(빛기둥 낙하·확대, 약 1.5초), `fade`(전체 축소·소멸)
- 운반 몹 `VFX_ANNIHILATION_FX`(ARMOR_STAND 마커)에 모델을 붙여 시전 위치에 소환
- 스킬 `VFX_annihilation`: 소환 → `delay` → 화면 플래시·암전 → 범위 대미지(`damage{a=..} @EntitiesInRadius{r=..}`) → 정리
- 텍스처는 사용자가 이미지로 줄 수 있음(투명 PNG, 512px 이하로 잘라 쓰기). 없으면 생성기에서 numpy로 그립니다.
- 금지 사항 재확인: ModelEngine, `command{}`, 서버 폴더 직접 쓰기

## 9. 코어 쉐이더 분위기 팩 (UMVFX_Atmosphere)
- 위치: `server/resourcepack/UMVFX_Atmosphere/assets/minecraft/` → `build_resourcepack.ps1`가 UMVFX 팩에 합침 (별도 팩 만들지 말 것). 끄기: `set UMVFX_NO_ATMOS=1`.
- 바닐라 1.21.4 셰이더를 덮어쓴 파일만 둔다. 원본은 `1.21.4.jar`의 `assets/minecraft/shaders`에서 꺼내 비교.
- `include/fog.glsl`: 원거리 헤이즈. `core/terrain.vsh`: cutout 층 바이옴 초록색 정점만 바람 흔들림, translucent 층 파란 물 표면 일렁임 (GameTime 필요 → terrain을 쓰는 rendertype_*.json 5개에 GameTime 유니폼 추가).
- `core/terrain.fsh`: 가짜 햇빛 그림자(하늘빛 15=양지, 미만=그늘, 면 방향·FogColor로 낮/노을/밤 판정), 물 프레넬 반사·물결 노멀·반짝임.
- `textures/environment/sun.png`: 후광 있는 태양 (`tools/make_atmosphere_sun.py`).
- `core/position.*`: 하늘 그라데이션. `core/lightmap.fsh`: 따뜻한 횃불빛 + 푸른 그림자.
- `post_effect/transparency.json` + `post/umvfx_grade.*`: 블룸·색보정·비네팅. **그래픽 '최상(Fabulous)'에서만** 동작.
- GLSL 전처리기 `#if`에서 실수 비교 금지 (`ALPHA_CUTOUT`은 런타임 `if`로 비교). 셰이더 오류 시 팩 로드가 실패하니 latest.log 확인.
- 진짜 그림자·볼류메트릭·반사는 바닐라 코어 쉐이더로 불가. Iris/OptiFine 쉐이더 켜면 이 팩은 무시됨.

## 10. 마법 서클 체계 (모든 마법은 서클 등급을 정하고 만든다)

새 마법을 만들 때 **먼저 서클을 정하고**, 아래 기준(시간·범위·마법진 모양·피해)에 맞춥니다. 서클이 오를수록 마법진의 고리·룬 띠·별이 늘어나 **보기만 해도 등급이 보이게** 합니다.

| 서클 | 성격 | 시전(충전) | 쿨다운 | 범위 | 마법진 (`tools/circle_lib.py`의 `circle_image(n)`) | 피해 |
|---|---|---|---|---|---|---|
| 1 | 기본 | 즉시~0.3초 | 1~2초 | 단일·근거리 | 고리1 + 룬띠1, 지름 1~2블록 | 4~6 |
| 2 | 응용 | 0.5~1초 | 3~5초 | 직선·반경2 | 고리2 + 룬띠1 + 안쪽 원, 지름 3 | 8~12 |
| 3 | 상급 | 1~2초 | 8~10초 | 광선·반경3~4 | 고리2 + 룬띠 + 육망성, 지름 5 | 15~20 |
| 4 | 대마법 | 2~4초 | 15~20초 | 반경 5~6 | 고리3 + 룬띠2 + 육망성 + 공중 보조 마법진, 지름 10+ | 25~35 |
| 5 | 광역 섬멸 | 5~8초 | 60초 | 반경 8+ | 고리4 + 룬띠3 + 이중 별 + 장식, 바닥·하늘 다중, 그려지는 연출, 지름 20+ | 50+ |

**규칙**
- **마법진 스타일 = E (확정): 픽셀 마법진 + 같은 모양의 은은한 빛 판.** `tools/circle_lib.py`의 `e_circle(서클, 지름블록, seed, palette)` 로 마법진 판, `e_glow(...)` 로 바로 뒤(아래)에 같은 크기 빛 판을 깝니다 (palette: arcane·crystal·ember·void). 도트 밀도는 지름 12블록 미만 64칸, 이상 128칸 자동. 깎임·그려짐 같은 후처리 뒤엔 `quantize_alpha(img, grid)`로 도트를 맞춥니다. 부드러운 선 버전 `circle_image`는 더 쓰지 않습니다.
- **방출형 마법**(내 앞에서 쏘는 광선·투사체): 화면 바로 앞, **눈높이(모델 y≈13px, s=2 기준 1.6블록)·앞 1.1블록(z≈-9px)**에 **작은 서클 마법진(지름 약 1.3블록)**이 0.2~0.35초 먼저 열리고, 그 **중심에서 방출**합니다. 방출 순간 살짝 커졌다 돌아오는 펄스, 방출이 끝나면 커지며 사라짐. (참고 구현: `tools/make_mana_stream.py`의 launch)
- **설치형/광역 마법**(지점·주변에 떨어지는 것): 대상 지점 바닥에 서클 마법진, 4서클 이상은 공중(하늘) 보조 마법진 추가. 5서클은 시전 시 마법진이 **그려지는** 연출 필수 (참고: `tools/make_sword_rain.py`의 reveal).
- 스킬 파일 맨 위 주석에 `# N서클 · 방출형/설치형/광역` 을 적습니다.
- 서클별 호출 이름은 `Skills/vfx_circles.yml`에 `VFX_C<N>_<이름>` 별칭으로 등록합니다 (원래 스킬 ID는 유지).

**현재 분류** (초안, 사용자와 조정 가능)
- 1서클: fireball, void_orb
- 2서클: arcane_lance, frost_wave, soul_slash, thunder
- 3서클: mana_stream, arcane_dome, ember_nova, glacial_barrage
- 4서클: sword_rain
- 5서클: annihilation (대규모 섬멸, 8장)
- 서클 외: tide(청류검 = 검술), carrier(보스)
- Codex 작업물(Ember Requiem, 별무리 마법, Prism Greatsword 등)은 Codex가 이 기준으로 분류해 `vfx_circles.yml`에 추가하세요.

## 11. 외부 스킬 (`.claude/skills/`)
- VFX·픽셀아트·블록벤치 관련 외부 스킬을 `.claude/skills/`에 넣어 둠. 목록·출처·주의사항은 `.claude/skills/THIRD_PARTY.md`.
- 스킬 내용이 이 문서 규칙과 충돌하면 **이 문서가 우선**.
- sprite-forge의 유료 외부 API·`curl | bash` 설치는 사용자 허락 없이 사용 금지.

## 12. 픽셀 프레임 애니메이션 (플립북)
- 폭발·번개·베기·스파크처럼 형태가 프레임마다 바뀌는 효과는 **spritefx** 사양(`vfx_specs/<이름>.json`)으로 만들고 `tools/flipbook.py`로 본마다 한 프레임씩 붙여 scale 키프레임으로 차례로 켭니다 (애니메이션 텍스처는 재생 시작 시점이 안 맞아서 쓰지 않음).
- 사양은 `.claude/skills/spritefx/examples/`의 검증된 예제를 바탕으로 색(ramp)만 바꾸는 게 기본. 빌드: `python3 tools/<생성기>.py` 가 자동으로 spritefx를 돌림 (캐시 `build/fx/`, 커밋 안 함).
- 프레임은 효과당 6~12장으로 추립니다 (`flipbook.pick`). 맨 앞 어두운 대비 프레임은 3D에서 검은 원반처럼 보여서 자동으로 뺌.
- 공용 빌더: `tools/bbm.py` (Model·group·kf·Track·life·spin·show·tri·plane_fwd·finish). 새 생성기는 이걸 import.
- 참고 구현: `tools/make_spells_v2.py` (2서클 비전 창·서리 파동·영혼 베기·번개, 3서클 불꽃 폭발·빙결 연사, 5서클 대규모 섬멸).
