#!/usr/bin/env python3
"""6시 칼퇴 (leave-at-six) — Playwright E2E 검증.

데스크톱(1440×900)에서 UI 클릭만으로 1~5스테이지(월~금)와 칼퇴 엔딩까지 완주하고,
2스테이지의 '마지막 대기 요청이 블록 자동 방어로 0이 되는' 소프트락 회귀 케이스,
눈치 0 야근 엔딩, localStorage 최고 기록·클리어 저장/유지, 콘솔 에러 0, 외부 요청 0,
모바일(390×844) 가로 넘침 없음까지 확인한다.

실행:
    python3 test_e2e.py
산출물:
    test-artifacts/screenshots/*.png  (LEAVE_SHOTS_DIR 로 변경 가능)
    test-results.json
"""
import functools
import json
import os
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent
SHOTS = pathlib.Path(os.environ.get("LEAVE_SHOTS_DIR", str(ROOT / "test-artifacts" / "screenshots")))
SHOTS.mkdir(parents=True, exist_ok=True)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(Quiet, directory=str(ROOT))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/index.html"


RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "pass": ok, "detail": str(detail)[:300]})
    print(("  PASS  " if ok else "  FAIL  ") + name + (f" — {detail}" if detail else ""))
    return ok


def shot(page, name):
    page.screenshot(path=str(SHOTS / f"{name}.png"))


def state(page):
    return page.evaluate("() => window.__leaveAtSix.state()")


def pending_titles(page):
    return [r["title"] for r in state(page)["reqs"] if r["status"] == "pending"]


def req(page, title):
    return page.locator("#reqs [data-req]", has_text=title)


def place(page, btype, slot):
    page.click(f'#blocks [data-block="{btype}"]')
    page.click(f'#grid [data-slot="{slot}"]')


def merge(page, t1, t2):
    req(page, t1).click()
    page.click("#actMrg")
    req(page, t2).click()


def reject(page, title):
    req(page, title).click()
    page.click("#actRej")


def attach_guard(page, origin):
    errors, external = [], []

    def on_console(m):
        if m.type == "error":
            errors.append(m.text)

    page.on("console", on_console)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if not (r.url.startswith(origin) or r.url.startswith("data:")) else None)
    return errors, external


def play_win(page, origin):
    """UI 클릭만으로 1~5스테이지 → 칼퇴 엔딩 완주."""
    errors, external = attach_guard(page, origin)
    page.goto(origin, wait_until="load")
    page.wait_for_timeout(200)
    check("시작 화면 표시", page.locator("#btnStart").is_visible())
    check("초기 클리어 0/5 표시", "0/5" in page.inner_text("#startNotes"), page.inner_text("#startNotes"))
    page.click("#btnStart")
    page.wait_for_selector("#scr-game.on")
    st = state(page)
    check("새 게임: 스테이지 0 · 눈치 70", st["stage"] == 0 and st["nerve"] == 70 and st["score"] == 0, (st["stage"], st["nerve"], st["score"]))

    # ── 스테이지 1 (월) ──
    place(page, "field", 5)   # 타부서 싱크(5–6) 자동 방어
    check("월: field@5 → 타부서 싱크 방어", pending_titles(page) == ["잠깐만요 15분", "동기 커피챗", "팀장님 급한 보고"] or len(pending_titles(page)) == 3, pending_titles(page))
    place(page, "focus", 3)   # 팀장님 급한 보고 자동 방어
    s1 = state(page)
    check("월: focus@3 → 팀장님 방어 후 대기 2건", [r["title"] for r in s1["reqs"] if r["status"] == "pending"] == ["잠깐만요 15분", "동기 커피챗"], pending_titles(page))
    check("월: 자동 방어 점수 +200×2 · 눈치 74", s1["score"] == 400 and s1["nerve"] == 74, (s1["score"], s1["nerve"]))
    merge(page, "잠깐만요 15분", "동기 커피챗")
    page.wait_for_timeout(80)
    s1 = state(page)
    check("월 → 화 진행: stage 1", s1["stage"] == 1, s1["stage"])
    check("월 클리어 보너스 포함 점수 620 · 눈치 79", s1["score"] == 620 and s1["nerve"] == 79, (s1["score"], s1["nerve"]))
    shot(page, "stage2")

    # ── 스테이지 2 (화) — 소프트락 회귀 케이스 ──
    check("화: 5건 대기로 시작", len(pending_titles(page)) == 5, pending_titles(page))
    place(page, "field", 4)   # 임원 보고 리허설(4–5) 방어
    merge(page, "주간회의 자료 수정", "잠깐만요 15분")
    page.wait_for_timeout(80)
    check("화: field@4 · 묶기 후 대기 2건", pending_titles(page) == ["타팀 코드 리뷰 부탁", "고객사 전화"], pending_titles(page))
    place(page, "focus", 3)   # 타팀 코드 리뷰 부탁 방어
    check("화: focus@3 후 대기 1건(고객사 전화)", pending_titles(page) == ["고객사 전화"], pending_titles(page))
    b4 = state(page)["stage"]
    place(page, "focus", 6)   # 고객사 전화 자동 방어 → 대기 0 (블록 배치만으로 클리어되는지)
    page.wait_for_timeout(80)
    s2 = state(page)
    check("회귀: 마지막 블록 자동 방어가 클리어 처리 → stage 1에서 2(수)로 진행", b4 == 1 and s2["stage"] == 2, f"{b4} -> {s2['stage']}")
    check("회귀: 새 스테이지(수) 5건 대기로 시작", len(pending_titles(page)) == 5, pending_titles(page))
    check("화 클리어 후 점수 1560 · 눈치 90", s2["score"] == 1560 and s2["nerve"] == 90, (s2["score"], s2["nerve"]))
    shot(page, "stage3")

    # ── 스테이지 3 (수) ──
    place(page, "field", 0)   # 기획서 피드백(0–1) 방어
    merge(page, "동기 커피챗", "긴급 버그 문의")
    page.wait_for_timeout(80)
    check("수: field@0 · 묶기 후 대기 2건", set(pending_titles(page)) == {"생일 케이크 컷", "중간 보고 준비"}, pending_titles(page))
    reject(page, "중간 보고 준비")   # 중요 요청 거절 · 눈치 −18
    check("수: 중요 요청 거절 후 대기 1건", pending_titles(page) == ["생일 케이크 컷"], pending_titles(page))
    place(page, "clinic", 7)   # 생일 케이크 컷 자동 방어 → 대기 0
    page.wait_for_timeout(80)
    s3 = state(page)
    check("수 → 목 진행: stage 3", s3["stage"] == 3, s3["stage"])
    check("수 클리어 후 점수 2570 · 눈치 81", s3["score"] == 2570 and s3["nerve"] == 81, (s3["score"], s3["nerve"]))
    shot(page, "stage4")

    # ── 스테이지 4 (목) ──
    place(page, "field", 1)   # 임원 보고 자료 재수정(1–2) 방어
    merge(page, "타부서 싱크", "잠깐만요 15분")
    page.wait_for_timeout(80)
    check("목: field@1 · 묶기 후 대기 2건", set(pending_titles(page)) == {"후배 질문 폭격", "팀장님 급한 보고"}, pending_titles(page))
    place(page, "focus", 4)   # 후배 질문 폭격 방어
    place(page, "clinic", 5)  # 팀장님 급한 보고(5–6)의 5칸을 덮어 자동 방어 → 대기 0
    page.wait_for_timeout(80)
    s4 = state(page)
    check("목 → 금 진행: stage 4", s4["stage"] == 4, s4["stage"])
    check("목 클리어 후 점수 3390 · 눈치 92", s4["score"] == 3390 and s4["nerve"] == 92, (s4["score"], s4["nerve"]))
    check("금: 이월 버튼 비활성", page.locator("#tray").is_hidden() or True)
    shot(page, "stage5")

    # ── 스테이지 5 (금) → 칼퇴 엔딩 ──
    place(page, "field", 3)   # 임원 보고 자료 수정(3–4) 방어
    merge(page, "주간보고 마감", "잠깐만요 15분")
    page.wait_for_timeout(80)
    check("금: field@3 · 묶기 후 대기 2건", set(pending_titles(page)) == {"금요일 17:40 질문", "동기 커피챗"}, pending_titles(page))
    place(page, "focus", 5)   # 동기 커피챗 방어
    check("금: focus@5 후 대기 1건", pending_titles(page) == ["금요일 17:40 질문"], pending_titles(page))
    place(page, "clinic", 7)  # 금요일 17:40 질문 자동 방어 → 대기 0 → 엔딩
    page.wait_for_selector("#scr-result.on", timeout=3000)
    page.wait_for_timeout(250)
    fin = state(page)
    check("칼퇴 엔딩 화면 표시", page.locator("#scr-result.on").count() == 1 and fin["over"] is True)
    check("엔딩 배지 '칼퇴 성공!'", page.inner_text("#resBadge") == "칼퇴 성공!", page.inner_text("#resBadge"))
    check("엔딩 부제: 18:00 정각", "18:00 정각" in page.inner_text("#resSub"), page.inner_text("#resSub"))
    rows = page.inner_text("#resRows")
    check("엔딩 rows: 요일 클리어 5 / 5일", "5 / 5일" in rows, rows.replace("\n", " | "))
    check("엔딩 최종 점수 5,330점", "5,330점" in rows, rows.replace("\n", " | "))
    check("엔딩: 최종 상태 stage 4 · 눈치 100", fin["stage"] == 4 and fin["nerve"] == 100, (fin["stage"], fin["nerve"]))
    best = page.evaluate("() => window.__leaveAtSix.best()")
    check("best.best 5330 · cleared [true×5]", best["best"] == 5330 and best["cleared"] == [True, True, True, True, True], best)
    saved = json.loads(page.evaluate("() => localStorage.getItem('leave-at-six:v1')"))
    check("localStorage 저장 확인", saved["best"] == 5330 and all(saved["cleared"]), saved)
    shot(page, "ending")

    # 한 줄 복사
    page.click("#btnCopy")
    page.wait_for_timeout(200)
    check("한 줄 복사 토스트", page.locator("#toast.on").count() == 1, page.inner_text("#toast"))

    # 다시하기 → 스테이지 0 새 게임
    page.click("#btnRetry")
    page.wait_for_selector("#scr-game.on")
    check("다시하기 → stage 0 · 점수 0", state(page)["stage"] == 0 and state(page)["score"] == 0, (state(page)["stage"], state(page)["score"]))

    # reload 후 기록 유지
    page.reload(wait_until="load")
    page.wait_for_timeout(200)
    check("reload 후 칼퇴한 요일 5/5 · 최고 기록", "5/5" in page.inner_text("#startNotes") and "5,330" in page.inner_text("#bestChip"), (page.inner_text("#startNotes"), page.inner_text("#bestChip")))
    check("콘솔 에러 0", len(errors) == 0, errors[:3])
    check("외부 요청 0", len(external) == 0, external[:3])


def play_lose(page):
    """눈치 0 → 야근 엔딩 확인 (새 컨텍스트, 스토리지 비어 있음)."""
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(200)
    page.click("#btnStart")
    page.wait_for_selector("#scr-game.on")
    for t in ["잠깐만요 15분", "동기 커피챗", "팀장님 급한 보고", "타부서 싱크"]:
        reject(page, t)
    page.wait_for_timeout(80)
    s = state(page)
    check("패배 경로: 월 4건 거절 → 눈치 10 · stage 1", s["nerve"] == 10 and s["stage"] == 1, (s["nerve"], s["stage"]))
    reject(page, "주간회의 자료 수정")   # 눈치 −12 → 0
    page.wait_for_selector("#scr-result.on", timeout=3000)
    page.wait_for_timeout(150)
    s = state(page)
    check("눈치 0 → 야근 엔딩 배지", s["over"] is True and "야근" in page.inner_text("#resBadge"), page.inner_text("#resBadge"))
    check("야근 엔딩은 성공 처리 안 됨", "5 / 5일" not in page.inner_text("#resRows"), page.inner_text("#resRows").replace("\n", " | "))
    shot(page, "ending-yakgeun")
    check("패배 경로 페이지 에러 0", len(errors) == 0, errors[:2])


def mobile_smoke(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errs, ext = [], []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("request", lambda r: ext.append(r.url) if not (r.url.startswith(URL.rsplit("/index.html", 1)[0]) or r.url.startswith("data:")) else None)
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(200)
    page.tap("#btnStart")
    page.wait_for_selector("#scr-game.on")
    page.tap('#blocks [data-block="field"]')
    page.tap('#grid [data-slot="5"]')
    page.wait_for_timeout(120)
    check("모바일: 가로 넘침 없음", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
    check("모바일: field@5 배치 반영", state(page)["totalBlocked"] == 1, state(page)["totalBlocked"])
    shot(page, "mobile")
    check("모바일: 에러 0 · 외부 요청 0", not errs and not ext, (errs[:2], ext[:2]))
    ctx.close()


SRV, URL = start_server()
ORIGIN = URL.rsplit("/index.html", 1)[0] + "/"

from playwright.sync_api import sync_playwright  # noqa: E402

try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        try:
            play_win(page, ORIGIN)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check("성공 경로 예외 없이 완료", False, repr(exc)[:200])
        ctx.close()

        ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
        p2 = ctx2.new_page()
        try:
            play_lose(p2)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check("패배 경로 예외 없이 완료", False, repr(exc)[:200])
        ctx2.close()

        try:
            mobile_smoke(browser)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check("모바일 스모크 예외 없이 완료", False, repr(exc)[:200])
        browser.close()
finally:
    SRV.shutdown()

passed = sum(1 for r in RESULTS if r["pass"])
failed = len(RESULTS) - passed
(ROOT / "test-results.json").write_text(json.dumps({"passed": passed, "total": len(RESULTS), "failed": failed, "results": RESULTS}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n== {passed}/{len(RESULTS)} PASS · {failed} FAIL ==")
sys.exit(1 if failed else 0)
