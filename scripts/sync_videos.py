#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""videos.json -> index.html 영상 목록 + /columns/ 칼럼·영상 목록 자동 갱신

사용법 (이 저장소 폴더에서 실행)

    python3 scripts/sync_videos.py           # index.html · columns/index.html 목록 다시 만들기
    python3 scripts/sync_videos.py --check   # 바뀔 내용이 있는지만 확인 (파일은 그대로)

videos.json 의 videos 배열에 영상을 추가 · 수정 · 삭제한 뒤 실행하면
1) index.html 의 <!-- VIDEOS_START --> 와 <!-- VIDEOS_END --> 사이(첫 화면 '진료 영상 · 칼럼')
2) columns/index.html 의 세 탭 목록
   - <!-- LATEST_START --> ~ <!-- LATEST_END -->  (최신 칼럼 탭 — HTML/DOM 전문 글)
   - <!-- GUIDES_START --> ~ <!-- GUIDES_END -->  (진료별 가이드 탭 — 고정 HTML 칼럼)
   - <!-- VIDEO_START --> ~ <!-- VIDEO_END -->    (릴스·쇼츠 영상 탭 — 영상 링크 + 외부 블로그 요약)
가 각각 날짜(date) 최신순으로 다시 만들어집니다.

카드 모양(배지 + 제목 + 한 줄 요약 + 작성자·날짜 + 링크)은 항상 같습니다.
작성자 줄은 아래 AUTHOR 값과 각 영상의 date 로 자동으로 만들어집니다.
  예) 대표원장(치과교정과 전문의) · 2026.12.03
링크 문구는 기본 '영상 보러 가기 →' 이고, 항목에 선택 필드 link_label 을 넣으면
그 문구로 바뀝니다. (예: 블로그 칼럼은 "칼럼 읽어 보기 →")

항목 필드
  date (필수)     2026-12-10
  badge (필수)    네이버 블로그 / 유튜브 쇼츠 / 인스타그램 릴스 / 페이스북 릴스
  category (필수) 치과 안내 / 교정치료 QNA / 관리·유지 / 영상 / 다이어리
                  -> /columns/ 목록의 주제 필터 버튼과 카드 태그에 쓰입니다.
  title (필수)    제목
  summary (필수)  한 줄 요약
  url (필수)      원문 주소
  link_label      (선택) 링크 문구
  links           (선택) 같은 카드에 버튼/링크를 2개 이상 나란히 둘 때.
                  [{"label": "유튜브", "url": "https://..."}, {"label": "릴스", "url": "https://..."}]
                  넣으면 url·link_label 대신 이 링크들이 카드 안에 나란히 표시됩니다.
                  (첫 번째 링크가 /columns/ 카드의 대표 링크가 되고, /columns/ 카드에는 링크들이 함께 나옵니다)
  local           (선택) 홈페이지에 같은 글이 있으면 그 주소. 예) /columns/adult-ortho/
                  -> /columns/ 목록 카드는 네이버 블로그 대신 이 주소로 연결합니다(같은 글이 두 번 보이지 않게).
  tab             (선택) /columns/ 어느 탭에 보여 줄지: "latest"(최신 칼럼) / "guide"(진료별 가이드) / "video"(릴스·쇼츠 영상).
                  최신 칼럼 탭은 홈페이지 HTML/DOM 전문 글만, 진료별 가이드 탭은 고정 HTML 칼럼,
                  릴스·쇼츠 영상 탭은 유튜브 쇼츠·인스타 릴스·페이스북 릴스 영상과 아직 HTML로 옮기지 않은
                  외부 블로그 요약 카드를 모읍니다.
                  넣지 않으면 local 이 있거나 url 이 / 로 시작하는 고정 칼럼은 guide, 나머지는 video 로 자동 분류됩니다.
  local_title     (선택) 홈페이지 글의 제목이 다를 때 /columns/ 목록에 보여 줄 제목
  local_summary   (선택) 홈페이지 글의 요약이 다를 때 /columns/ 목록에 보여 줄 요약

"columns_only" 배열 (선택)
  네이버 블로그·유튜브 원문 없이 홈페이지에만 있는 칼럼은 videos 가 아니라 columns_only 에 넣습니다.
  이 항목은 첫 화면 목록에는 나오지 않고 /columns/ 목록에만 나옵니다.
  필드: date, category, title, summary, url(예: /columns/scaling/)

* 목록에는 모든 영상이 HTML 로 들어갑니다. 화면에서 7개부터는 '더보기'로 접히지만
  검색봇(AI 포함)은 자바스크립트 없이도 전체 제목 · 요약 · 링크를 읽을 수 있습니다.
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
ARCHIVE = ROOT / "columns" / "index.html"
DATA = ROOT / "videos.json"

START = "<!-- VIDEOS_START -->"
END = "<!-- VIDEOS_END -->"
L_START = "<!-- LATEST_START -->"
L_END = "<!-- LATEST_END -->"
G_START = "<!-- GUIDES_START -->"
G_END = "<!-- GUIDES_END -->"
V_START = "<!-- VIDEO_START -->"
V_END = "<!-- VIDEO_END -->"
TABS = ("latest", "guide", "video")
REQUIRED = ("badge", "title", "summary", "url", "category")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# /columns/ 목록의 주제 필터. 여기 없는 값이 category 에 들어오면 오류로 알려 줍니다.
CATEGORIES = ("치과 안내", "교정치료 QNA", "관리·유지", "영상", "다이어리")

# 카드마다 표시되는 작성자. 영상·칼럼은 모두 대표원장이 직접 만들었습니다.
AUTHOR = "대표원장(치과교정과 전문의)"

# 링크 문구 기본값. 항목에 link_label 이 있으면 그 값을 씁니다.
DEFAULT_LINK_LABEL = "영상 보러 가기 →"


def fmt_date(value):
    """2026-12-03 -> 2026.12.03 (표시용). 형식이 다르면 받은 그대로 돌려줍니다."""
    date = str(value or "").strip()
    if DATE_RE.match(date):
        return date.replace("-", ".")
    return date


def load_videos(path=DATA):
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"videos.json 을 찾을 수 없습니다: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"videos.json 문법 오류 (줄 {e.lineno}, 칸 {e.colno}): {e.msg}")

    videos = raw.get("videos") if isinstance(raw, dict) else raw
    if not isinstance(videos, list):
        sys.exit('videos.json 은 {"videos": [ ... ]} 형태여야 합니다.')
    columns_only = raw.get("columns_only") or [] if isinstance(raw, dict) else []
    if not isinstance(columns_only, list):
        sys.exit('videos.json 의 "columns_only" 는 [ ... ] 형태여야 합니다.')

    for i, v in enumerate(videos, 1):
        if not isinstance(v, dict):
            sys.exit(f"{i}번째 영상이 객체가 아닙니다.")
        for key in REQUIRED:
            if not str(v.get(key, "")).strip():
                if key == "category":
                    sys.exit(
                        f"{i}번째 영상에 'category' 값이 비어 있습니다. "
                        f"{' / '.join(CATEGORIES)} 중 하나를 넣어 주세요."
                    )
                sys.exit(f"{i}번째 영상에 '{key}' 값이 비어 있습니다.")
        date = str(v.get("date", "")).strip()
        if date and not DATE_RE.match(date):
            sys.exit(f"{i}번째 영상의 date 는 2026-12-05 처럼 적어 주세요: {date!r}")
        if not str(v["url"]).startswith(("http://", "https://")):
            sys.exit(f"{i}번째 영상의 url 이 http(s) 주소가 아닙니다: {v['url']!r}")
        links = v.get("links")
        if links is not None:
            if not isinstance(links, list) or not links:
                sys.exit(f"{i}번째 영상의 'links' 는 [{{\"label\": ..., \"url\": ...}}, ...] 형태의 목록이어야 합니다.")
            for j, link in enumerate(links, 1):
                if not isinstance(link, dict):
                    sys.exit(f"{i}번째 영상의 links {j}번째 항목이 객체가 아닙니다.")
                if not str(link.get("label", "")).strip():
                    sys.exit(f"{i}번째 영상의 links {j}번째 항목에 'label' 값이 비어 있습니다.")
                if not str(link.get("url", "")).startswith(("http://", "https://")):
                    sys.exit(f"{i}번째 영상의 links {j}번째 항목 url 이 http(s) 주소가 아닙니다: {link.get('url')!r}")
        if str(v["category"]).strip() not in CATEGORIES:
            sys.exit(
                f"{i}번째 영상의 category 는 {' / '.join(CATEGORIES)} 중 하나여야 합니다: "
                f"{v['category']!r}"
            )
        tab = str(v.get("tab") or "").strip()
        if tab and tab not in TABS:
            sys.exit(f"{i}번째 영상의 tab 은 {' / '.join(TABS)} 중 하나여야 합니다: {tab!r}")

    for i, v in enumerate(columns_only, 1):
        if not isinstance(v, dict):
            sys.exit(f"columns_only {i}번째 항목이 객체가 아닙니다.")
        for key in ("date", "category", "title", "summary", "url"):
            if not str(v.get(key, "")).strip():
                sys.exit(f"columns_only {i}번째 항목에 '{key}' 값이 비어 있습니다.")
        if not DATE_RE.match(str(v["date"]).strip()):
            sys.exit(f"columns_only {i}번째 항목의 date 는 2026-12-05 처럼 적어 주세요: {v['date']!r}")
        if str(v["category"]).strip() not in CATEGORIES:
            sys.exit(
                f"columns_only {i}번째 항목의 category 는 {' / '.join(CATEGORIES)} 중 하나여야 합니다: "
                f"{v['category']!r}"
            )
        tab = str(v.get("tab") or "").strip()
        if tab and tab not in TABS:
            sys.exit(f"columns_only {i}번째 항목의 tab 은 {' / '.join(TABS)} 중 하나여야 합니다: {tab!r}")

    def latest(items):
        # 날짜 최신순. 날짜가 같으면 videos.json 에 적은 순서를 그대로 둡니다(안정 정렬).
        return sorted(items, key=lambda v: str(v.get("date", "")).strip(), reverse=True)

    return latest(videos), latest(videos + columns_only)


def tab_of(v):
    """/columns/ 탭 분류: "latest"(최신 칼럼) / "guide"(진료별 가이드) / "video"(릴스·쇼츠 영상).

    항목에 tab 이 있으면 그 값을 따르고, 없으면 local 이 있거나 url 이 / 로 시작하는
    고정 칼럼은 guide, 나머지 영상·블로그 글은 video 로 분류합니다.
    """
    tab = str(v.get("tab") or "").strip()
    if tab:
        return tab
    if str(v.get("local") or "").strip() or str(v["url"]).strip().startswith("/"):
        return "guide"
    return "video"


def byline(v):
    """대표원장(치과교정과 전문의) · 2026.12.03"""
    date = str(v.get("date", "")).strip()
    shown = fmt_date(date)
    if not shown:
        return html.escape(AUTHOR)
    return (
        f'{html.escape(AUTHOR)} · '
        f'<time datetime="{html.escape(date, quote=True)}">{html.escape(shown)}</time>'
    )


def link_label(v):
    """항목의 link_label 이 있으면 그 문구, 없으면 기본 '영상 보러 가기 →'"""
    label = str(v.get("link_label") or "").strip()
    return label or DEFAULT_LINK_LABEL


def links_of(v):
    """항목의 links(다중 링크) 목록. 없으면 빈 목록."""
    links = v.get("links")
    if not isinstance(links, list):
        return []
    out = []
    for link in links:
        if isinstance(link, dict) and str(link.get("label", "")).strip() and str(link.get("url", "")).strip():
            out.append((str(link["label"]).strip(), str(link["url"]).strip()))
    return out


def card(v):
    """첫 화면(index.html #videos) 카드"""
    links = links_of(v)
    if links:
        anchor = "".join(
            f'<a class="vlink" href="{html.escape(url, quote=True)}" '
            f'target="_blank" rel="noopener">{html.escape(label)} →</a>'
            for label, url in links
        )
        link_html = f'<div class="vlinks">{anchor}</div>'
    else:
        link_html = (
            f'<a class="vlink" href="{html.escape(str(v["url"]).strip(), quote=True)}" '
            f'target="_blank" rel="noopener">{html.escape(link_label(v))}</a>'
        )
    return (
        '<article class="vcard">'
        f'<div class="vtop"><span class="vbadge">{html.escape(str(v["badge"]).strip())}</span></div>'
        f'<h3>{html.escape(str(v["title"]).strip())}</h3>'
        f'<p class="vsum">{html.escape(str(v["summary"]).strip())}</p>'
        f'<p class="vmeta">{byline(v)}</p>'
        f'{link_html}'
        "</article>"
    )


def archive_card(v):
    """/columns/ 전체 목록 카드. 홈페이지에 같은 글이 있으면(local) 그 글로 연결합니다."""
    url = str(v["url"]).strip()
    local = str(v.get("local") or "").strip()
    if not local and url.startswith("/"):
        local = url
    href = local or url
    title = str(v.get("local_title") or v["title"]).strip()
    summary = str(v.get("local_summary") or v["summary"]).strip()
    cat = str(v["category"]).strip()
    date = str(v.get("date", "")).strip()
    meta = (
        f'<div class="cmeta"><span class="ctag">{html.escape(cat)}</span>'
        f'<time datetime="{html.escape(date, quote=True)}">{html.escape(fmt_date(date))}</time></div>'
    )
    links = links_of(v)
    if links:
        # 다중 링크 카드: 카드 전체를 하나의 <a> 로 두면 링크를 나란히 둘 수 없어 <div> 로 만들고 링크를 각각 둡니다.
        anchor = "".join(
            f'<a class="cmore" href="{html.escape(link_url, quote=True)}" '
            f'target="_blank" rel="noopener">{html.escape(label)} →</a>'
            for label, link_url in links
        )
        return (
            f'<div class="ccard ccard-links" data-cat="{html.escape(cat, quote=True)}">'
            f'{meta}'
            f'<h2 class="ctitle">{html.escape(title)}</h2>'
            f'<p class="csum">{html.escape(summary)}</p>'
            f'<div class="cmore-links">{anchor}</div></div>'
        )
    more = "읽기 →" if local else link_label(v)
    target = "" if local else ' target="_blank" rel="noopener"'
    return (
        f'<a class="ccard" data-cat="{html.escape(cat, quote=True)}" '
        f'href="{html.escape(href, quote=True)}"{target}>'
        f'{meta}'
        f'<h2 class="ctitle">{html.escape(title)}</h2>'
        f'<p class="csum">{html.escape(summary)}</p>'
        f'<span class="cmore">{html.escape(more)}</span></a>'
    )


def block(videos, start=START, end=END, render=card):
    return "\n".join([start] + [render(v) for v in videos] + [end])


def splice(page, new_block, start=START, end=END, name="index.html"):
    if page.count(start) != 1 or page.count(end) != 1:
        sys.exit(
            f"{name} 에서 {start} / {end} 주석을 하나씩 찾지 못했습니다 "
            f"(현재 {page.count(start)}개 / {page.count(end)}개)."
        )
    head, rest = page.split(start, 1)
    _, tail = rest.split(end, 1)
    return head + new_block + tail


def main():
    ap = argparse.ArgumentParser(description="videos.json 으로 index.html · columns/index.html 목록을 갱신합니다.")
    ap.add_argument("--check", action="store_true", help="파일을 고치지 않고 최신 상태인지만 확인")
    args = ap.parse_args()

    videos, archive_videos = load_videos()
    page = INDEX.read_text(encoding="utf-8")
    updated = splice(page, block(videos), START, END, "index.html")

    latest_items = [v for v in archive_videos if tab_of(v) == "latest"]
    guide_items = [v for v in archive_videos if tab_of(v) == "guide"]
    video_items = [v for v in archive_videos if tab_of(v) == "video"]

    archive_page = ""
    archive_updated = ""
    if ARCHIVE.exists():
        archive_page = ARCHIVE.read_text(encoding="utf-8")
        archive_updated = splice(
            archive_page,
            block(latest_items, L_START, L_END, archive_card),
            L_START,
            L_END,
            "columns/index.html",
        )
        archive_updated = splice(
            archive_updated,
            block(guide_items, G_START, G_END, archive_card),
            G_START,
            G_END,
            "columns/index.html",
        )
        archive_updated = splice(
            archive_updated,
            block(video_items, V_START, V_END, archive_card),
            V_START,
            V_END,
            "columns/index.html",
        )

    if args.check:
        ok = True
        if updated == page:
            print(f"OK — index.html 영상 목록이 videos.json 과 같습니다 (영상 {len(videos)}개).")
        else:
            ok = False
            print(f"DIFF — index.html 영상 목록이 videos.json 과 다릅니다 (영상 {len(videos)}개). "
                  "scripts/sync_videos.py 를 실행해 갱신하세요.")
        if ARCHIVE.exists():
            if archive_updated == archive_page:
                print(f"OK — columns/index.html 목록이 videos.json 과 같습니다 "
                      f"(최신 칼럼 {len(latest_items)}개 · 진료별 가이드 {len(guide_items)}개 · "
                      f"릴스·쇼츠 영상 {len(video_items)}개).")
            else:
                ok = False
                print("DIFF — columns/index.html 목록이 videos.json 과 다릅니다. "
                      "scripts/sync_videos.py 를 실행해 갱신하세요.")
        return 0 if ok else 1

    changed = []
    if updated != page:
        INDEX.write_text(updated, encoding="utf-8")
        changed.append("index.html")
    if ARCHIVE.exists() and archive_updated != archive_page:
        ARCHIVE.write_text(archive_updated, encoding="utf-8")
        changed.append("columns/index.html")

    if not changed:
        print(f"변경 없음 — 영상 {len(videos)}개, 목록 그대로입니다.")
        return 0

    print(f"{' · '.join(changed)} 목록을 갱신했습니다 — 첫 화면 {len(videos)}개 · /columns/ 최신 칼럼 {len(latest_items)}개 · 진료별 가이드 {len(guide_items)}개 · 릴스·쇼츠 영상 {len(video_items)}개, 날짜 최신순.")
    for v in videos:
        print(f"  {v.get('date', '(날짜 없음)'):10s}  [{v['category']}] [{v['badge']}] {v['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
