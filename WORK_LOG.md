# PillMate 작업 기록

작성일: 2026-05-24

## 1. 복약 스케줄 페이지 수정

- `frontend/lib/features/schedule/presentation/pages/schedule_page.dart`
  - 기존에는 스케줄 페이지가 등록된 약을 제대로 표시하지 못하는 문제가 있었다.
  - `/users/7/today-medications` API를 날짜 기준으로 호출하도록 수정했다.
  - 오늘 복약 스케줄이 없을 때 `/users/7/medications`를 fallback으로 조회해 등록된 약 목록을 표시하도록 했다.
  - 서버 상태값을 `taken`, `scheduled`, `missed` 같은 소문자 상태 계약에 맞춰 처리하도록 수정했다.
  - 복약 체크 토글 API를 실제 백엔드 경로인 `/users/{user_id}/today-medications/{schedule_id}/status`로 연결했다.
  - `morning`, `afternoon`, `evening`, `night`, `unscheduled` 시간대 그룹을 표시하도록 보완했다.

- `frontend/lib/core/network/api_client.dart`
  - `post` 요청에서도 `queryParameters`를 전달할 수 있도록 확장했다.

## 2. 약 등록 시 알림 시간 적용 수정

- `frontend/lib/features/schedule/presentation/pages/add_medication_page.dart`
  - 사용자가 선택한 알림 시간은 `scheduled_time`으로 전송되고 있었지만, `time_of_day`가 항상 `"morning"`으로 하드코딩되어 있었다.
  - 선택 시간에 따라 다음 값이 저장되도록 `_timeOfDayFor` 로직을 추가했다.
    - 05:00-10:59: `morning`
    - 11:00-15:59: `afternoon`
    - 16:00-20:59: `evening`
    - 그 외: `night`
  - 이 변경으로 스케줄 페이지와 리포트에서 선택한 알림 시간이 더 정확히 반영된다.

## 3. OCR 기반 복용약 등록 흐름 추가

- `frontend/lib/features/home/presentation/pages/dashboard_page.dart`
  - 홈 화면의 `복용약 등록` 버튼을 카메라/OCR 화면으로 연결했다.
  - OCR 등록 완료 후 홈 화면의 복용약 목록을 다시 불러오도록 했다.

- `frontend/lib/features/camera/presentation/pages/camera_screen.dart`
  - 기존 카메라 화면을 처방봉투 촬영용 UI로 확장했다.
  - 촬영한 이미지를 `backend-ai`의 `/ocr/candidates/image`로 업로드하도록 구현했다.
  - OCR 결과 후보 약 목록을 표시하고 사용자가 등록할 약을 선택할 수 있게 했다.
  - 선택한 약에 대해 `/ocr/interaction-check`로 상호작용 확인을 수행한다.
  - 사용자가 확인하면 `/ocr/register-selection`으로 선택 약을 등록한다.
  - `camera` 네이티브 플러그인이 hot reload 상태에서 등록되지 않았을 때 표시되는 Pigeon 채널 에러를 사용자 친화적인 안내 문구로 바꿨다.

- `frontend/pubspec.yaml`
  - `camera` 패키지를 추가했다.
  - 기존 코드에서 이미 사용 중이던 `http` 의존성을 명시했다.

- `frontend/android/app/src/main/AndroidManifest.xml`
  - Android 카메라 권한을 추가했다.

- `frontend/ios/Runner/Info.plist`
  - iOS 카메라 권한 설명을 추가했다.

## 4. 리포트 화면 및 PDF 생성 수정

- `backend-core/app/routers/reports.py`
  - 기존 리포트 데이터가 `MedicationAlarm` 테이블을 기준으로 스케줄을 만들고 있었다.
  - 현재 앱의 약 등록 흐름은 `MedicationSchedule`을 생성하므로, 리포트도 `medication_schedules` 기준으로 데이터를 만들도록 수정했다.
  - 리포트 응답에 `medication_schedules`를 추가했다.
  - PDF 생성에 사용하는 `medication_alarms` 필드도 같은 스케줄 데이터로 채워 기존 PDF 생성 로직과 호환되게 했다.

- `frontend/lib/features/report/presentation/pages/health_report_page.dart`
  - 하드코딩된 약/스케줄 표시를 제거했다.
  - 화면 진입 시 `/api/reports/ai-context/7`을 호출해 최신 리포트 데이터를 불러오도록 변경했다.
  - 현재 복용 중인 약, 복용 스케줄, 순응도, 질환/알레르기, 주의사항을 API 데이터 기반으로 표시한다.
  - `PDF 리포트 생성` 버튼을 `/api/reports/pdf/7`에 연결했다.
  - `url_launcher` 네이티브 플러그인이 hot reload 상태에서 등록되지 않았을 때 표시되는 Pigeon 채널 에러를 사용자 친화적인 안내 문구로 바꿨다.

- `frontend/pubspec.yaml`
  - PDF URL을 외부 브라우저/뷰어로 열기 위해 `url_launcher`를 추가했다.

## 5. 실행 및 검증

- `dart format`
  - 수정한 Dart 파일들에 대해 포맷을 적용했다.

- `flutter pub get`
  - `camera`, `url_launcher`, `http` 의존성 반영을 위해 실행했다.

- `flutter analyze`
  - 실행했지만 기존 `frontend/test/widget_test.dart`의 `MyApp` 참조 오류 때문에 전체 분석은 실패했다.
  - 새로 수정한 카메라/OCR/리포트 흐름에서 별도의 치명적인 타입 에러는 확인되지 않았다.

- 백엔드 문법 확인
  - `backend-core/.venv/Scripts/python.exe -m compileall app/routers/reports.py`
  - `reports.py` 문법 컴파일을 통과했다.

## 6. 주의해야 할 점

- `camera`, `url_launcher` 같은 Flutter 네이티브 플러그인은 hot reload나 hot restart만으로 반영되지 않을 수 있다.
- 새 플러그인 추가 후 다음 명령으로 완전 재빌드해야 한다.

```bash
cd frontend
flutter clean
flutter pub get
flutter run
```

- 에뮬레이터에 기존 앱이 남아 있으면 앱 삭제 후 다시 실행하는 것이 더 확실하다.
- OCR 기능을 사용하려면 `backend-ai`가 `8001` 포트에서 실행 중이어야 한다.
- PDF 리포트 생성을 사용하려면 `backend-core`가 `8000` 포트에서 실행 중이어야 한다.
- 백엔드 리포트 라우터를 수정했으므로 `backend-core` 서버 재시작이 필요하다.

## 7. 남은 이슈

- `frontend/test/widget_test.dart`에서 `MyApp` 클래스를 참조하고 있지만 현재 앱 진입점은 `PillMateApp`이다.
- 이 때문에 `flutter analyze`가 다음 오류로 실패한다.

```text
The name 'MyApp' isn't a class - test/widget_test.dart:9:35
```

- 이 테스트를 `PillMateApp` 기준으로 수정하거나, 현재 앱 구조에 맞는 widget test로 교체해야 한다.
