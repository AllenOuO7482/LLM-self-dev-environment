# LLM Self-Dev Environment

這是一個基礎的、基於大型語言模型 (LLM) 的本地開發環境代理系統。旨在方便的觀察LLM在架設的簡易環境中的行為及其理解指示及環境的能力。
本專案允許 LLM 作為一個自主代理 (Agent)，執行編寫程式碼、管理檔案、搜尋網路等任務，甚至能夠透過編寫自定義函數來擴充自身能力。

## 主要功能 (Features)

- **自主代理 (Autonomous Agent)**: 驅動 LLM 進行思考與執行迴圈，以解決使用者交付的任務。
- **工具使用 (Tool Usage)**: 內建多種實用工具：
  - **檔案系統操作**: 讀取、寫入、刪除、建立資料夾等。
  - **網路搜尋**: 透過 DuckDuckGo HTML 獲取即時資訊。
  - **程式執行**: 可執行 Python 腳本。
- **安全沙箱 (Safety Sandbox)**: 所有檔案操作嚴格限制在 `workspace/` 目錄內，防止誤刪系統檔案。
- **動態擴充 (Extensibility)**: 代理可在運行時編寫並載入自定義 Python 函數 (`runtime/custom_functions.py`)。
- **本地模型支援**: 專為 LM Studio 等本地推論伺服器設計，相容 OpenAI API 格式。

## 專案結構 (Project Structure)

- `agent/`: 代理的核心邏輯、提示詞管理 (Prompts) 與回應解析器 (Parser)。
- `tools/`: 內建工具庫 (檔案操作、安全性檢查、基礎工具)。
- `config.py`: 設定檔對應 (API URL, 模型名稱, 參數設定)。
- `runtime/`: 存放執行時期的產物，包含輸出紀錄與動態新增的函數。
- `workspace/`: 代理操作檔案的安全工作區。
- `main.py`: 程式啟動點。

## 快速開始 (Getting Started)

### 前置需求

- Python 3.8+
- 本地 LLM 伺服器 (如 LM Studio, Ollama) 或其他 OpenAI 相容 API。

### 安裝依賴

安裝專案所需的 Python 套件：

```bash
pip install openai pydantic keyboard requests beautifulsoup4
```

### 設定 (Configuration)

打開 `config.py` 並根據您的環境調整設定：

```python
SETTINGS = {
    'base_url': 'http://127.0.0.1:1234/v1',  # 您的 API 位址
    'api_key': 'lm-studio',                   # API Key (通常本地端可隨意填)
    'model': 'google/gemma-3-12b',            # 模型名稱 (盡量避免使用訓練作為tool-use的模型)
    'temperature': 0.6                        # 隨機性設定
}
```

### 使用方式 (Usage)

1. 啟動程式：
   ```bash
   python main.py
   ```
2. 在提示下輸入您的目標 (Goal)。
3. **控制指令**:
   - 按下 `\` (反斜線) 鍵可隨時 **暫停/恢復** 代理的執行。

## 安全機制

為了保護您的電腦，此環境實作了路徑防護機制 (`tools/safety.py`)。代理僅被允許存取與修改 `workspace/` 目錄及其子目錄下的檔案，任何嘗試存取外部路徑的操作都會被拒絕。

## TODO

- [ ] 開發UI界面觀察Agent的思考及行動過程
- [ ] 加入上下文管理及向量資料庫
- [ ] LLM仍可能透過寫出的python檔案做違法操作，加入更嚴密的防護機制