VFX 테스트 서버 (Paper 1.21.4 + MythicMobs 5.13.0)

1. ModelEngine 4 jar(직접 구매/다운로드)를 plugins 폴더에 넣기
2. start.bat 실행 (처음 한 번은 eula.txt 동의 필요)
3. 서버 콘솔에 입력: op 내닉네임
4. 서버 콘솔에 입력: meg reload   -> 모델 리소스팩 생성
5. copy_resourcepack.bat 실행 -> 마인크래프트 리소스팩 폴더로 복사
6. 런처에서 1.21.4 실행 -> 설정 > 리소스팩에서 VFX_ModelEngine 켜기
7. 멀티플레이 > 직접 연결 > localhost
8. 게임 안에서:
   /mm mobs spawn VFX_Dummy        (허수아비 소환)
   허수아비에서 약 8칸 떨어져 바라보기
   /mm test cast VFX_fireball      (화염구)
   /mm test cast VFX_thunder       (번개 일격)
   /mm test cast VFX_soul_slash    (영혼 검기)
   /mm test cast VFX_frost_wave    (서리 충격파)
   /mm test cast VFX_void_orb      (공허 구체)
   /mm test cast VFX_arcane_lance (비전 창)
   /mm test cast VFX_ember_nova   (화염 폭발, 주변 플레이어 범위 공격)
   /mm test cast VFX_glacial_barrage (빙결 포격)
   /mm mobs spawn VFX_SkillWarden (실전 패턴 확인용 보스)
   /mm mobs spawn VFX_Carrier     (CARRIER 보스, 리소스팩 VFX_Glow도 켜기)

`VFX_SkillWarden`은 새 공격 3종을 주기적으로 사용하는 예시 보스입니다. 스킬 설정은 `plugins/MythicMobs/Mobs/vfx_skill_warden.yml`에서 바꿀 수 있습니다.

모델 폴더의 모델 11개는 확인용 임시 모델입니다. 같은 이름의 진짜 모델로 바꾸면 그대로 적용됩니다.
