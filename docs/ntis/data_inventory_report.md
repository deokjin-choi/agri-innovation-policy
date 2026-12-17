# 데이터 인벤토리

## 중복

파일명 109개가 둘 이상의 ZIP에 있고 CRC32가 모두 같았다.
통합본 `20261214-162934982`는 과제 ZIP과 성과 ZIP의 복사본이라 적재하지 않았다.
연구개발성과물 16개 파일만 `20261214-162508279`에만 있다.

기준 원본 목록은 `canonical_source_manifest.csv`이다.

## 연결 검증 요약

| dataset | scope | n_rows | matched_project_id_any_year | matched_project_id_and_year | match_rate_any_year | match_rate_same_year |
| --- | --- | --- | --- | --- | --- | --- |
| participants | all | 366160 | 366160 | 366160 | 1.0 | 1.0 |
| patents | all_outcome_rows | 1162774 | 1159129 | 1159129 | 0.9969 | 0.9969 |
| publications | all_outcome_rows | 1191094 | 1189932 | 1189932 | 0.999 | 0.999 |
| technology_fees | all_outcome_rows | 83840 | 83656 | 83656 | 0.9978 | 0.9978 |
| commercialization | all_outcome_rows | 264920 | 264459 | 264459 | 0.9983 | 0.9983 |
| human_resources | all_outcome_rows | 32691 | 32689 | 32689 | 0.9999 | 0.9999 |
| research_assets | all_outcome_rows | 2958061 | 2943913 | 2943913 | 0.9952 | 0.9952 |
| funding_inflation_check | 2024_projects_joined_to_patents_on_id_and_year |  | 262175.5 | 387994.5 |  |  |


`funding_inflation_check` 행의 두 금액 칸은 연결률이 아니라, 2024년 과제 정부연구비 합계(억원)와 특허를 붙인 뒤의 합계(억원)이다.
