# NTIS 파이프라인 실행

원본 ZIP은 `data/ntis/raw/bulk_20261214/`에 둔다. 수정하지 않는다. Parquet, DuckDB, 마트, 로그는 `.gitignore`에 있다.

```bash
cd agri-innovation-policy
python3 -m venv .venv
.venv/bin/pip install -r scripts/ntis/requirements.txt

.venv/bin/python scripts/ntis/run_pipeline.py --all
```

단계만 다시 돌릴 때:

```bash
.venv/bin/python scripts/ntis/run_pipeline.py --phase inventory
.venv/bin/python scripts/ntis/run_pipeline.py --phase pilot
.venv/bin/python scripts/ntis/run_pipeline.py --phase ingestion
.venv/bin/python scripts/ntis/run_pipeline.py --phase agriculture
.venv/bin/python scripts/ntis/run_pipeline.py --phase eda
.venv/bin/python scripts/ntis/run_pipeline.py --phase labor-saving
.venv/bin/python scripts/ntis/run_pipeline.py --phase report
```

`agriculture`, `eda`, `labor-saving`은 같은 분석 스크립트를 실행한다. 이미 만든 Parquet은 해시가 같으면 다시 쓰지 않는다. `--force`를 주면 다시 쓴다.

처리 상태는 `data/ntis/metadata/processing_manifest.json`, 실패는 `processing_errors.csv`, 파일별 시간은 `data/ntis/logs/ingest.jsonl`이다.

분석 표는 `outputs/ntis/agriculture_eda/tables/`, 그림은 `figures/`, 브라우저용 대시보드는 `dashboards/index.html`이다. 보고서는 `docs/ntis/agriculture_innovation_eda_report.md`이고, 요약본은 `docs/ntis/agriculture_eda_simple_report.md`이다.

대시보드 연도 선택과 그림은 집계표만 사용한다.
