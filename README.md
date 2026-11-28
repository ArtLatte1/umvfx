# umvfx

마인크래프트 스킬 VFX·스킬 모션 실험 도구. **MythicMobs 5 + BetterModel(무료) 또는 ModelEngine 4** 기반 스킬을 웹에서 미리 보고 YAML로 내보냅니다.

## 구성

| 폴더 | 내용 |
|---|---|
| `web/index.html` | VFX 스킬 실험실 (브라우저에서 바로 열기). 3D 무대, 시전→차징→발사→피격 타임라인, 모델·파티클 레이어 편집, `.bbmodel` 미리보기, MythicMobs/ModelEngine YAML 내보내기 |
| `server/` | Paper 1.21.4 테스트 서버 설정과 프리셋 스킬 8개 (화염구, 번개 일격, 영혼 검기, 서리 충격파, 공허 구체, 비전 창, 화염 폭발, 빙결 포격), 허수아비 몹, 전용 스킬 모델 3개와 임시 모델 11개 (`plugins/BetterModel/models`) |
| `tools/` | 프리셋 스킬 재생성(`export_presets.js`), 임시 모델 생성(`make_placeholder_models.py`) |

## 바닐라 스킬 · 천공 섬멸진

자바판 1.21.4에서 동작하는 데이터팩입니다. `server/datapacks/umvfx_annihilation` 폴더를 대상 월드의 `datapacks` 폴더에 복사한 뒤 `/reload`를 실행하세요. 기본 서버라면 보통 `server/world/datapacks`입니다.

먼저 마법이 떨어질 바닥 위치를 지정하고, 약 35블록 떨어져서 보세요.

| 명령 | 동작 |
|---|---|
| `/execute positioned <x> <y> <z> run function umvfx:annihilation/preview` | 마법진, 청백색 광기둥, 충격파와 효과음을 재생합니다. |
| `/execute positioned <x> <y> <z> run function umvfx:annihilation/cast` | 같은 연출을 재생하고, 발사 순간 중심 반경 24블록 안의 지정된 적대 몹에 마법 피해 40을 한 번 줍니다. |

바닥 마법진은 지름 56블록, 공중 마법진은 지상 12·28·49블록, 광기둥은 높이 72블록입니다. 충격파는 반경 34블록까지 퍼지며, 지형과 플레이어는 피해를 받지 않습니다. 기본 파티클과 디스플레이 엔티티로 재생하므로 플러그인, 외부 셰이더, 리소스팩 없이 적용할 수 있습니다.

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

BetterModel 설정(server/plugins/BetterModel/config.yml)은 저장소의 파일을 그대로 쓰세요. follow-mob-invisibility: false가 아니면 투명한 운반용 몹에 붙은 모델까지 안 보이고, 2.2.0은 indicator.progress_bar: true일 때 게임 안에서 /bettermodel reload하면 오류가 납니다.

ModelEngine 4를 쓸 때는 웹 앱 내보내기에서 엔진을 ModelEngine으로 바꾸고, 모델을 `plugins/ModelEngine/blueprints/`에 넣은 뒤 `meg reload` 하세요.

## 다시 생성하기

```
node tools/export_presets.js          # 웹 앱 프리셋 → server/plugins/MythicMobs/{Skills,Mobs}
python3 tools/make_placeholder_models.py   # 임시 모델 → server/plugins/BetterModel/models
```

비전 창, 화염 폭발, 빙결 포격은 `server/plugins/BetterModel/models/`의 전용 `.bbmodel`을 사용합니다. Blockbench에서 텍스처와 애니메이션을 편집한 뒤 `node tools/export_presets.js`를 실행하면 웹 미리보기에도 반영됩니다. 실행 중인 테스트 서버에는 새 모델 파일과 해당 `Skills`·`Mobs` YAML을 함께 복사한 뒤 BetterModel과 MythicMobs를 다시 로드하고 클라이언트 리소스팩을 갱신하세요.
