# 第 13 週習題：用 AI 和 `minilib` 學習 Lean 數學證明

本專案透過 陳鍾誠老師（ccckmit）開發的精簡數學庫 [`lean-minilib`](https://github.com/ccc-lean/lean-minilib/) 與 AI 輔助工具，探討 **Lean 4 形式化數學證明** 的核心邏輯，並回答一個最關鍵的問題：**「我們看懂了 Lean 證明的什麼？以及為何這樣就算證明完畢？」**

---

## 1. 我看懂了 Lean 證明什麼？

在傳統數學課本中，證明是由人類語言（如「顯然可知」、「由歸納法得證」）串起來的邏輯推演；而在 Lean 這類 **交互式定理證明器（Interactive Theorem Prover, ITP）** 中，證明被轉化為 **程式語言中的「型別檢查（Type Checking）」**。

透過 `lean-minilib` 的範例（如邏輯推演 `Logic.lean`、自然數加法交換律等），我們可以看到 Lean 證明的兩個核心面向：

### A. 柯里-霍華德同構（Curry-Howard Correspondence）
這是理解 Lean 證明的鑰匙，它建立了「邏輯」與「程式」之間的一對一對應：
* **命題（Proposition） $\leftrightarrow$ 型別（Type）**：例如 $P \to Q$（若 $P$ 則 $Q$），在 Lean 中就是一個「接收型別為 `P` 的輸入，並回傳型別為 `Q` 的函數型別」。
* **證明（Proof） $\leftrightarrow$ 程式實作（Term / Program）**：要證明 $P \to Q$，你只需要寫出一個能夠通過編譯的函數，把 `P` 轉換成 `Q`。

### B. 策略模式（Tactic Mode, `by ...`）與目標狀態（Goal State）
在 `minilib` 中，我們常看到以 `by` 開頭的證明區塊：
```lean
theorem and_comm (p q : Prop) : p ∧ q → q ∧ p := by
  intro h          -- 假設 h : p ∧ q，將條件引入上下文
  cases h with     -- 將「且 (∧)」拆解為兩個獨立的條件
  | intro hp hq => -- 得到 hp : p 與 hq : q
    exact ⟨hq, hp⟩ -- 用 hq 與 hp 組裝出目標型別 q ∧ p
```
看懂 Lean 證明，其實就是看懂 **「狀態機的轉換」**：
1. **初始狀態**：只有待證明的目標（Goal：`⊢ p ∧ q → q ∧ p`）。
2. **執行策略（Tactics）**：每執行一行指令（如 `intro`、`cases`、`rw`、`induction`），Lean 的 Infoview 視窗就會即時更新當前的**已知條件（Hypotheses）**與**剩餘目標（Goals）**。
3. **無目標狀態（`No goals`）**：當所有分支的目標都被已知條件精確匹配（如使用 `exact` 或 `rfl`）時，證明就結束了。

---

## 2. 為何那樣就算「證明完畢」？

許多初學者會疑惑：「為什麼在 Lean 裡面打幾個指令、最後出現 `No goals` 或沒有紅字報錯，在數學上就算 100% 證明完畢？」

原因在於 Lean 底層嚴格的 **依賴型別系統（Dependent Type Theory）** 與 **信任核心（Trusted Kernel）**：

1. **Tactics 只是「程式碼生成器」**：
   我們寫的 `intro`、`rw`、`simp` 等策略，本質上是幫我們自動拼湊出底層的 **Lambda 演算表達式（Proof Term）**。
2. **核心驗證器（Kernel）的最終把關**：
   當你在 `by` 區塊中消滅了所有 Goals，Lean 並不是「相信」這些 Tactics 的過程，而是會將最終生成的**完整證明項（Proof Term）**交給一個極小、經過嚴格數學驗證的 **Lean Kernel**。
3. **型別檢查即真理**：
   Kernel 會從頭檢查這個證明項的型別，是否**分毫不差**地等於你一開始宣告的定理陳述（Theorem Statement）：
   * 有沒有漏掉邊界條件（例如 $n = 0$）？如果漏掉，型別就不完整，編譯器直接報錯。
   * 有沒有偷用未經證明的假設？除非明確寫出 `sorry`（會產生警告），否則不可能憑空生出某個型別的實例。
   * 只要 Kernel 檢查通過（無錯誤、無 `sorry`），就代表在邏輯公理系統下，**這個命題絕對為真，不存在任何人類視覺盲點或跳躍性思考**。

---

## 3. 搭配的 Python 學習輔助腳本 (`lean_helper.py`)

本專案附帶一支 Python 腳本 `lean_helper.py`，展示如何結合 **本地 Lean 編譯器驗證** 與 **AI（LLM）解析** 來加速學習 `lean-minilib`：
1. **自動檢測 `sorry` 與編譯狀態**：呼叫系統中的 `lean` 指令驗證 `.lean` 檔案是否真正「證明完畢」。
2. **生成學習提示詞 / AI 逐行解說**：將 `minilib` 的 Lean 程式碼打包成結構化 Prompt（並支援串接 OpenAI / Gemini API），幫助初學者逐行翻譯 Tactic 背后的邏輯狀態變化。

### 執行方式
```bash
# 檢查環境並分析內建的 minilib 邏輯範例
python lean_helper.py

# 若本地已安裝 Lean 4 與對應的 .lean 檔，可指定檔案進行驗證與解析
python lean_helper.py --file path/to/Logic.lean
```