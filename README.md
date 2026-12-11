# 台灣 108 課綱自然科學知識庫（AI Agent 專用檢索庫）

本 Repository 將原本存放在試算表中的台灣 108 課綱（自然科學領域）與課本重點內容，轉換為結構化、扁平化且嚴格控管用詞邊界的純文字知識庫，專供 AI Agent 進行教學設計、素養命題與概念檢索。

## 目錄結構

- `AGENTS.md`：AI Agent 最高行為準則、檢索工作流與防超綱規範。
- `_index/`：全庫結構化索引與關聯圖。
  - `curriculum_map.csv`：單元總索引表（含 `unit_id`, `grade`, `semester`, `subject`, `chapter`, `topic`, `curriculum_codes`, `file_path`）。
  - `glossary_and_boundaries.yaml`：課本標準名詞定義與嚴格禁止出現的「超綱／高中進階詞彙」對照表。
  - `concept_graph.json`：跨冊、跨章節的先備知識與延伸概念關聯圖。
- `templates/`：標準化輸出範本。
  - `exam_question_format.md`：出題標準格式範本（含雙向細目表與單選題排版規範）。
  - `lab_activity_template.md`：探索活動與實驗紀錄範本（含變因、器材與誤差分析）。
- `scripts/`：自動化工具。
  - `sync_from_sheet.py`：將試算表 CSV 轉換並同步至各年級單元與 `_index/`。
- `data/`：預設範例與匯入用 CSV 原始資料（可替換後重新執行同步）。
- `grade-07/`、`grade-08/`、`grade-09/`：依年級與單元切分的知識檔案，每個單元包含：
  - `textbook.md`（由腳本自動生成，含 YAML Frontmatter 與課文重點）
  - `labs.md`（實驗與探索活動規格，人為補充後不會被腳本覆蓋）
  - `misconceptions.md`（迷思概念與誘答選項庫，人為補充後不會被腳本覆蓋）

## AI Agent 快速檢索指令

1. 讀取 `AGENTS.md` 確認行為準則與防超綱規範。
2. 檢索 `_index/curriculum_map.csv` 定位目標單元的 `file_path`。
3. 讀取該單元目錄下的 `textbook.md`、`labs.md` 與 `misconceptions.md`。
4. 產出內容前，比對 `_index/glossary_and_boundaries.yaml` 確保無超綱詞彙；若需跨單元統整，參考 `_index/concept_graph.json`。

## 資料同步方式

```bash
# 使用預設範例資料同步
python3 scripts/sync_from_sheet.py

# 指定自訂 CSV 檔案同步
python3 scripts/sync_from_sheet.py --input data/your_curriculum.csv
```
