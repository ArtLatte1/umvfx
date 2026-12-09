# 작업 기록 (Claude · ChatGPT/Codex 공용, 맨 위가 최신)

형식: `- [날짜 시각] [Claude|Codex] 진행 중/완료 — 무엇 · 바뀐 파일 · 테스트 명령 · 남은 문제`
"진행 중"인 영역은 상대가 건드리지 않습니다. 끝나면 "완료"로 바꾸고 push.

- [2026-12-08 00:30] [Claude] 완료 — 사용자 제공 화염 뇌전 대검(FlameLightningBlade) 적용: 없던 스킬 `FlameLightningSlash` 제작(황금 3서클 마법진·교차 베기·관통 참격파·넉백, `tools/make_flame_lightning.py`), Items 폴더 동기화 추가, **UmvfxCaster에 item-skills(MythicMobs 아이템 우클릭 → 스킬) 추가** — Crucible 없이 아이템 스킬. 플러그인 jar 교체라 서버 재시작 필요
- [2026-12-08 00:40] [Claude] 완료 — 마법 7종 재제작 (비전 창·서리 파동·영혼 베기·번개 / 불꽃 폭발·빙결 연사 / 대규모 섬멸): 서클 기준 + E 마법진 + spritefx 픽셀 플립북. `tools/make_spells_v2.py`, `tools/bbm.py`, `tools/flipbook.py`, `vfx_specs/`, `Mobs/vfx_spells_v2.yml`, 스킬 7개 덮어씀. 옛 `VFX_ANNIHILATION_FX`는 빈 몹으로. AGENTS.md 12장
- [2026-12-08 00:05] [Claude] 완료 — 외부 스킬 16개를 `.claude/skills/`에 추가 (spritefx, game-vfx, vfx-realtime, pixel-art(-sprites), pixel-art-animator, sprite-forge, blockbench-* 9개). 출처·라이선스·주의: `.claude/skills/THIRD_PARTY.md`, AGENTS.md 11장
- [2026-12-07 23:55] [Claude] 완료 — 마법진 E 스타일 확정(픽셀 + 빛 판) · `circle_lib.e_circle/e_glow/quantize_alpha` · 1서클 캐스트, 마나 스트림, 검우, 비전 돔 마법진 교체 · AGENTS.md 10장 규칙 갱신
- [2026-12-07 23:40] [Claude] 완료 — 1서클 투사체 재작업 (불꽃탄 `VFX_fireball`, 공허탄 `VFX_void_orb`): 화면 앞 1서클 픽셀 마법진 0.25초 → projectile{bulletType=MOB} 탄환 몹에 픽셀 모델 → 착탄 폭발. `tools/make_c1_projectiles.py`, `Mobs/vfx_c1.yml`. 픽셀 마법진 렌더러 `circle_lib.pixel_circle_image` 추가 (스타일 확정 전)
- [2026-12-07 23:15] [Claude] 완료 — 마법 서클 체계(1~5서클) · `AGENTS.md` 10장, `tools/circle_lib.py`(서클별 공용 마법진), `Skills/vfx_circles.yml`(VFX_C<N>_ 별칭). 방출형 규칙: 화면 앞 작은 서클 마법진에서 방출 → 마나 스트림에 적용. **Codex: 본인 마법들 분류해서 vfx_circles.yml에 추가해 주세요**
- [2026-12-07 23:00] [Claude] 완료 — 검우 2차 수정: 하늘 마법진 8블록·검은 마법진 높이에서 출발, 마법진 2배, 시전 시 마법진이 시계방향으로 그려지는 단계(reveal), 검 부서질 때 결정 조각·바닥 충격파 추가
- [2026-12-07 22:50] [Claude] 완료 — 검우 수정: 반경 2배(약 4블록), 하늘 마법진 12블록, 검 30자루(갸름하게), 꽂힌 뒤 손잡이부터 빛가루로 흩어짐, 시전 약 7초, 마법진은 바깥부터 깎이는 단계 텍스처로 소멸 (BetterModel은 투명도 키프레임이 없어 단계 텍스처 교체 방식)
- [2026-12-07 22:30] [Claude] 완료 — 사용자 피드백으로 재작업. 마나 스트림: 앞으로 뻗어 나가는 광선 + 머리(position) + 지나갈 때 열리는 룬 마법진 5개 + 발사 마법진. 검우: @TargetLocation 지점 위 하늘 마법진에서 검 64자루 수직 낙하(본 16개 재사용) + 거대 검, 피해는 운반 몹이 지점 기준으로 (`VFX_sword_rain_zone`)
- [2026-12-07 21:55] [Claude] 완료 — 검우 (Sword Rain) · `tools/make_sword_rain.py`, `vfx_sword_rain.bbmodel`, `Skills/Mobs vfx_sword_rain.yml` · `/mm test cast VFX_sword_rain` · 검 낙하는 기울인 본 안에서 position 키프레임(로컬 Y)으로 처리, 인게임 방향 확인 필요
- [2026-12-07 21:30] [Claude] 완료 — MagicSpells 4.0-Beta-17 jar를 Modrinth에서 받아 `vfx-server/plugins`에 넣음 (해시 확인). 서버 재시작 필요
- [2026-12-07 16:00] [Claude] 완료 — 마나 스트림 (Mana Stream) · `tools/make_mana_stream.py`, `vfx_mana_stream.bbmodel`, `Skills/Mobs vfx_mana.yml` · `/mm test cast VFX_mana_stream` · 광선 방향(앞=-Z) 인게임 확인 필요. 참고: Z축 세로판('yz')은 동쪽 면 UV를 뒤집어야 양쪽에서 같은 방향으로 보임 (청류검 pierce는 아직 미적용)
- [2026-12-07 15:50] [Claude] 완료 — 쉐이더 태양 축소 (원반 44%→26%, 후광 약하게) · `tools/make_atmosphere_sun.py` → `UMVFX_Atmosphere/.../sun.png`
- [2026-12-07 15:45] [Claude] 완료 — 전체 재적용: sync_to_server(스킬·모델·플러그인 jar·VFX_Glow) + 통합 UMVFX 팩 재빌드. 클라이언트 리소스팩은 UMVFX 하나만 사용 (구버전 팩 없음) · MagicSpells jar는 서버에 없음
- [2026-12-07 15:35] [Claude] 완료 — 공동 작업 규칙 추가 · `AGENTS.md` 0장, `CLAUDE.md`, `WORKLOG.md`
- [2026-12-07 15:15] [Claude] 완료 — 비전 돔 (Arcane Dome) · `tools/make_arcane_dome.py`, `vfx_arcane_dome.bbmodel`, `Skills/Mobs vfx_arcane.yml` · `/mm test cast VFX_arcane_dome` · 크기·밝기 인게임 확인 필요
- [2026-12-07 15:00] [Claude] 완료 — 코어 쉐이더 분위기 팩 · `server/resourcepack/UMVFX_Atmosphere/`, `build_resourcepack.ps1` · F3+T, 그래픽 '최상!' · 스크린샷 보고 조정 예정
- [2026-12-07] [Codex] 확인 필요 — Prism Greatsword / KeeperVault / astral-magic 작업이 PC에 **커밋 안 된 상태**로 있음 (`plugin/PrismCombat`, `plugin/KeeperVault`, `vfx_prism_combat.yml` 등). 이어서 할 때 커밋·push 해 주세요.
- [2026-12-07] [Codex] 완료 — Ember Requiem, Polish Ember Requiem + MagicSpells, Prism Greatsword 콤보 (PC 로컬 커밋, 아직 push 안 됨)
