# UDOT Winter Road Conditions 데이터 출처 및 라이선스

- 데이터셋: [UDOT Winter Road Conditions v1](https://universe.roboflow.com/udot-classification/udot-winter-road-conditions)
- 배포자 표기: Roboflow Universe의 UDOT Classification 프로젝트 사용자
- 데이터 설명 파일의 라이선스 표기: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- 내려받은 버전: v1, 6,245 images, 2026-12-13
- 이 프로젝트에서 사용한 변경: 선택한 이미지를 `snow` / `no_snow`로 다시 분류하고, 고유 파일명으로 복사했다. 원본 픽셀을 편집하지 않았다.
- 라벨 대응: 원본 `Snow` / `Slush` 중 도로면 눈·슬러시가 보이는 사진은 `snow`; `Clear` / `Wet` 중 주행면 눈이 보이지 않는 사진은 `no_snow`로 사용했다. 주행면 라벨이 모호하거나 원본 라벨과 실제 모습이 다른 사진은 제외했다.
- 추가 파일별 원본 대응은 [UDOT_ADDITIONS_MANIFEST.csv](UDOT_ADDITIONS_MANIFEST.csv)에 있다.

대회 제출물이나 공개 자료에 이미지를 포함할 때는 CC BY 4.0에 따른 적절한 출처 표시와 라이선스 링크를 포함하고, 변경 사항을 밝혀야 한다. 각 이미지의 원본 페이지 조건이 데이터셋 README와 다르면 원본 페이지 조건을 우선 확인한다.
