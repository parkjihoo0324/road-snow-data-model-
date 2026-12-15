# 별도 평가 사진

`no_snow/`에는 도로 주행면에 눈이 없는 것으로 확인한 BDD100K 테스트 분할 사진 9장이 있습니다. 이 사진들은 `data/`에 넣지 않아 학습에 사용하지 않았습니다.

새 모델은 이 9장 중 6장을 `no_snow`로 맞혔고, 3장은 `snow`로 잘못 판단했습니다. 이 평가는 no_snow만 확인하므로 눈길 감지율이나 전체 정확도를 뜻하지 않습니다. 상세 결과는 [RESULTS.md](RESULTS.md), 출처별 파일 목록은 [BDD100K_MANIFEST.csv](BDD100K_MANIFEST.csv), 라이선스는 [BDD100K_LICENSE.md](BDD100K_LICENSE.md)를 확인하세요.
