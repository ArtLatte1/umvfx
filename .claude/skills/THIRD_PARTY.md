# 외부 스킬 출처 (2026-12-07 가져옴)

Claude는 `.claude/skills/`를 자동으로 읽습니다. Codex/ChatGPT는 필요할 때 `.claude/skills/<이름>/SKILL.md`를 직접 열어서 따르세요.
모든 스킬은 umvfx 규칙(AGENTS.md)보다 우선하지 않습니다. 충돌하면 AGENTS.md가 이깁니다 (예: ModelEngine 금지, 명령어 금지, 통합 UMVFX 팩, E 스타일 마법진).

| 스킬 | 용도 | 출처 | 라이선스 |
|---|---|---|---|
| spritefx | 픽셀 VFX 효과 시트/플립북 (JSON 사양 → numpy/Pillow 렌더) | github.com/HoangLong256/spritefx | MIT |
| game-vfx | 레이어별 마법 연출 타임라인 설계·검증 | github.com/akillness/jeo-skills (.agent-skills/game-vfx) | MIT |
| vfx-realtime | 실시간 VFX 원칙 (지식형) | github.com/omer-metin/skills-for-antigravity | Apache-2.0 |
| pixel-art, pixel-art-sprites | 도트 원칙·팔레트·디더링·스프라이트 애니메이션 (지식형) | github.com/omer-metin/skills-for-antigravity | Apache-2.0 |
| pixel-art-animator | 스프라이트 프레임 애니메이션 (Aseprite MCP 계열 도구 전제) | github.com/willibrandon/pixel-plugin | MIT |
| sprite-forge | 이미지·영상 → 스프라이트 시트/픽셀 변환 | github.com/tdimino/claude-code-minoan (skills/design-media/sprite-forge) | MIT |
| blockbench-use, -mcp-overview, -modeling, -animation, -texturing, -particles, -flipbook-textures, -new-model | Blockbench MCP로 .bbmodel 열기·수정·애니메이션·스크린샷 | github.com/jasonjgardner/blockbench-mcp-project | Apache-2.0 |
| blockbench-plugins | Blockbench 플러그인 개발 | github.com/jasonjgardner/blockbench-mcp-plugin | GPL-3.0 |

## 주의
- **sprite-forge**: `gen_image.py`, `retro_diffusion.py`, `generate_walk_video.py` 는 유료 외부 이미지 생성 API(fal / RetroDiffusion, API 키 필요)를 부르고, `curl ... | bash` 설치를 안내합니다. **사용자 허락 없이 쓰지 않습니다.** 로컬 스크립트(`video_to_spritesheet.py`, `pixel_art_generator.py`, `image_to_ascii.py`)만 기본 사용.
- **blockbench-*** 스킬은 Blockbench 데스크톱에 MCP 플러그인(https://jasonjgardner.github.io/blockbench-mcp-plugin/mcp.js)을 설치하고, Claude 데스크톱 앱에 MCP 서버로 연결해야 실제 도구가 생깁니다. 연결 전에는 참고 문서로만 씁니다. 우리 모델은 BetterModel용 "Generic Model(free)" 포맷입니다.
- **spritefx**: Python 3.11+, numpy, Pillow, jsonschema 필요 (`python -m fx doctor`). 데모 GIF와 테스트 폴더는 용량 때문에 뺐습니다.
