# MiniMath-Ext: Lean 4 Formalization & AI-Assisted Verification Suite

## 專案簡介 (Project Overview)
本專案參考 `ccc-lean/minimath` 與 `ccc-lean/leanai` 的設計架構，建立一個輕量級、不依賴龐大外部函式庫（Zero-Mathlib）的 **Lean 4 形式化數學與計算理論專案**。

專案整合了三大核心研究方向與自動化驗證工具：
1. **重做 Lambda Calculus (`Lambda.lean`)**：採用 **De Bruijn Indices** 消除變數名稱衝突與變數捕獲問題，實作位移（`shift`）、替換（`subst`）、單步與多步 $\beta$-歸約（`BetaStep` / `MultiBeta`），並驗證 Church 編碼與組合子歸約。
2. **建立 Hilbert 幾何學之基礎公理與定理 (`HilbertGeometry.lean`)**：依據 David Hilbert《幾何基礎》（*Foundations of Geometry*）形式化第一組關聯公理（Incidence）、第二組順序公理（Order / Betweenness）與第三組合同公理（Congruence），並證明「兩相異直線至多交於一點」等基礎定理。
3. **補全 `minimath` 核心模組與自動化驗證 (`MiniMathCore.lean`)**：延續 `minimath` 的輕量級形式化路線，補齊抽象代數（群公理與單位元/反元素唯一性）、命題邏輯（Hilbert $K, S$ 公理系統與 $P \to P$ 證明）以及微積分基礎（$\epsilon$-$\delta$ 數列收斂），並搭配 Python 自動化生成器與驗證腳本。

---

## 專案目錄結構 (Repository Structure)

執行 `minimath_builder.py` 後，將會自動建立完整的 Lean 4 `lake` 專案目錄：

```text
minimath_ext_lean/
├── lean-toolchain                  # Lean 4 版本設定 (v4.14.0)
├── lakefile.lean                   # Lake 建置設定檔
└── MiniMathExt/
    ├── Lambda.lean                 # De Bruijn Lambda Calculus 形式化與歸約證明
    ├── HilbertGeometry.lean        # Hilbert 幾何公理系統與基礎定理證明
    └── MiniMathCore.lean           # 抽象代數、命題邏輯、微積分極限形式化
```

---

## 核心模組說明 (Core Modules)

### 1. Lambda Calculus (`MiniMathExt/Lambda.lean`)
* **語法定義**：`inductive Term` 包含 `var Nat`、`abs Term` 與 `app Term Term`。
* **無捕獲替換**：實作位移操作 $\uparrow^d_c(t)$ 與替換操作 $t[j \mapsto s]$。
* **歸約系統**：定義操作語意 `BetaStep` 與自反遞移閉包 `MultiBeta`，並提供自動化戰術 `solve_beta` 驗證具體項的歸約結果。

### 2. Hilbert 幾何學 (`MiniMathExt/HilbertGeometry.lean`)
* **公理結構 (`class HilbertPlane`)**：
  * **Group I（關聯公理）**：兩相異點決定唯一直線（`I1_line_exists`、`I2_line_unique`）、每條直線至少有兩點、存在不共線三點。
  * **Group II（順序公理）**：介於關係 `Between A B C` 的對稱性、相異性、共線性與線段延伸公理。
  * **Group III（合同公理）**：線段複製、遞移性、自反性與全等公理。
* **形式化定理**：證明 `two_lines_at_most_one_intersection`（兩相異直線至多交於一點）。

### 3. MiniMath 基礎數學 (`MiniMathExt/MiniMathCore.lean`)
* **抽象代數（Algebra）**：定義 `SimpleGroup`，證明左單位元唯一性（`left_identity_unique`）與左消去律（`left_cancel`）。
* **命題邏輯（Logic）**：建立 Hilbert 演繹系統（`axK`, `axS`, `mp`），形式化證明同一律 $\vdash P \to P$（`provable_self_imp`）。
* **微積分（Calculus）**：基於 $\epsilon$-$N$ 定義數列極限 `SeqConverges`，證明常數數列收斂定理（`const_seq_converges`）。

---

## 快速開始 (Quick Start)

### 環境需求
* **Python 3.9+**
* **Lean 4 & Lake**（建議透過 [elan](https://github.com/leanprover/elan) 安裝）

### 執行步驟
1. 執行 Python 腳本進行本地符號運算測試並生成 Lean 4 專案：
   ```bash
   python3 minimath_builder.py
   ```
2. 若系統已安裝 `lake`，腳本會自動在 `minimath_ext_lean/` 目錄下執行 `lake build` 驗證所有 Lean 4 定理；你也可以手動進入該目錄執行：
   ```bash
   cd minimath_ext_lean
   lake build
   ```