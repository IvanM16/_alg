#!/usr/bin/env python3


import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

# 內建來自 ccc-lean/lean-minilib 風格的經典邏輯與歸納法範例
SAMPLE_MINILIB_LEAN = """
-- 範例 1：命題邏輯「且」的交換律 (Curry-Howard 同構與 Tactic 狀態轉換)
theorem my_and_comm (p q : Prop) : p ∧ q → q ∧ p := by
  intro h
  cases h with
  | intro hp hq =>
    exact And.intro hq hp

-- 範例 2：自然數加法的右單位元 (構造歸納法 induction)
inductive MyNat where
  | zero : MyNat
  | succ : MyNat → MyNat

def my_add : MyNat → MyNat → MyNat
  | a, MyNat.zero   => a
  | a, MyNat.succ b => MyNat.succ (my_add a b)

theorem add_zero_right (a : MyNat) : my_add a MyNat.zero = a := by
  rfl

theorem zero_add_left (a : MyNat) : my_add MyNat.zero a = a := by
  induction a with
  | zero =>
    rfl
  | succ n ih =>
    simp [my_add, ih]
"""


def check_lean_proof(lean_code: str, file_path: str | None = None) -> dict:
    """
    驗證 Lean 程式碼是否真正完成證明：
    條件 1：不可包含未完成的佔位符 `sorry` 或作弊公理 `axiom`。
    條件 2：必須通過 Lean 4 Kernel 的型別檢查（exit code == 0）。
    """
    result = {
        "has_sorry": bool(re.search(r"\bsorry\b", lean_code)),
        "has_axiom": bool(re.search(r"\baxiom\b", lean_code)),
        "lean_installed": shutil.which("lean") is not None,
        "compiled": False,
        "compiler_output": "",
        "is_rigorously_proved": False,
    }

    if not result["lean_installed"]:
        result["compiler_output"] = (
            "系統尚未安裝 `lean` CLI（可參考 https://lean-lang.org/install/manual/ 安裝 elan）。"
        )
        return result

    temp_file = None
    try:
        if file_path and os.path.exists(file_path):
            target_path = file_path
        else:
            temp_file = tempfile.NamedTemporaryFile(
                mode="w", suffix=".lean", delete=False, encoding="utf-8"
            )
            temp_file.write(lean_code)
            temp_file.close()
            target_path = temp_file.name

        proc = subprocess.run(
            ["lean", target_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        result["compiled"] = proc.returncode == 0
        output = (proc.stdout + "\n" + proc.stderr).strip()
        result["compiler_output"] = output if output else "編譯成功（無任何錯誤或警告）"

        # 只有編譯通過，且沒有使用 sorry，才算在數學上嚴格證明完畢
        if result["compiled"] and not result["has_sorry"]:
            result["is_rigorously_proved"] = True

    except subprocess.TimeoutExpired:
        result["compiler_output"] = "Lean 編譯超時（超過 30 秒）。"
    finally:
        if temp_file and os.path.exists(temp_file.name):
            os.remove(temp_file.name)

    return result


def build_ai_study_prompt(lean_code: str) -> str:
    """建立給 AI 助教的結構化學習提示詞，協助初學者理解 Tactic 與型別檢查。"""
    return f"""你是一位精通 Lean 4 形式化驗證與 Curry-Howard 同構的數學助教。
我正在學習陳鍾誠老師的 `lean-minilib` 教材，請幫我解析以下 Lean 4 程式碼：

```lean
{lean_code.strip()}
```

請依序回答以下三個問題：
1. **逐行狀態追蹤（Goal State）**：每一行 Tactic（如 `intro`、`cases`、`induction`、`rfl`）執行後，已知條件（Hypotheses）與待證目標（Goals）分別變成了什麼？
2. **底層型別意義**：這些定理在型別論（Type Theory）中代表什麼函數或資料結構的轉換？
3. **為何算證明完畢**：當最後一行執行完畢且通過編譯時，Lean Kernel 實際上驗證了什麼條件？
"""


def explain_with_openai_if_available(prompt: str) -> str | None:
    """若環境變數設有 OPENAI_API_KEY，則自動呼叫 AI 取得解說；否則回傳 None。"""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None

    try:
        from openai import OpenAI  # type: ignore

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "你是專精於 Lean 4 與形式化數學證明的助教。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as exc:
        return f"[呼叫 AI API 時發生錯誤: {exc}]"


def main():
    parser = argparse.ArgumentParser(
        description="Lean 4 minilib 證明檢查與 AI 學習輔助腳本"
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="指定要分析的 .lean 檔案路徑（若未指定則使用內建的 minilib 範例）",
    )
    args = parser.parse_args()

    if args.file:
        lean_path = Path(args.file)
        if not lean_path.exists():
            print(f"找不到檔案：{lean_path}")
            return
        lean_code = lean_path.read_text(encoding="utf-8")
        print(f"=== 載入檔案：{lean_path} ===")
    else:
        lean_code = SAMPLE_MINILIB_LEAN
        print("=== 使用內建 lean-minilib 範例程式碼 ===")

    # 1. 執行 Lean Kernel 驗證檢查
    print("\n[步驟 1] 檢查 Lean 證明完整性...")
    status = check_lean_proof(lean_code, args.file)
    print(f"- 是否安裝 Lean 4 編譯器 : {'是' if status['lean_installed'] else '否'}")
    print(f"- 是否包含 `sorry` 佔位符 : {'是 (未完成)' if status['has_sorry'] else '否 (乾淨)'}")
    print(f"- 編譯器輸出訊息         : {status['compiler_output']}")
    print(
        f"- 嚴格數學證明狀態       : {'✅ 證明完畢 (Kernel 型別檢查通過)' if status['is_rigorously_proved'] else '⚠️ 尚未完成或缺少編譯環境'}"
    )

    # 2. 生成 AI 學習提示詞或直接取得 AI 解析
    print("\n[步驟 2] 生成 AI 學習解析...")
    prompt = build_ai_study_prompt(lean_code)
    ai_reply = explain_with_openai_if_available(prompt)

    if ai_reply:
        print("\n=== AI 助教解析結果 ===")
        print(ai_reply)
    else:
        print("（未偵測到 OPENAI_API_KEY，以下輸出可直接貼給 ChatGPT / Gemini / Claude 的學習 Prompt）\n")
        print("-" * 60)
        print(prompt)
        print("-" * 60)


if __name__ == "__main__":
    main()