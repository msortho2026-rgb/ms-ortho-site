엠에스치과교정과치과의원 홈페이지 소스

- index.html : 홈페이지 한 장 (글 · 디자인 · 버튼이 모두 이 파일 안에 있어요)
- img/       : 홈페이지에 쓰인 사진들
- videos.json : 「진료 영상 · 칼럼」 과 /columns/ 칼럼·영상 목록의 원본 (영상 추가는 이 파일에만)
- scripts/sync_videos.py : videos.json 을 index.html 영상 목록과 columns/index.html 전체 목록에 반영하는 스크립트
  · 사용법은 scripts/README-videos.md 를 보세요.
    (python3 scripts/sync_videos.py 로 실행, python3 scripts/sync_videos.py --check 로 확인)

클로드로 고치실 때
1) 이 폴더(ms-ortho-site)를 컴퓨터에 풀어 둡니다.
2) 클로드에게 이 폴더를 열어 주고 「index.html 에서 ○○ 문구를 △△로 바꿔줘」처럼 말하면 됩니다.
3) 바뀐 화면은 index.html 을 더블클릭하면 크롬에서 바로 볼 수 있어요.

* 지금 인터넷에 올라가 있는 홈페이지(ms-ortho-site.vercel.app)는 버프애드가 계속 관리 · 업데이트하고 있어요.
  직접 고치신 내용을 인터넷에 반영하고 싶으시면 고친 index.html 을 단톡방에 보내 주세요. 저희가 올려 드릴게요.
