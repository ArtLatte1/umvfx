# umvfx

마인크래프트 스킬 VFX·스킬 모션 실험 도구. **MythicMobs 5 + ModelEngine 4** 기반 스킬을 웹에서 미리 보고 YAML로 내보냅니다.

## 구성

| 폴더 | 내용 |
|---|---|
| `web/index.html` | VFX 스킬 실험실 (브라우저에서 바로 열기). 3D 무대, 시전→차징→발사→피격 타임라인, 모델·파티클 레이어 편집, `.bbmodel` 미리보기, MythicMobs/ModelEngine YAML 내보내기 |
| `server/` | Paper 1.21.4 테스트 서버 설정과 프리셋 스킬 5개 (화염구, 번개 일격, 영혼 검기, 서리 충격파, 공허 구체), 허수아비 몹, 임시 모델 11개 |
| `tools/` | 프리셋 스킬 재생성(`export_presets.js`), 임시 모델 생성(`make_placeholder_models.py`) |

## 테스트 서버 사용법

jar 파일은 저장소에 포함하지 않습니다. 직접 받아서 넣으세요.

1. `server/`에 Paper 1.21.4 jar(`paper-1.21.4-232.jar`), `server/plugins/`에 MythicMobs 5.13.0, ModelEngine 4 jar 넣기
2. `server/eula.txt`에 `eula=true` 작성 ([Minecraft EULA](https://aka.ms/MinecraftEULA) 동의)
3. `start.bat` 실행 → 콘솔에서 `op 닉네임`, `meg reload`
4. `copy_resourcepack.bat` 실행 → 리소스팩에서 VFX_ModelEngine 켜기
5. 1.21.4로 `localhost` 접속 후
   - `/mm mobs spawn VFX_Dummy` (허수아비, 약 8칸 떨어져서 바라보기)
   - `/mm test cast VFX_fireball` · `VFX_thunder` · `VFX_soul_slash` · `VFX_frost_wave` · `VFX_void_orb`

## 다시 생성하기

```
node tools/export_presets.js          # 웹 앱 프리셋 → server/plugins/MythicMobs/{Skills,Mobs}
python3 tools/make_placeholder_models.py   # 임시 모델 → server/plugins/ModelEngine/blueprints
```

`blueprints`의 모델은 확인용 임시 모델입니다. 같은 이름의 진짜 모델로 바꾸면 스킬 파일은 그대로 적용됩니다.
