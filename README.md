# 🕕 6시 칼퇴 (Leave at Six)

> 16:00 – 18:00, 갑툭튀 요청을 막고 **정시 퇴근**을 지켜라. 하루 3분, 한국 오피스 캘린더 방어 퍼즐.

**Play now → https://zciop.github.io/leave-at-six/**

## 게임 소개 (KR)

`6시 칼퇴`는 월요일부터 금요일까지, 16시~18시 캘린더에 쏟아지는 요청을 방어하며 **18:00 칼퇴**를 사수하는 싱글 플레이 퍼즐 게임입니다. 설치도, 로그인도, 외부 폰트도 필요 없습니다. `index.html` 하나로 동작합니다.

### 플레이 방법
1. **방어 블록 배치** — `집중근무`(1칸) · `외근`(2칸) · `병원예약`(1칸) 카드를 고르고 슬롯을 눌러 배치. 블록이 덮은 시간의 요청은 자동 방어(+200, 눈치 +2).
2. **요청 처리** — 남은 요청을 고르고 세 가지 중 하나를 선택
   - **거절** 눈치 −12(중요 요청 −18), +150점. 반복하면 눈치가 0이 되어 야근 확정.
   - **내일 이월** 눈치 −5, +80점. 이월한 요청은 다음 날 같은 시간에 다시 옵니다. (금요일은 이월 불가)
   - **묶기** 대기 요청 2개를 선택. 눈치 +5, 콤보 ×1마다 120점(×콤보).
3. **금요일 18:00** — 5일을 모두 버티면 칼퇴 엔딩. 눈치 85 이상은 18:00 정시, 낮을수록 퇴근 시각이 밀립니다.
4. **기록** — 최고 점수와 요일별 클리어는 `localStorage`에 저장됩니다. 결과 화면의 `한 줄 복사 📋`로 점수를 공유하세요.

### 요청 카드 예시
`잠깐만요 15분` · `팀장님 급한 보고` · `동기 커피챗` · `타부서 싱크` · `금요일 17:40 질문` …

## About (EN)

`Leave at Six` is a small single-file browser puzzle game about protecting your calendar between 16:00 and 18:00 so you can leave work on time. Five weekdays, escalating ambushes, three defensive block cards (deep focus, off-site, clinic), and three ways to answer a request: **reject** (costs your "눈치" / social-awareness gauge), **defer to tomorrow** (it comes back the next day), or **bundle two requests** for combo points.

### How to play
1. Pick a **defense card** (`집중근무` 1 slot, `외근` 2 slots, `병원예약` 1 slot) and tap a time slot to place it — any request under a block is auto-defended.
2. Select a pending **request** and choose **Reject**, **Defer to tomorrow**, or **Bundle** (select two requests; combo multiplier).
3. Clear all requests to end the day. Reach 0 on the gauge and you're stuck at work.
4. Survive Monday–Friday for the perfect on-time exit. Best score and cleared days are saved in `localStorage`.

### Tech
- Single static `index.html`, vanilla JS, no build step, no external fonts, CDN, or network requests.
- Responsive: desktop 1440×900 and mobile 390×844.
- Zero console errors; runs from any static host (GitHub Pages included via `.github/workflows/pages.yml`).

## License

MIT © 2026 zciop — see [LICENSE](LICENSE).
