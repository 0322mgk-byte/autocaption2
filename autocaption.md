# AutoCaption for DaVinci Resolve Free

SRT 자막 트랙(ST1)을 Text+ 템플릿으로 자동 변환하는 스크립트

- **버전**: v1.0.0
- **호환**: DaVinci Resolve 20.2.3+ (무료 버전 지원)
- **파일**: AutoCaption.py (단일 파일)

---

## 설치 방법

### 1. 스크립트 복사
`AutoCaption.py` 파일을 아래 경로에 복사:
```
%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\
```

### 2. Text+ 템플릿 준비
1. Fusion 페이지에서 Text+ 템플릿 제작
2. Power Bin 또는 Media Pool에 저장
3. 템플릿 내 Text+ 노드 이름을 `Text1`으로 유지 (권장)

---

## 사용 방법

### 실행 순서
1. 타임라인에 SRT 자막을 ST1 트랙에 배치
2. Media Pool에서 Text+ 템플릿이 있는 **폴더 선택** (또는 템플릿 클립 직접 선택)
3. 메뉴: **Workspace > Scripts > Utility > AutoCaption** 실행
4. 콘솔에서 진행 상황 확인
5. 완료! (새 비디오 트랙에 Text+ 클립 생성됨)

### 실행 결과
- 자막 개수만큼 Text+ 클립이 생성됨
- 새 비디오 트랙(최상위)에 자동 배치
- 원본 자막 타임코드와 동일한 위치에 배치
- Fusion API로 텍스트 자동 적용

---

## 설정 변경

`AutoCaption.py` 파일 상단의 설정 섹션에서 수정 가능:

```python
# 자막 트랙 설정
SUBTITLE_TRACK_INDEX = 1  # ST1 자막 트랙 사용

# 비디오 트랙 배치 설정
TARGET_VIDEO_TRACK = "top"  # "top", "new", 또는 트랙 번호
CREATE_NEW_TRACK = True     # 새 트랙 자동 생성

# 템플릿 감지 키워드
TEMPLATE_KEYWORDS = ["text+", "caption", "subtitle", "자막", "title", "text"]

# 출력 설정
VERBOSE_OUTPUT = True   # 상세 출력
SHOW_PROGRESS = True    # 진행 상황 표시
SHOW_STATISTICS = True  # 통계 표시
```

---

## 문제 해결

### "Text+ 템플릿을 찾을 수 없습니다"
- Media Pool에서 템플릿이 있는 폴더를 선택했는지 확인
- 또는 Text+ 클립을 직접 선택 후 실행

### "자막 트랙이 없습니다"
- 타임라인에 ST1 자막 트랙이 있는지 확인
- SRT 파일을 ST1 트랙에 드래그 앤 드롭

### "DaVinci Resolve에 연결할 수 없습니다"
- 반드시 DaVinci Resolve 내부에서 실행해야 함
- Workspace > Scripts 메뉴에서 실행

---

## 주요 기능

- ST1 자막 트랙 자동 읽기
- Text+ 템플릿 자동 검색 (선택된 폴더/클립)
- 새 비디오 트랙에 자동 배치
- Fusion API로 텍스트 자동 적용
- 줄바꿈 문자 자동 정규화
- 무료 버전 완전 지원

---

## 제한사항 (무료 버전)

- UIManager 사용 불가 (콘솔 출력으로 피드백)
- Power Bin API 직접 접근 제한 (사용자가 폴더 선택 필요)
