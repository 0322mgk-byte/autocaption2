#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AutoCaption for DaVinci Resolve Free v1.0.0
===========================================
SRT 자막 트랙(ST1)을 Text+ 템플릿으로 자동 변환하는 스크립트

DaVinci Resolve 20.2.3 Free 버전용
실행: Workspace > Scripts > Utility > AutoCaption

사용법:
1. Power Bin에서 Text+ 템플릿이 있는 폴더 선택 (또는 템플릿 클립 직접 선택)
2. 타임라인에 SRT 자막이 ST1 트랙에 배치되어 있어야 함
3. 스크립트 실행
"""

import sys
import os
import time


# ============================================
# 설정 (CONFIG)
# ============================================

# 자막 트랙 설정
SUBTITLE_TRACK_INDEX = 1  # ST1 자막 트랙 사용

# 비디오 트랙 배치 설정
# 배치 방식: "top" (최상위), "new" (새 트랙), 또는 트랙 번호 (정수)
TARGET_VIDEO_TRACK = "top"
CREATE_NEW_TRACK = True  # 새 트랙 자동 생성 여부

# 템플릿 설정
# Text+ 템플릿 자동 감지 키워드 (클립 이름에 포함)
TEMPLATE_KEYWORDS = ["text+", "caption", "subtitle", "자막", "title", "text"]
CASE_SENSITIVE = False  # 대소문자 구분 안 함

# 에러 처리
STOP_ON_ERROR = False  # True: 첫 에러에서 중단, False: 계속 진행
MAX_RETRIES = 3  # 재시도 횟수

# 출력 설정
VERBOSE_OUTPUT = True  # 상세 출력 모드
SHOW_PROGRESS = True  # 진행 상황 표시
SHOW_STATISTICS = True  # 성공/실패 통계 표시

# 고급 설정
TRY_FUSION_API = True  # Fusion API 접근 시도 (무료 버전에서 제한적)


# ============================================
# 유틸리티 함수
# ============================================

def print_header(title):
    """헤더 출력"""
    print("")
    print("=" * 50)
    print(f"  {title}")
    print("=" * 50)


def print_success(message):
    """성공 메시지 출력"""
    print(f"[OK] {message}")


def print_error(message):
    """에러 메시지 출력"""
    print(f"[ERROR] {message}")


def print_warning(message):
    """경고 메시지 출력"""
    print(f"[WARN] {message}")


def print_info(message):
    """정보 메시지 출력"""
    if VERBOSE_OUTPUT:
        print(f"[INFO] {message}")


def print_progress(current, total, text):
    """진행 상황 출력"""
    text_preview = text[:30] + '...' if len(text) > 30 else text
    print(f"[{current}/{total}] \"{text_preview}\" 변환 중...")


def format_time(seconds):
    """초를 분:초 형식으로 변환"""
    minutes = int(seconds // 60)
    secs = seconds % 60
    return f"{minutes}분 {secs:.1f}초" if minutes > 0 else f"{secs:.1f}초"


def validate_config():
    """설정값 유효성 검증"""
    errors = []

    if not isinstance(SUBTITLE_TRACK_INDEX, int) or SUBTITLE_TRACK_INDEX < 1:
        errors.append("SUBTITLE_TRACK_INDEX는 1 이상의 정수여야 합니다.")

    if not (TARGET_VIDEO_TRACK in ["top", "new"] or isinstance(TARGET_VIDEO_TRACK, int)):
        errors.append("TARGET_VIDEO_TRACK은 'top', 'new', 또는 정수여야 합니다.")

    if errors:
        print("=" * 40)
        print("설정 오류:")
        print("=" * 40)
        for error in errors:
            print(f"   - {error}")
        return False

    return True


# ============================================
# DaVinci Resolve API 연결
# ============================================

def get_resolve():
    """DaVinci Resolve API 연결"""

    # 방법 1: Resolve 내부 스크립트 환경 (bmd 모듈)
    try:
        import bmd
        resolve = bmd.scriptapp("Resolve")
        if resolve:
            return resolve
    except:
        pass

    # 방법 2: fusion 글로벌 변수 (Fusion 스크립트 환경)
    try:
        resolve = fusion.GetResolve()
        if resolve:
            return resolve
    except:
        pass

    # 방법 3: DaVinciResolveScript 모듈
    try:
        import DaVinciResolveScript as dvr
        resolve = dvr.scriptapp("Resolve")
        if resolve:
            return resolve
    except:
        pass

    # 방법 4: 외부 실행 시 - Modules 경로 추가
    try:
        if sys.platform == "win32":
            resolve_script_api = os.path.join(
                os.environ.get("PROGRAMDATA", r"C:\ProgramData"),
                "Blackmagic Design", "DaVinci Resolve", "Support", "Developer", "Scripting", "Modules"
            )
            if os.path.exists(resolve_script_api) and resolve_script_api not in sys.path:
                sys.path.insert(0, resolve_script_api)

            import DaVinciResolveScript as dvr
            return dvr.scriptapp("Resolve")
    except:
        pass

    return None


# ============================================
# 자막 처리 함수
# ============================================

def get_subtitle_items(timeline, track_index=1):
    """자막 트랙에서 모든 아이템을 추출"""
    if not timeline:
        print_error("타임라인이 없습니다.")
        return []

    subtitle_count = timeline.GetTrackCount("subtitle")
    if subtitle_count == 0:
        print_error("자막 트랙이 없습니다.")
        return []

    if track_index > subtitle_count:
        print_error(f"자막 트랙 ST{track_index}가 존재하지 않습니다. (총 {subtitle_count}개 트랙)")
        return []

    items = timeline.GetItemListInTrack("subtitle", track_index)
    if not items:
        print_warning(f"자막 트랙 ST{track_index}에 자막이 없습니다.")
        return []

    print_success(f"자막 트랙 ST{track_index}에서 {len(items)}개의 자막 발견")
    return items


def normalize_line_breaks(text):
    """줄바꿈 문자를 Text+가 인식하는 형식으로 변환"""
    if not text:
        return text

    # 유니코드 줄바꿈 문자들을 표준 \n으로 변환
    # Line Separator (U+2028)
    text = text.replace('\u2028', '\n')
    # Paragraph Separator (U+2029)
    text = text.replace('\u2029', '\n')
    # Next Line (U+0085)
    text = text.replace('\u0085', '\n')
    # Vertical Tab
    text = text.replace('\v', '\n')
    # Form Feed
    text = text.replace('\f', '\n')

    # Windows/Mac 줄바꿈 통일
    text = text.replace('\r\n', '\n')
    text = text.replace('\r', '\n')

    return text


def get_subtitle_text(timeline_item):
    """TimelineItem에서 자막 텍스트와 정보를 추출"""
    if not timeline_item:
        return None

    try:
        name = timeline_item.GetName() or ""
        start_frame = timeline_item.GetStart()
        end_frame = timeline_item.GetEnd()
        duration = timeline_item.GetDuration()

        text = name

        # MediaPoolItem에서 추가 정보 시도
        media_pool_item = timeline_item.GetMediaPoolItem()
        if media_pool_item:
            clip_name = media_pool_item.GetClipProperty("Clip Name")
            if clip_name and clip_name != name:
                text = clip_name

        # 줄바꿈 문자 정규화
        text = normalize_line_breaks(text)

        return {
            "text": text,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "duration": duration
        }
    except Exception as e:
        print_error(f"자막 정보 추출 실패: {str(e)}")
        return None


def get_all_subtitle_data(timeline, track_index=1):
    """자막 트랙의 모든 자막 데이터를 추출"""
    items = get_subtitle_items(timeline, track_index)
    if not items:
        return []

    subtitle_data_list = []
    for i, item in enumerate(items):
        data = get_subtitle_text(item)
        if data:
            data["index"] = i + 1
            subtitle_data_list.append(data)
            if VERBOSE_OUTPUT:
                text_preview = data['text'][:30] + '...' if len(data['text']) > 30 else data['text']
                print_info(f"[자막 {i+1}] 시작: {data['start_frame']} | "
                          f"끝: {data['end_frame']} | "
                          f"길이: {data['duration']} | "
                          f"텍스트: \"{text_preview}\"")

    return subtitle_data_list


# ============================================
# Text+ 템플릿 처리 함수
# ============================================

def is_text_plus_template(clip):
    """클립이 Text+ 템플릿인지 확인"""
    if not clip:
        return False

    try:
        clip_type = clip.GetClipProperty("Type")
        clip_name = clip.GetClipProperty("Clip Name") or ""

        # Fusion Title 또는 Generator 타입 확인
        if clip_type in ["Fusion Title", "Generator", "Fusion Generator"]:
            return True

        # 클립 이름에서 키워드 확인
        name_to_check = clip_name if CASE_SENSITIVE else clip_name.lower()
        for keyword in TEMPLATE_KEYWORDS:
            keyword_to_check = keyword if CASE_SENSITIVE else keyword.lower()
            if keyword_to_check in name_to_check:
                return True

        return False
    except Exception:
        return False


def get_text_plus_template_from_current_folder(media_pool):
    """현재 선택된 폴더에서 Text+ 템플릿 검색"""
    if not media_pool:
        print_error("MediaPool에 접근할 수 없습니다.")
        return None

    current_folder = media_pool.GetCurrentFolder()
    if not current_folder:
        print_error("먼저 Media Pool에서 Text+ 템플릿이 있는 폴더를 선택해주세요.")
        return None

    folder_name = current_folder.GetName()
    print_info(f"현재 선택된 폴더: \"{folder_name}\"")

    clips = current_folder.GetClipList()
    if not clips:
        print_error(f"선택된 폴더 \"{folder_name}\"에 클립이 없습니다.")
        return None

    # Text+ 템플릿 검색
    templates = []
    for clip in clips:
        if is_text_plus_template(clip):
            templates.append(clip)

    if not templates:
        print_error("선택된 폴더에 Text+ 템플릿이 없습니다.")
        print("      Power Bin > Master > AutoCaption 폴더를 선택했는지 확인해주세요.")
        return None

    if len(templates) > 1:
        print_info(f"{len(templates)}개의 Text+ 템플릿 발견")
        print_info(f"첫 번째 템플릿 사용: \"{templates[0].GetClipProperty('Clip Name')}\"")

    template = templates[0]
    print_success(f"Text+ 템플릿 발견: \"{template.GetClipProperty('Clip Name')}\"")
    return template


def get_selected_text_plus_template(media_pool):
    """현재 선택된 클립에서 Text+ 템플릿 확인"""
    if not media_pool:
        return None

    try:
        selected_clips = media_pool.GetSelectedClips()
        if not selected_clips:
            return None

        # 딕셔너리 또는 리스트 처리
        if isinstance(selected_clips, dict):
            clips = list(selected_clips.values())
        else:
            clips = selected_clips

        for clip in clips:
            if is_text_plus_template(clip):
                print_success(f"선택된 Text+ 템플릿 사용: \"{clip.GetClipProperty('Clip Name')}\"")
                return clip

        return None
    except Exception:
        return None


def get_text_plus_template(media_pool):
    """Text+ 템플릿 가져오기 (선택된 클립 또는 폴더에서)"""
    # 방법 1: 직접 선택된 클립 확인
    template = get_selected_text_plus_template(media_pool)
    if template:
        print_info("방법 1: 직접 선택된 Text+ 템플릿 사용")
        return template

    # 방법 2: 현재 폴더에서 검색
    template = get_text_plus_template_from_current_folder(media_pool)
    if template:
        print_info("방법 2: 폴더에서 자동 검색된 템플릿 사용")
        return template

    return None


def validate_text_plus_template(media_pool_item):
    """Text+ 템플릿 유효성 검증"""
    if not media_pool_item:
        return False, "템플릿이 None입니다."

    try:
        clip_name = media_pool_item.GetClipProperty("Clip Name") or "Unknown"
        clip_type = media_pool_item.GetClipProperty("Type") or "Unknown"

        valid_types = ["Fusion Title", "Generator", "Fusion Generator", "Fusion Composition"]
        if clip_type not in valid_types:
            if not is_text_plus_template(media_pool_item):
                return False, f"선택된 클립 \"{clip_name}\"은(는) Fusion Title이 아닙니다. (타입: {clip_type})"

        print_header("템플릿 유효성 검증 완료")
        print(f"  - 이름: {clip_name}")
        print(f"  - 타입: {clip_type}")
        print(f"  - 사용 가능: [OK]")

        return True, ""
    except Exception as e:
        return False, f"템플릿 검증 중 오류: {str(e)}"


# ============================================
# 클립 생성 및 배치 함수
# ============================================

def create_text_clip_from_subtitle(media_pool, timeline, template_item, subtitle_data, target_track_index):
    """자막 데이터를 기반으로 Text+ 클립 생성"""
    try:
        clip_info = {
            "mediaPoolItem": template_item,
            "startFrame": 0,
            "endFrame": subtitle_data["duration"],
            "recordFrame": subtitle_data["start_frame"],
            "trackIndex": target_track_index,
            "mediaType": 1  # 비디오만
        }

        result = media_pool.AppendToTimeline([clip_info])

        if not result:
            return False

        # Fusion API로 텍스트 변경 시도
        if TRY_FUSION_API:
            try:
                track_items = timeline.GetItemListInTrack("video", target_track_index)
                if track_items:
                    for item in reversed(track_items):
                        if item.GetStart() == subtitle_data["start_frame"]:
                            comp = item.GetFusionCompByIndex(1)
                            if comp:
                                text_node = None
                                for node_name in ["Text1", "TextPlus1", "Template", "Text"]:
                                    text_node = comp.FindTool(node_name)
                                    if text_node:
                                        break

                                if text_node:
                                    text_node.SetInput("StyledText", subtitle_data["text"])
                                    print_info(f"Fusion API로 텍스트 설정 완료")
                            break
            except Exception as e:
                print_info(f"Fusion API 접근 제한 (무료 버전): {str(e)}")

        return True
    except Exception as e:
        print_error(f"클립 생성 실패: {str(e)}")
        return False


def place_text_clips_on_timeline(media_pool, timeline, template_item, subtitle_data_list):
    """모든 자막에 대해 Text+ 클립을 생성하고 타임라인에 배치"""
    # 대상 트랙 결정
    video_track_count = timeline.GetTrackCount("video")

    if TARGET_VIDEO_TRACK == "top" or TARGET_VIDEO_TRACK == "new":
        if CREATE_NEW_TRACK:
            target_track_index = video_track_count + 1
            timeline.AddTrack("video")
            print_success(f"새 비디오 트랙 V{target_track_index} 생성")
        else:
            target_track_index = video_track_count
    elif isinstance(TARGET_VIDEO_TRACK, int):
        target_track_index = TARGET_VIDEO_TRACK
    else:
        target_track_index = video_track_count + 1
        timeline.AddTrack("video")

    print_info(f"Text+ 클립 배치 트랙: V{target_track_index}")

    success_count = 0
    failed_list = []
    total = len(subtitle_data_list)

    for subtitle_data in subtitle_data_list:
        if SHOW_PROGRESS:
            print_progress(subtitle_data["index"], total, subtitle_data["text"])

        success = False
        for retry in range(MAX_RETRIES):
            if create_text_clip_from_subtitle(
                media_pool, timeline, template_item, subtitle_data, target_track_index
            ):
                success = True
                break
            time.sleep(0.1)

        if success:
            success_count += 1
            print(f"        -> [OK]")
        else:
            failed_list.append({
                "index": subtitle_data["index"],
                "text": subtitle_data["text"],
                "reason": "클립 생성 실패"
            })
            print(f"        -> [FAILED]")

            if STOP_ON_ERROR:
                print_error("STOP_ON_ERROR가 활성화되어 중단합니다.")
                break

    return success_count, failed_list


# ============================================
# 메인 함수
# ============================================

def print_welcome():
    """시작 메시지 출력"""
    print("")
    print("=" * 50)
    print("      AutoCaption for DaVinci Resolve Free")
    print("                   v1.0.0")
    print("=" * 50)
    print("")
    print("  [사용 전 확인사항]")
    print("  1. Power Bin에서 Text+ 템플릿이 있는")
    print("     폴더를 선택했는지 확인")
    print("  2. 또는 Text+ 클립을 직접 선택")
    print("  3. 타임라인에 자막 트랙(ST1) 있음")
    print("")
    print("=" * 50)
    print("")


def print_final_report(success_count, failed_list, target_track, elapsed_time):
    """최종 리포트 출력"""
    print("")
    print("=" * 50)
    print("      AutoCaption 실행 완료")
    print("=" * 50)
    print("")
    print(f"  [OK] 처리된 자막: {success_count + len(failed_list)}개")
    print(f"  [OK] 생성된 Text+ 클립: {success_count}개")
    print(f"  [OK] 배치 위치: 비디오 트랙 V{target_track}")
    print(f"  [FAILED] 실패: {len(failed_list)}개")
    print(f"  [TIME] 소요 시간: {format_time(elapsed_time)}")
    print("")

    if failed_list:
        print("-" * 50)
        print("  실패 목록:")
        for item in failed_list:
            text_preview = item['text'][:20] + '...' if len(item['text']) > 20 else item['text']
            print(f"    - [자막 {item['index']}] \"{text_preview}\"")
            print(f"      -> {item['reason']}")
        print("")

    print("=" * 50)
    print("")


def main():
    """메인 실행 함수"""
    start_time = time.time()

    # 시작 메시지
    print_welcome()

    # 설정 검증
    print_info("설정 검증 중...")
    if not validate_config():
        print_error("설정 오류로 인해 종료합니다.")
        return

    # Step 1: API 연결 확인
    print_header("Step 1: API 연결 확인")

    resolve = get_resolve()
    if not resolve:
        print_error("DaVinci Resolve에 연결할 수 없습니다.")
        print("")
        print("=" * 50)
        print("  이 스크립트는 DaVinci Resolve 내부에서")
        print("  실행해야 합니다.")
        print("=" * 50)
        print("")
        print("실행 방법:")
        print("1. DaVinci Resolve 실행")
        print("2. 프로젝트 열기")
        print("3. Workspace > Scripts > Utility > AutoCaption")
        return

    print_success("DaVinci Resolve 연결 성공")

    # Step 2: 프로젝트/타임라인 가져오기
    print_header("Step 2: 프로젝트/타임라인 확인")

    project_manager = resolve.GetProjectManager()
    if not project_manager:
        print_error("ProjectManager에 접근할 수 없습니다.")
        return

    project = project_manager.GetCurrentProject()
    if not project:
        print_error("열린 프로젝트가 없습니다.")
        print("")
        print("해결 방법:")
        print("1. DaVinci Resolve에서 프로젝트를 열어주세요.")
        return

    print_success(f"프로젝트: {project.GetName()}")

    timeline = project.GetCurrentTimeline()
    if not timeline:
        print_error("활성화된 타임라인이 없습니다.")
        print("")
        print("해결 방법:")
        print("1. Edit 페이지에서 타임라인을 선택해주세요.")
        return

    print_success(f"타임라인: {timeline.GetName()}")

    # 트랙 정보 출력
    video_count = timeline.GetTrackCount("video")
    audio_count = timeline.GetTrackCount("audio")
    subtitle_count = timeline.GetTrackCount("subtitle")
    print_info(f"비디오 트랙: {video_count}개 | 오디오 트랙: {audio_count}개 | 자막 트랙: {subtitle_count}개")

    # Step 3: Text+ 템플릿 가져오기
    print_header("Step 3: Text+ 템플릿 검색")

    media_pool = project.GetMediaPool()
    if not media_pool:
        print_error("MediaPool에 접근할 수 없습니다.")
        return

    template = get_text_plus_template(media_pool)
    if not template:
        print_error("Text+ 템플릿을 찾을 수 없습니다.")
        print("")
        print("해결 방법:")
        print("1. Power Bin > Master > AutoCaption 폴더를 클릭하여 선택")
        print("2. 또는 Text+ 템플릿 클립을 직접 선택")
        print("3. 다시 스크립트를 실행하세요.")
        return

    # Step 4: 템플릿 유효성 검증
    print_header("Step 4: 템플릿 유효성 검증")

    is_valid, error_msg = validate_text_plus_template(template)
    if not is_valid:
        print_error(error_msg)
        return

    # Step 5: 자막 트랙 읽기
    print_header("Step 5: 자막 트랙 읽기")

    subtitle_data_list = get_all_subtitle_data(timeline, SUBTITLE_TRACK_INDEX)
    if not subtitle_data_list:
        print_error(f"자막 트랙 ST{SUBTITLE_TRACK_INDEX}에서 자막을 찾을 수 없습니다.")
        print("")
        print("해결 방법:")
        print("1. SRT 파일을 ST1 트랙에 드래그 앤 드롭")
        print("2. 자막이 정상적으로 표시되는지 확인")
        print("3. 다시 스크립트를 실행하세요.")
        return

    print_success(f"총 {len(subtitle_data_list)}개의 자막 로드 완료")

    # Step 6: Text+ 클립 생성 및 배치
    print_header("Step 6: Text+ 클립 생성 및 배치")

    success_count, failed_list = place_text_clips_on_timeline(
        media_pool, timeline, template, subtitle_data_list
    )

    # 대상 트랙 번호 계산 (리포트용)
    target_track = timeline.GetTrackCount("video")

    # Step 7: 완료 리포트
    elapsed_time = time.time() - start_time

    if SHOW_STATISTICS:
        print_final_report(success_count, failed_list, target_track, elapsed_time)
    else:
        print("")
        print_success("AutoCaption 실행 완료!")
        print("")


# ============================================
# 실행
# ============================================

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("")
        print("=" * 50)
        print("[ERROR] 예상치 못한 오류 발생")
        print("=" * 50)
        print(f"오류 내용: {str(e)}")
        print("")
        print("이 오류가 계속 발생하면:")
        print("1. DaVinci Resolve를 재시작해보세요.")
        print("2. 프로젝트를 다시 열어보세요.")
        print("3. 스크립트 파일이 손상되지 않았는지 확인하세요.")
        print("=" * 50)
