# umvfx

마인크래프트 스킬 VFX·스킬 모션 실험 도구. **MythicMobs 5 + BetterModel(무료) 또는 ModelEngine 4** 기반 스킬을 웹에서 미리 보고 YAML로 내보냅니다.

## 구성

| 폴더 | 내용 |
|---|---|
| `web/index.html` | VFX 스킬 실험실 (브라우저에서 바로 열기). 3D 무대, 시전→차징→발사→피격 타임라인, 모델·파티클 레이어 편집, `.bbmodel` 미리보기, MythicMobs/ModelEngine YAML 내보내기 |
| `server/` | Paper 1.21.4 테스트 서버 설정과 프리셋 스킬 8개 (화염구, 번개 일격, 영혼 검기, 서리 충격파, 공허 구체, 비전 창, 화염 폭발, 빙결 포격), 허수아비 몹, 전용 스킬 모델 3개와 임시 모델 11개 (`plugins/BetterModel/models`) |
| `server/resourcepack/VFX_Glow` | CARRIER 보스 화면 플래시용 글리프 리소스팩 |
| `AGENTS.md` | AI 에이전트(Codex 등) 작업 규칙: BetterModel 전용, 명령어 금지, 이번에 확인한 함정과 테스트 순서 |
| `tools/` | 프리셋 스킬 재생성(`export_presets.js`), 임시 모델 생성(`make_placeholder_models.py`), CARRIER 코어 모델 생성(`make_carrier_model.py`) |

## 테스트 서버 사용법 (BetterModel)

jar 파일은 저장소에 포함하지 않습니다. 직접 받아서 넣으세요.

1. `server/`에 Paper 1.21.4 jar(`paper-1.21.4-232.jar`), `server/plugins/`에 MythicMobs 5.13.0, **BetterModel 2.2.0**(`BetterModel-2.2.0-paper.jar`) 넣기
   - BetterModel 3.x는 Java 25용이라 1.21.4 + Java 21 서버에서는 읽히지 않습니다.
2. `server/eula.txt`에 `eula=true` 작성 ([Minecraft EULA](https://aka.ms/MinecraftEULA) 동의)
3. `start.bat` 실행 → 콘솔에서 `op 닉네임`
4. `copy_resourcepack.bat` 실행 → 마인크래프트 설정 > 리소스팩에서 **VFX_Models** 켜기
5. 1.21.4로 `localhost` 접속 후
   - `/mm mobs spawn VFX_Dummy` (허수아비, 약 8칸 떨어져서 바라보기)
   - `/mm test cast VFX_fireball` · `VFX_thunder` · `VFX_soul_slash` · `VFX_frost_wave` · `VFX_void_orb` · `VFX_arcane_lance` · `VFX_ember_nova` · `VFX_glacial_barrage`
   - `/mm mobs spawn VFX_Carrier` (CARRIER 보스: 금 간 코어 + 회전 빛 고리 + halo, 체력 66%·33%에서 페이즈 전환(화면 플래시·충격파), 10초마다 빛기둥)
6. 리소스팩은 **`UMVFX` 하나**만 켜면 됩니다. `copy_resourcepack.bat`이 BetterModel 모델 팩과 VFX_Glow(화면 플래시·1인칭 시전 팔)를 합쳐 `resourcepacks\UMVFX` 폴더로 만들고, 예전에 나눠져 있던 팩(VFX_Models*.zip, VFX_Glow*)은 `resourcepacks_old`로 옮깁니다
7. 저장소에서 고친 파일을 이미 설치된 테스트 서버(`..\..\vfx-server`)에 반영할 때는 `server\sync_to_server.bat` 실행 후 서버 콘솔에서 `bettermodel reload`, `mm reload`

BetterModel 설정(server/plugins/BetterModel/config.yml)은 저장소의 파일을 그대로 쓰세요. follow-mob-invisibility: false가 아니면 투명한 운반용 몹에 붙은 모델까지 안 보이고, 2.2.0은 indicator.progress_bar: true일 때 게임 안에서 /bettermodel reload하면 오류가 납니다.

ModelEngine 4를 쓸 때는 웹 앱 내보내기에서 엔진을 ModelEngine으로 바꾸고, 모델을 `plugins/ModelEngine/blueprints/`에 넣은 뒤 `meg reload` 하세요.

## 다시 생성하기

```
node tools/export_presets.js          # 웹 앱 프리셋 → server/plugins/MythicMobs/{Skills,Mobs}
python3 tools/make_placeholder_models.py   # 임시 모델 → server/plugins/BetterModel/models
```

비전 창, 화염 폭발, 빙결 포격은 `server/plugins/BetterModel/models/`의 전용 `.bbmodel`을 사용합니다. Blockbench에서 텍스처와 애니메이션을 편집한 뒤 `node tools/export_presets.js`를 실행하면 웹 미리보기에도 반영됩니다. 실행 중인 테스트 서버에는 새 모델 파일과 해당 `Skills`·`Mobs` YAML을 함께 복사한 뒤 BetterModel과 MythicMobs를 다시 로드하고 클라이언트 리소스팩을 갱신하세요.

## CARRIER 보스

마플 마인크래프트 채널 2026-10-15 생방송(1:06~1:12)의 CARRIER 보스전 연출을 서버용으로 옮긴 것입니다. 모드 없이 동작하며, 마인크래프트 명령어(command 메커닉)를 쓰지 않고 **BetterModel 모델·애니메이션 + MythicMobs 메커닉**만으로 만듭니다.

- `vfx_carrier_core`: 금 간 발광 코어 + halo·뜨거운 중심광·회전 방사광(교차 판이라 어느 각도에서도 둥글게 보임) + 서로 반대로 도는 빛 고리 2개 + 가로 렌즈 플레어. 애니메이션 `idle`(루프), `exposed`(페이즈 전환)
- `vfx_carrier_shock`: 바닥으로 퍼지는 충격파 2겹 (`burst`), 운반 몹 `VFX_CARRIER_SHOCK`
- `vfx_carrier_beam`: 바닥 예고 원 → 빛기둥 낙하 → 착지 충격파 (`strike`), 운반 몹 `VFX_CARRIER_BEAM`
- 페이즈 전환(체력 66%·33%): 코어 노출 애니메이션, 화면 플래시(`sendtitle` + 리소스팩 `VFX_Glow`의 U+E000 글리프), 짧은 암전(`potion`), 충격파
- 모델 3종과 VFX_Glow는 `python3 tools/make_carrier_model.py`(numpy, Pillow)로 다시 생성

## 대규모 섬멸 마법

`VFX_annihilation`은 바닥 마법진, 높이별 마법진 3층, 기울어진 룬 고리 2개, 청백색 광기둥과 빛 커튼을 재생합니다. 2초간 충전한 뒤 최대 높이 약 72블록의 광기둥이 떨어지고, 착지점 반경 24블록 안에서 MythicMobs가 플레이어와 동물로 분류하지 않는 생명체에게 피해 40을 한 번 줍니다.

1. 저장소에서 `server\sync_to_server.bat`를 실행합니다.
2. 서버 콘솔에서 `bettermodel reload`, 모델 불러오기가 끝나면 `mm reload`를 실행합니다. 콘솔에서 성공한 모델 수와 오류 여부를 확인합니다.
3. `server\copy_resourcepack.bat`를 실행합니다. 게임에서 `VFX_Models`와 `VFX_Glow_HQ`를 켜고 **F3+T**로 새로고침합니다.
4. 넓은 곳에서 `/mm test cast VFX_annihilation`을 실행하거나, 콘솔에서 `mm mobs spawn VFX_ANNIHILATION_FX 1 vfx_world,0,120,10`으로 테스트합니다. 두 경로 모두 광역 피해가 발동합니다.

모델을 다시 생성하려면 numpy와 Pillow가 설치된 Python에서 `python tools/make_annihilation_model.py`를 실행합니다. 시전·발사·소멸 단계는 모델의 `cast`, `fire`, `fade` 애니메이션과 MythicMobs 스킬의 틱 간격으로 맞춥니다.
## 1인칭 시전 팔 (UmvfxCaster 플러그인)

시전 아이템을 들고 **우클릭을 누르고 있으면** 1인칭 화면에서 팔에 룬 팔찌 2개가 손목부터 감기고 손바닥 앞에 마법진이 펼쳐집니다. **손을 떼면** 충전량만큼 MythicMobs 스킬이 발동합니다.

- 애니메이션은 리소스팩 아이템 모델(`VFX_Glow`의 `umvfx:arcane_arm`, 1.21.4 `use_duration` 9단계 + 회전 애니메이션 텍스처)이라 내 화면에 딱 붙어 끊김이 없습니다. 생성기 `python3 tools/make_arcane_arm.py`
- 플러그인 `plugin/UmvfxCaster` (빌드 결과 `server/plugins_custom/UmvfxCaster-*.jar`, `sync_to_server.bat`가 서버로 복사): 손 뗌 감지 → `castSkill(player, skill, 충전비율)`, 차징 중 액션바 게이지와 소리, 재사용 대기
- 아이템 지급: `/umvfx give arcane` · 설정: `plugins/UmvfxCaster/config.yml` (스킬·충전 시간·쿨다운) · `/umvfx reload`
- 1인칭 팔 위치가 어긋나면 `tools/make_arcane_arm.py`의 `DISPLAY['firstperson_righthand']` 값만 조정

## 청류검 (Tide Blade) 검술 10종

푸른 물·번개 검기 10동작. 동작마다 레이어(본)를 나눠 **glow(번짐) · body(검기 본체) · core(칼날 선) · wisp 2겹(뒤따르는 잔류 줄기) · foam(물보라)** 가 시간차를 두고 휘감기고, 번개 동작은 변형 2종을 번갈아 켜서 깜빡입니다. 명령어 없이 BetterModel + MythicMobs만 사용합니다.

| 스킬 | 동작 |
|---|---|
| `VFX_tide_crescent` | 초승달 내려베기 |
| `VFX_tide_thunder_fan` | 번개 부채 베기 (번개 5줄기) |
| `VFX_tide_rising_wave` | 물결 올려베기 + 발밑 회오리 |
| `VFX_tide_pierce` | 관통 찌르기 (칼끝 차징 → 나선 줄기 → 끝 섬광) |
| `VFX_tide_whirl` | 수평 회전베기 (회오리 2겹) |
| `VFX_tide_storm_whirl` | 뇌운 회전베기 (기울어진 회오리 + 머리 위 번개) |
| `VFX_tide_vortex` | 원형 소용돌이 (정면 3겹, 속도·방향 다름) |
| `VFX_tide_low_sweep` | 하단 쓸어베기 + 물보라 |
| `VFX_tide_thunder_drop` | 번개 내려찍기 + 바닥 충격 고리 |
| `VFX_tide_upper` | 물보라 올려베기 (바닥에서 솟는 물보라 벽) |
| `VFX_tide_combo` | 10동작 연속 시연 |

모델은 `python3 tools/make_tide_blade.py`로 다시 생성합니다.
